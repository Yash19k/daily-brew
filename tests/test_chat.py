"""Offline tests for the optional Brew Buddy chat widget (DECISIONS.md ADR-056). Skipped without Flask.

Importing test_provider installs the network guard, so no test can open a connection. Gemini replies come from
test_gemini's FakePost. Every key, model and answer here is SYNTHETIC. The real .env is never read: provider.ENV_PATH
points at a missing file, and each test sets CHAT_ENABLED and the provider settings itself.
"""
import contextlib, difflib, io, json, logging, os, re, tempfile, unittest, urllib.error
from datetime import datetime
from pathlib import Path
from unittest import mock

from tests import test_provider as tp  # installs the network guard on import
from tests import test_gemini as tg  # FakePost and reply(), the existing fake Gemini transport
import brew, provider

try:
    import app as storefront
except ImportError:  # Flask is optional for the Part B suite
    storefront = None

ROOT = Path(__file__).resolve().parents[1]
LIVE = datetime.fromisoformat('2026-12-14T12:00:00+05:30')
ORIGIN = 'http://localhost'  # the Flask test client's own origin
FREE = dict(PROVIDER='gemini', GEMINI_API_KEY=tg.GEMINI_KEY, GEMINI_MODEL=tg.GEMINI_MODEL, FREE_TIER_NO_BILLING='yes')
FAKE_ANSWER = 'SYNTHETIC answer from the fake transport'
LOCAL_Q = "My order hasn't arrived"  # a development case for the tracking route
FACTUAL_Q = 'How long does an opened bottle stay good in the fridge?'  # a development case for retrieval
KEYS = {'answer', 'route', 'provider_calls', 'input_tokens', 'output_tokens'}
WIDGET = ('id="brew-chat"', 'dist/chat.js', 'dist/chat.css', 'bc-panel')


def setUpModule():
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    patcher = mock.patch.object(provider, 'ENV_PATH', Path(tmp.name) / 'absent.env')
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


@unittest.skipIf(storefront is None, 'Flask not installed')
class ChatTest(tp.OfflineTest):
    def setUp(self):
        super().setUp()  # clears provider settings and CALLS, and checks that no test used the network
        os.environ.pop('CHAT_ENABLED', None)
        os.environ.update(FREE)
        self.now = [1000.0]  # the rate limiter's clock
        self.post = self.fake_post(tg.reply(FAKE_ANSWER))

    def fake_post(self, data=None, error=None):
        post = tg.FakePost(data, error)
        patcher = mock.patch.object(provider, 'gemini_post', post)
        patcher.start()
        self.addCleanup(patcher.stop)
        return post

    def client(self, chat=True):
        return storefront.create_app(clock=lambda: LIVE, chat=chat, chat_clock=lambda: self.now[0]).test_client()

    def ask(self, client, question, headers=None, **kwargs):
        """POST like the widget does. The provider's stderr trace line is captured, so it is not printed."""
        headers = {'Origin': ORIGIN} if headers is None else headers
        body = {'json': {'question': question}} if not kwargs else kwargs
        with contextlib.redirect_stderr(io.StringIO()) as err:
            response = client.post('/api/chat', headers=headers, **body)
        self.stderr = err.getvalue()
        return response

    def page(self, client, slug='classic'):
        return client.get(f'/products/{slug}').get_data(as_text=True)


