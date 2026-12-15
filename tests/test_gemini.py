"""Offline tests for the Gemini adapter (ADR-053) and the free-tier budget rule (ADR-054).

Run python -X utf8 -m unittest tests.test_gemini -v. Every key, model, response and price here is SYNTHETIC.
Importing test_provider installs the network guard, so no test can open a connection.
"""
import contextlib, io, json, os, urllib.error, urllib.request
from decimal import Decimal
from pathlib import Path
from unittest import mock

from tests import test_provider as tp  # installs the network guard on import
from tests import test_evaluate as te
import baseline, evaluate, provider
from tools import publish_run, smoke

GEMINI_KEY = 'AIzaSYNTHETIC-not-a-real-key-000000'
GEMINI_MODEL = 'synthetic-gemini-model'
RETURNED = 'synthetic-gemini-model-001'
REAL_POST = provider.gemini_post  # kept before any test patches it
FREE = dict(PROVIDER='gemini', GEMINI_API_KEY=GEMINI_KEY, GEMINI_MODEL=GEMINI_MODEL, FREE_TIER_NO_BILLING='yes')


def setUpModule():
    te.setUpModule()  # the repo template copy, a temporary .env path, and guards on results/ and evidence/


def reply(text='SYNTHETIC gemini answer', finish='STOP', usage=None, thought=None, **extra):
    """A generateContent-shaped SYNTHETIC response."""
    parts = ([{'text': thought, 'thought': True}] if thought else []) + ([{'text': text}] if text else [])
    data = {'candidates': [{'content': {'role': 'model', 'parts': parts}, 'finishReason': finish}],
            'modelVersion': RETURNED, 'responseId': 'synthetic-response-1'}
    if usage is not False:
        data['usageMetadata'] = usage or {'promptTokenCount': 1500, 'cachedContentTokenCount': 1024,
                                          'candidatesTokenCount': 40, 'thoughtsTokenCount': 12}
    return data | extra


class FakePost:
    """Replaces provider.gemini_post. Records each request; returns `data` or raises `error`."""
    def __init__(self, data=None, error=None):
        self.data, self.error, self.requests = data, error, []

    def __call__(self, model, api_key, body):
        self.requests.append((model, api_key, body))
        if self.error:
            raise self.error
        return self.data(body) if callable(self.data) else self.data