class Switch(ChatTest):
    def test_off_by_default_no_widget_and_no_route(self):
        for value in (None, '', 'no', '1', 'true', 'on'):
            with self.subTest(CHAT_ENABLED=value):
                os.environ.pop('CHAT_ENABLED', None) if value is None else os.environ.update(CHAT_ENABLED=value)
                client = storefront.create_app(clock=lambda: LIVE).test_client()  # reads the setting itself
                html = self.page(client)
                for marker in WIDGET + ('Brew Buddy', '/api/chat'):
                    self.assertNotIn(marker, html)
                self.assertEqual(self.ask(client, LOCAL_Q).status_code, 404)
        self.assertEqual(self.post.requests, [])

    def test_on_with_yes_in_the_environment_or_the_env_file(self):
        os.environ['CHAT_ENABLED'] = ' YES '
        self.assertTrue(storefront.chat_enabled())
        del os.environ['CHAT_ENABLED']
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / '.env'
            env_file.write_text('CHAT_ENABLED=yes\n', encoding='utf-8')
            with mock.patch.object(provider, 'ENV_PATH', env_file):
                client = storefront.create_app(clock=lambda: LIVE).test_client()
        for slug in ('classic', 'hazelnut'):
            html = self.page(client, slug)
            for marker in WIDGET:
                self.assertIn(marker, html)
            self.assertIn("Demo only. Don't enter personal details. Answers come from Daily Brew's knowledge base.",
                          html)
            self.assertIn('<ol class="bc-log" aria-live="polite"', html)
            self.assertIn('aria-expanded="false" aria-controls="bc-panel"', html)
            self.assertIn('<label class="bc-sr" for="bc-input">', html)
            self.assertIn('maxlength="500"', html)
            self.assertIn('<div id="brew-chat" class="bc" hidden>', html)  # shown only once chat.js runs
            self.assertEqual(html.count('<button type="button" class="bc-chip">'), 4)  # suggested first questions
        self.assertEqual(self.ask(client, LOCAL_Q).status_code, 200)

    def test_turning_it_on_only_adds_the_widget(self):
        for slug in ('classic', 'hazelnut'):
            off = self.page(self.client(chat=False), slug).splitlines(keepends=True)
            on = self.page(self.client(chat=True), slug).splitlines(keepends=True)
            ops = difflib.SequenceMatcher(None, off, on, autojunk=False).get_opcodes()
            self.assertEqual({op for op, *_ in ops}, {'equal', 'insert'}, 'enabling chat changed existing markup')
            added = ''.join(''.join(on[j1:j2]) for op, _, _, j1, j2 in ops if op == 'insert')
            self.assertIn('chat.js', added)
            self.assertIn('id="brew-chat"', added)

    def test_built_widget_files_exist_and_write_text_only(self):
        for name in ('chat.js', 'chat.css'):
            self.assertTrue((ROOT / 'static/dist' / name).is_file(), f'run npm run build in frontend/ ({name})')
        sources = sorted((ROOT / 'frontend/src').glob('chat*.js')) + [ROOT / 'static/dist/chat.js']
        self.assertEqual([p.name for p in sources], ['chat-markdown.js', 'chat.js', 'chat.js'])
        for path in sources:
            source = path.read_text(encoding='utf-8')
            self.assertIn('textContent', source)
            for sink in ('innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'DOMParser',
                         'createContextualFragment', 'srcdoc', '.href', 'setAttribute(\'on'):
                self.assertNotIn(sink, source, f'{path.name} must never parse replies as HTML')
        css = (ROOT / 'frontend/src/chat.css').read_text(encoding='utf-8')
        self.assertIn('prefers-reduced-motion', css)


class Answers(ChatTest):
    def test_local_route_answers_without_any_provider_request(self):
        for settings in (FREE, {}):  # with the free tier set up, and with no key at all
            with self.subTest(key=bool(settings)):
                for key in [*FREE, 'OPENAI_API_KEY', 'OPENAI_MODEL']:
                    os.environ.pop(key, None)
                os.environ.update(settings)
                response = self.ask(self.client(), LOCAL_Q)
                data = response.get_json()
                self.assertEqual(response.status_code, 200)
                self.assertEqual(set(data), KEYS)
                self.assertEqual((data['route'], data['provider_calls'], data['input_tokens'], data['output_tokens']),
                                 ('tracking', 0, 0, 0))
                self.assertEqual(data['answer'], brew.plan(LOCAL_Q)['reply'])
        self.assertEqual((self.post.requests, provider.CALLS), ([], []))

    def test_retrieval_goes_through_the_fake_transport(self):
        provider.CALLS.append({'error': 'a stale record from an earlier answer'})
        response = self.ask(self.client(), FACTUAL_Q)
        data = response.get_json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(data, dict(answer=FAKE_ANSWER, route='retrieval', provider_calls=1,
                                    input_tokens=1500, output_tokens=52))  # 40 answer + 12 thinking tokens
        self.assertEqual(len(self.post.requests), 1)
        model, key, body = self.post.requests[0]
        self.assertEqual((model, key), (tg.GEMINI_MODEL, tg.GEMINI_KEY))
        self.assertEqual(body['contents'][0]['parts'][0]['text'], FACTUAL_Q)  # brew.answer, unchanged
        self.assertEqual(len(provider.CALLS), 1, 'provider.CALLS must be cleared before each question')
        self.assertIsNone(provider.CALLS[0]['error'])

    def test_model_routes_need_the_owners_free_tier_statement(self):
        cases = {'no statement': dict(FREE, FREE_TIER_NO_BILLING=''),
                 'openai': dict(PROVIDER='openai', OPENAI_API_KEY=tp.FAKE_KEY, OPENAI_MODEL=tp.FAKE_MODEL,
                                FREE_TIER_NO_BILLING='yes')}
        sdk = self.fake_sdk(tp.fake_response(tp.fake_usage()))
        for name, settings in cases.items():
            with self.subTest(name):
                os.environ.update(settings)
                client = self.client()
                data = self.ask(client, FACTUAL_Q).get_json()
                self.assertEqual((data['answer'], data['route'], data['provider_calls'], data['error']),
                                 (storefront.OFF, 'retrieval', 0, 'off'))
                self.assertEqual(self.ask(client, LOCAL_Q).get_json()['route'], 'tracking')  # local still works
        self.assertEqual((self.post.requests, sdk.client_kwargs, sdk.requests, provider.CALLS), ([], [], [], []))

    def test_question_with_a_script_tag_comes_back_as_text(self):
        self.fake_post(lambda body: tg.reply(body['contents'][0]['parts'][0]['text']))  # echoes the question
        question = '<script>alert(1)</script> ' + FACTUAL_Q
        response = self.ask(self.client(), question)
        self.assertEqual(response.mimetype, 'application/json')
        self.assertEqual(response.headers['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(response.get_json()['answer'], question)  # a JSON string the widget writes as text
        self.assertEqual(response.headers['Cache-Control'], 'no-store')


class Rejections(ChatTest):
    def assert_rejected(self, response, status):
        self.assertEqual(response.status_code, status)
        self.assertEqual(set(response.get_json()), {'error'})
        self.assertTrue(response.get_json()['error'])

    def test_empty_too_long_and_malformed_questions(self):
        cases = {'empty': ('', 400), 'spaces': ('   \n', 400), 'too long': ('x' * 501, 400),
                 'not text': (123, 400), 'too large': ('x' * 5000, 413)}
        for name, (question, status) in cases.items():
            with self.subTest(name):
                self.assert_rejected(self.ask(self.client(), question), status)
        self.assert_rejected(self.ask(self.client(), None, json={'text': 'hi'}), 400)
        self.assert_rejected(self.ask(self.client(), None, data='{not json', content_type='application/json'), 400)
        self.assertEqual(self.ask(self.client(), 'x' * 500).status_code, 200)  # the limit itself is allowed
        self.assertEqual(self.post.requests, [])

    def test_wrong_content_type_and_cross_origin(self):
        cases = {
            'form post': ({'Origin': ORIGIN}, dict(data={'question': LOCAL_Q}), 415),
            'text/plain': ({'Origin': ORIGIN}, dict(data=json.dumps({'question': LOCAL_Q}), content_type='text/plain'),
                           415),
            'other origin': ({'Origin': 'http://evil.example'}, {}, 403),
            'other port': ({'Origin': 'http://localhost:8080'}, {}, 403),
            'https origin': ({'Origin': 'https://localhost'}, {}, 403),
            'null origin': ({'Origin': 'null'}, {}, 403),
            'no origin or referer': ({}, {}, 403),
            'other referer': ({'Referer': 'http://evil.example/products/classic'}, {}, 403),
            'origin wins over referer': ({'Origin': 'http://evil.example', 'Referer': ORIGIN + '/'}, {}, 403),
            'cross-site fetch': ({'Origin': ORIGIN, 'Sec-Fetch-Site': 'cross-site'}, {}, 403),
        }
        for name, (headers, body, status) in cases.items():
            with self.subTest(name):
                self.assert_rejected(self.ask(self.client(), LOCAL_Q, headers, **body), status)
        self.assertEqual(self.ask(self.client(), LOCAL_Q, {'Referer': ORIGIN + '/products/classic'}).status_code, 200)
        self.assertEqual(self.ask(self.client(), LOCAL_Q, {'Origin': ORIGIN, 'Sec-Fetch-Site': 'same-origin'})
                         .status_code, 200)

    def test_sixth_question_within_a_minute_gets_429(self):
        client = self.client()
        for _ in range(5):
            self.assertEqual(self.ask(client, LOCAL_Q).status_code, 200)
        self.now[0] += 59
        response = self.ask(client, FACTUAL_Q)
        self.assert_rejected(response, 429)
        self.assertEqual(response.get_json()['error'], storefront.SLOW_DOWN)
        self.assertEqual(self.post.requests, [])  # refused before brew.answer
        other = client.post('/api/chat', json={'question': LOCAL_Q}, headers={'Origin': ORIGIN},
                            environ_base={'REMOTE_ADDR': '192.0.2.7'})
        self.assertEqual(other.status_code, 200)  # the limit is per client address
        self.now[0] += 2  # the first five are now more than a minute old
        self.assertEqual(self.ask(client, LOCAL_Q).status_code, 200)


class Failures(ChatTest):
    def test_provider_errors_give_a_friendly_message_and_never_the_details(self):
        secret = 'SYNTHETIC-detail-' + tg.GEMINI_KEY
        cases = {
            'timeout': (TimeoutError(secret), storefront.BUSY, 1),
            'HTTP 429': (urllib.error.HTTPError('https://x.invalid', 429, secret, {}, io.BytesIO(secret.encode())),
                         storefront.BUSY, 1),
            'HTTP 503': (urllib.error.HTTPError('https://x.invalid', 503, secret, {}, io.BytesIO(secret.encode())),
                         storefront.BUSY, 1),
            'empty answer': (provider.ProviderError(secret), storefront.BUSY, 1),
            'missing key': (None, storefront.OFF, 0),
        }
        for name, (error, message, calls) in cases.items():
            with self.subTest(name):
                if error is None:
                    del os.environ['GEMINI_API_KEY']
                else:
                    self.fake_post(error=error)
                    if isinstance(error, urllib.error.HTTPError):
                        self.addCleanup(error.close)
                with self.assertLogs('daily_brew.storefront', 'WARNING') as logs:
                    response = self.ask(self.client(), FACTUAL_Q)
                text = response.get_data(as_text=True)
                data = response.get_json()
                self.assertEqual(response.status_code, 503)
                self.assertEqual((data['answer'], data['route'], data['provider_calls']), (message, 'retrieval', calls))
                self.assertEqual((data['input_tokens'], data['output_tokens']), (None, None))
                for leak in (tg.GEMINI_KEY, 'SYNTHETIC-detail', 'Traceback', FACTUAL_Q):
                    self.assertNotIn(leak, text)
                    self.assertNotIn(leak, '\n'.join(logs.output))  # the log names only the error class and status
                self.assertNotIn(type(error).__name__ if error else 'MissingCredentials', text)
                os.environ.update(FREE)

    def test_tracking_handoff_is_kept_when_the_ai_part_fails(self):
        self.fake_post(error=TimeoutError('SYNTHETIC'))
        question = 'Where is my parcel? Also how long does an opened bottle stay good in the fridge?'
        with self.assertLogs('daily_brew.storefront', 'WARNING'):
            data = self.ask(self.client(), question).get_json()
        self.assertEqual(data['route'], 'tracking_retrieval')
        self.assertEqual(data['answer'], brew.plan(question)['reply'] + '\n\n' + storefront.BUSY)


class Privacy(ChatTest):
    def test_the_key_never_reaches_the_page_or_any_json(self):
        client = self.client()
        responses = [self.ask(client, q) for q in (FACTUAL_Q, LOCAL_Q, '')]
        self.fake_post(error=TimeoutError(tg.GEMINI_KEY))
        with self.assertLogs('daily_brew.storefront', 'WARNING'):
            responses.append(self.ask(client, FACTUAL_Q))
        responses += [self.ask(client, LOCAL_Q) for _ in range(3)]  # the last one is rate limited
        self.assertEqual([r.status_code for r in responses], [200, 200, 400, 503, 200, 429, 429])
        for text in [self.page(client, s) for s in ('classic', 'hazelnut')] + [r.get_data(as_text=True)
                                                                             for r in responses]:
            self.assertNotIn(tg.GEMINI_KEY, text)
            self.assertNotIn('GEMINI_API_KEY', text)

    def test_questions_are_never_logged(self):
        marker = 'SYNTHETIC-private-question-marker'
        records = []
        handler = logging.Handler(logging.DEBUG)
        handler.emit = records.append
        root = logging.getLogger()
        old_level = root.level
        root.addHandler(handler)
        root.setLevel(logging.DEBUG)
        self.addCleanup(root.removeHandler, handler)
        self.addCleanup(root.setLevel, old_level)
        client = self.client()
        stderr = []
        for question in (f'{FACTUAL_Q} {marker}', f'{LOCAL_Q} {marker}'):
            self.ask(client, question)
            stderr.append(self.stderr)
        self.fake_post(error=TimeoutError('SYNTHETIC'))
        self.ask(client, f'{FACTUAL_Q} {marker}')
        stderr.append(self.stderr)
        logged = '\n'.join(r.getMessage() for r in records) + '\n'.join(stderr)
        self.assertIn('provider-call', logged)  # the provider's own trace line, without the question
        self.assertNotIn(marker, logged)


if __name__ == '__main__':
    unittest.main()