class GeminiTest(tp.OfflineTest):
    def setUp(self):
        super().setUp()
        os.environ.update(PROVIDER='gemini', GEMINI_API_KEY=GEMINI_KEY, GEMINI_MODEL=GEMINI_MODEL)

    def fake_post(self, data=None, error=None):
        post = FakePost(reply() if data is None and error is None else data, error)
        patcher = mock.patch.object(provider, 'gemini_post', post)
        patcher.start()
        self.addCleanup(patcher.stop)
        return post

    def test_request_is_the_documented_body_and_the_key_stays_in_a_header(self):
        post = self.fake_post()
        self.call_llm()
        self.assertEqual(post.requests, [(GEMINI_MODEL, GEMINI_KEY, {
            'systemInstruction': {'parts': [{'text': tp.SYSTEM}]},
            'contents': [{'role': 'user', 'parts': [{'text': tp.USER}]}],
            'generationConfig': {'maxOutputTokens': 220}})])
        sent = []

        class Opener:
            def open(self, request, timeout):
                sent.append((request, timeout))
                return contextlib.nullcontext(io.BytesIO(b'{"ok": true}'))

        with mock.patch.object(urllib.request, 'build_opener', return_value=Opener()) as build:
            self.assertEqual(REAL_POST('model/../x', GEMINI_KEY, {'a': 1}), {'ok': True})
        request, timeout = sent[0]
        self.assertEqual(timeout, provider.TIMEOUT_S)
        self.assertEqual(request.full_url, 'https://generativelanguage.googleapis.com/v1beta/models/'
                                           'model%2F..%2Fx:generateContent')  # a model name cannot change the path
        self.assertNotIn(GEMINI_KEY, request.full_url)
        self.assertEqual(request.get_header('X-goog-api-key'), GEMINI_KEY)
        self.assertEqual(json.loads(request.data), {'a': 1})
        self.assertIn(provider.NoRedirect, build.call_args.args)
        self.assertIsNone(provider.NoRedirect().redirect_request(request, None, 302, 'Found', {}, 'https://x.invalid'))

    def test_real_post_is_stopped_by_the_network_guard_and_recorded(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(tp.NetworkBlocked):
            baseline.call_llm(tp.SYSTEM, tp.USER)
        self.assertTrue(tp.NETWORK_ATTEMPTS)
        tp.NETWORK_ATTEMPTS.clear()  # the attempt was this test's purpose
        self.assertEqual(provider.CALLS[0]['error'], 'NetworkBlocked')

    def test_success_maps_usage_counts_thinking_as_output_and_drops_thought_text(self):
        self.fake_post(reply(thought='SYNTHETIC hidden reasoning'))
        result, err = self.call_llm()
        self.assertEqual(result, ('SYNTHETIC gemini answer', 1500, 52))
        self.assertEqual(provider.CALLS, [dict(
            requested_model=GEMINI_MODEL, model_id=RETURNED, response_id='synthetic-response-1', status='completed',
            incomplete_reason=None, input_tokens=1500, cached_input_tokens=1024, cache_write_tokens=None,
            output_tokens=52, reasoning_tokens=12, error=None)])
        self.assertEqual(err.splitlines(), ['provider-call ' + json.dumps(provider.CALLS[0])])
        self.assertNotIn(GEMINI_KEY, err)

    def test_omitted_zero_counts_are_zero_but_missing_usage_is_none(self):
        self.fake_post(reply(usage={'promptTokenCount': 900, 'candidatesTokenCount': 30}))
        self.assertEqual(self.call_llm()[0][1:], (900, 30))
        self.assertEqual([provider.CALLS[0][k] for k in ('cached_input_tokens', 'reasoning_tokens')], [0, 0])
        provider.CALLS.clear()
        self.fake_post(reply(usage=False))
        result, err = self.call_llm()
        self.assertEqual(result[1:], (None, None))
        self.assertIsNone(provider.CALLS[0]['output_tokens'])
        self.assertIn('no usage', err)

    def test_max_tokens_is_kept_and_flagged_incomplete(self):
        self.fake_post(reply(finish='MAX_TOKENS'))
        result, err = self.call_llm()
        self.assertEqual(result[0], 'SYNTHETIC gemini answer')
        self.assertEqual((provider.CALLS[0]['status'], provider.CALLS[0]['incomplete_reason']),
                         ('incomplete', 'max_output_tokens'))
        self.assertIn('warning: response incomplete', err)

    def test_unusable_answers_raise_and_keep_their_usage(self):
        cases = [(reply(finish='SAFETY'), 'safety'), (reply(text='', finish='MAX_TOKENS'), 'incomplete'),
                 ({'promptFeedback': {'blockReason': 'SAFETY'}, 'usageMetadata': {'promptTokenCount': 10}},
                  'blocked_safety'), ({}, 'no_candidate')]
        for data, status in cases:
            with self.subTest(status=status):
                provider.CALLS.clear()
                self.fake_post(data)
                self.assert_failure_recorded(provider.ProviderError, 'ProviderError')
                self.assertEqual(provider.CALLS[0]['status'], status)
        self.assertEqual(provider.CALLS[0]['input_tokens'], None)  # {} had no usage: never a guessed 0

    def test_http_errors_record_the_status_code_but_never_the_body(self):
        body = io.BytesIO(b'SYNTHETIC body that echoes ' + GEMINI_KEY.encode())
        error = urllib.error.HTTPError('https://x.invalid', 429, 'Too Many Requests', {}, body)
        self.addCleanup(error.close)
        self.fake_post(error=error)
        self.assert_failure_recorded(urllib.error.HTTPError, 'HTTPError 429')
        self.assertNotIn(GEMINI_KEY, json.dumps(provider.CALLS))

    def test_settings_are_checked_before_any_request(self):
        post = self.fake_post()
        for change, message in (({'PROVIDER': 'mistral'}, 'PROVIDER must be one of'),
                                ({'GEMINI_API_KEY': ' '}, 'GEMINI_API_KEY'), ({'GEMINI_MODEL': ''}, 'GEMINI_MODEL')):
            with self.subTest(change=change), mock.patch.dict(os.environ, change):
                with self.assertRaises(provider.MissingCredentials) as caught:
                    baseline.call_llm(tp.SYSTEM, tp.USER)
                self.assertIn(message, str(caught.exception))
        self.assertEqual((post.requests, provider.CALLS), ([], []))
        with mock.patch.dict(os.environ, PROVIDER=' Gemini '):  # OPENAI_* settings are present but unused
            self.call_llm()
        self.assertEqual(post.requests[0][:2], (GEMINI_MODEL, GEMINI_KEY))

    def test_warm_up_builds_tls_once_and_sends_nothing(self):
        post = self.fake_post()
        with mock.patch.object(provider, '_TLS', []):
            provider.warm_up()
            first = provider.tls_context()
            provider.warm_up()
            self.assertIs(provider.tls_context(), first)
        self.assertEqual((post.requests, provider.CALLS), ([], []))


class FreeTierTest(te.EvalTest):
    """The ₹0 budget stays: only Gemini plus the owner's no-billing statement makes the billable worst case 0."""
    def setUp(self):
        super().setUp()
        os.environ.update(FREE, BUDGET_INR='0')
        self.post = FakePost(lambda body: reply(usage={'promptTokenCount': len(json.dumps(body)) // 4,
                                                       'candidatesTokenCount': 40, 'thoughtsTokenCount': 8}))
        patcher = mock.patch.object(provider, 'gemini_post', self.post)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_zero_budget_refuses_unless_gemini_and_the_statement_are_both_present(self):
        for change, allowed in (({}, True), ({'FREE_TIER_NO_BILLING': 'no'}, False),
                                ({'FREE_TIER_NO_BILLING': None}, False), ({'PROVIDER': 'openai'}, False),
                                ({'BUDGET_INR': '-1'}, False), ({'INPUT_USD_PER_MILLION': '0'}, False)):
            with self.subTest(change=change), mock.patch.dict(os.environ):
                for key, value in change.items():
                    os.environ.pop(key) if value is None else os.environ.__setitem__(key, value)
                values = evaluate.env_values()
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    worst, problems = evaluate.spend(values, 4000, 30)
                self.assertEqual(problems == [], allowed, problems)
                if allowed:
                    self.assertGreater(worst, 0)  # the theoretical published-price figure is still computed
                    self.assertIn('billable worst case INR: 0', out.getvalue())
                    self.assertIn('theoretical', out.getvalue())
        self.assertEqual(self.post.requests, [])

    def test_smoke_follows_the_same_rule(self):
        def smoke_run(*argv):
            out = io.StringIO()
            with contextlib.chdir(te.ROOT), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                smoke.main(list(argv))
            return out.getvalue()

        with mock.patch.dict(os.environ, tp.SMOKE_SETTINGS, **FREE, BUDGET_INR='0'):
            out = smoke_run()
            self.assertIn('provider=gemini', out)
            self.assertIn('billable worst case INR: 0', out)
            self.assertEqual(self.post.requests, [])
            out = smoke_run('--live')
            self.assertEqual(len(self.post.requests), 1)
            self.assertIn(RETURNED, out)
            self.assertNotIn(GEMINI_KEY, out)
            for change in ({'FREE_TIER_NO_BILLING': 'maybe'}, {'PROVIDER': 'openai'}):
                with self.subTest(change=change), mock.patch.dict(os.environ, change):
                    self.assertRaises(SystemExit, smoke_run, '--live')
        self.assertEqual(len(self.post.requests), 1)

    def test_paired_run_records_provider_settings_and_the_statement(self):
        folder, out = self.run_eval('--live')
        manifest, rows, attempts = te.load(folder)
        self.assertEqual(manifest['status'], 'complete', out)
        self.assertEqual([manifest[k] for k in ('provider', 'requested_model', 'model_id', 'free_tier_no_billing',
                                                'budget_inr', 'settings')],
                         ['gemini', GEMINI_MODEL, RETURNED, True, '0', json.loads(json.dumps(evaluate.GEMINI_SETTINGS))])
        self.assertGreater(Decimal(manifest['worst_case_inr']), 0)
        self.assertIn('Actual expenditure: not measured here; expected INR 0',
                      (folder / 'summary.md').read_text(encoding='utf-8'))
        model_rows = [r for r in rows if r['provider_calls']]
        self.assertTrue(model_rows)
        self.assertTrue(all(r['output_tokens'] == 48 for r in model_rows))  # 40 answer + 8 thinking tokens
        with mock.patch.dict(os.environ, FREE_TIER_NO_BILLING='no'), self.assertRaises(SystemExit) as caught:
            self.run_eval('--live', '--resume', folder.name)
        for why in ('FREE_TIER_NO_BILLING differs from the run', 'BUDGET_INR must each be a finite number above zero'):
            self.assertIn(why, str(caught.exception))
        with mock.patch.dict(os.environ, GEMINI_MODEL='synthetic-other'), self.assertRaises(SystemExit) as caught:
            self.run_eval('--live', '--resume', folder.name)
        self.assertIn('complete', str(caught.exception))

    def test_resume_refuses_a_changed_provider_model_or_statement(self):
        normal = self.post.data

        def fail_fourth(body):
            if len(self.post.requests) == 4:
                raise TimeoutError('SYNTHETIC timeout')
            return normal(body)
        self.post.data = fail_fourth
        folder, _ = self.run_eval('--live')
        self.assertEqual(te.load(folder)[0]['status'], 'incomplete')
        self.post.data = normal
        for change, why in (({'GEMINI_MODEL': 'synthetic-other'}, 'GEMINI_MODEL differs'),
                            ({'PROVIDER': 'openai', 'BUDGET_INR': '100000'}, 'PROVIDER differs')):
            with self.subTest(change=change), mock.patch.dict(os.environ, change), \
                    self.assertRaises(SystemExit) as caught:
                self.run_eval('--live', '--resume', folder.name)
            self.assertIn(why, str(caught.exception))

    def test_publish_scan_catches_google_keys(self):
        leak = self.tmp / 'leak.txt'
        leak.write_text(f'GEMINI_API_KEY={GEMINI_KEY}\nx-goog-api-key: abc\n', encoding='utf-8')
        found = publish_run.scan(self.tmp, [leak])
        self.assertEqual(len(found), 4, found)
        self.assertNotIn(GEMINI_KEY, '\n'.join(found))


class StaleKbTest(te.EvalTest):
    def test_a_price_change_without_rebuilding_the_kb_blocks_the_live_run(self):
        sdk = self.install_sdk()
        _, out = self.run_eval()
        self.assertIn('KB OK', out)
        path = self.root / 'products' / 'hazelnut.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        path.write_text(json.dumps(data | {'price_inr': data['price_inr'] + 6}), encoding='utf-8')
        with self.assertRaises(SystemExit) as caught:
            self.run_eval('--live')
        self.assertIn('stale KB: stale kb-017', str(caught.exception))
        self.assertEqual((sdk.requests, provider.CALLS), ([], []))
        self.assertFalse(self.results.exists())
