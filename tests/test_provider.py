"""Offline tests for the provider adapter and the smoke check. Run python -X utf8 -m unittest -v from the root.

Every key, model, price and response here is fake. No test may open a network connection.
"""
import ast, contextlib, io, json, math, os, shutil, socket, subprocess, sys, tempfile, unittest
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

# Network guard, installed at import so unittest discovery also guards test_offline.py.
NETWORK_ATTEMPTS = []

class NetworkBlocked(RuntimeError):
    pass

def _blocked(name):
    def refuse(*args, **kwargs):
        NETWORK_ATTEMPTS.append((name, args))
        raise NetworkBlocked(f'a test tried to use the network: {name}')
    return refuse

socket.socket.connect = _blocked('connect')
socket.socket.connect_ex = _blocked('connect_ex')
socket.create_connection = _blocked('create_connection')
socket.getaddrinfo = _blocked('getaddrinfo')

import baseline, provider
from tools import smoke
from tools.report import usd

ROOT = Path(__file__).resolve().parents[1]
FAKE_KEY = 'sk-test-not-a-real-key'
FAKE_MODEL = 'fake-model'
RETURNED_MODEL = 'fake-model-2026-01-01'  # deliberately differs from the requested alias
SYSTEM, USER = 'fake system prompt', 'fake question?'
TOKEN_KEYS = ('input_tokens', 'cached_input_tokens', 'cache_write_tokens', 'output_tokens')
SMOKE_SETTINGS = dict(INPUT_USD_PER_MILLION='2', OUTPUT_USD_PER_MILLION='4', USD_TO_INR='80', BUDGET_INR='100000',
                      PRICE_DATE='synthetic', PRICE_SOURCE='synthetic', FX_DATE='synthetic',
                      FX_SOURCE='synthetic')  # synthetic, not real prices
FROZEN = [q.strip() for q in (ROOT / 'eval' / 'questions.txt').read_text(encoding='utf-8').splitlines() if q.strip()]

class APITimeoutError(Exception):
    """Local stand-in: the real openai.APITimeoutError is not a builtin TimeoutError."""

def fake_usage(input_tokens=1200, output_tokens=40, cached=0, cache_write=0, details=True):
    token_details = SimpleNamespace(cached_tokens=cached, cache_write_tokens=cache_write) if details else None
    return SimpleNamespace(input_tokens=input_tokens, output_tokens=output_tokens, input_tokens_details=token_details)

def fake_response(usage, text='fake answer', status='completed', reason=None):
    return SimpleNamespace(id='resp_fake_001', model=RETURNED_MODEL, status=status, output_text=text, usage=usage,
                           incomplete_details=SimpleNamespace(reason=reason) if reason else None)

class FakeOpenAIModule:
    """Replaces provider.openai. Records every client and request; never opens a socket."""
    def __init__(self, response=None, error=None):
        self.response, self.error = response, error
        self.client_kwargs, self.requests, self.context_events = [], [], []

    def OpenAI(self, **kwargs):
        self.client_kwargs.append(kwargs)
        return FakeClient(self)

class FakeClient:
    def __init__(self, sdk):
        self.sdk = sdk
        self.responses = SimpleNamespace(create=self.create)

    def __enter__(self):
        self.sdk.context_events.append('enter')
        return self

    def __exit__(self, *exc_info):
        self.sdk.context_events.append('exit')
        return False

    def create(self, **kwargs):
        self.sdk.requests.append(kwargs)
        if self.sdk.error:
            raise self.sdk.error
        return self.sdk.response

def setUpModule():
    # The real .env is never read: settings come only from the patched environment or a temp file.
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    patcher = mock.patch.object(provider, 'ENV_PATH', Path(tmp.name) / 'absent.env')
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)

class OfflineTest(unittest.TestCase):
    def setUp(self):
        self.addCleanup(self.assert_no_network, 'this test')
        self.assert_no_network('an earlier test or module')
        env = mock.patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for key in [k for k in os.environ if k.startswith(('OPENAI_', 'GEMINI_')) or k in SMOKE_SETTINGS
                    or k in ('PROVIDER', 'FREE_TIER_NO_BILLING')]:
            del os.environ[key]
        os.environ.update(OPENAI_API_KEY=FAKE_KEY, OPENAI_MODEL=FAKE_MODEL)
        provider.CALLS.clear()

    def assert_no_network(self, who):
        attempts = NETWORK_ATTEMPTS[:]
        NETWORK_ATTEMPTS.clear()  # report each leak once, against the test that made it
        self.assertEqual(attempts, [], f'{who} attempted network access')

    def fake_sdk(self, response=None, error=None):
        sdk = FakeOpenAIModule(response, error)
        patcher = mock.patch.object(provider, 'openai', sdk)
        patcher.start()
        self.addCleanup(patcher.stop)
        return sdk

    def call_llm(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            result = baseline.call_llm(SYSTEM, USER)
        return result, err.getvalue()

    def assert_failure_recorded(self, error, error_name):
        """Call once, expect error, and check both the recorder and the one stderr trace line."""
        err = io.StringIO()
        with contextlib.redirect_stderr(err), self.assertRaises(error):
            baseline.call_llm(SYSTEM, USER)
        self.assertEqual(len(provider.CALLS), 1)
        self.assertEqual(provider.CALLS[0]['error'], error_name)
        self.assertEqual(err.getvalue().splitlines(), ['provider-call ' + json.dumps(provider.CALLS[0])])

class NetworkGuardTest(OfflineTest):
    def test_guard_blocks_every_connection_route(self):
        before = len(NETWORK_ATTEMPTS)
        with socket.socket() as sock:  # loopback only, so even a broken guard sends nothing off the machine
            sock.settimeout(1)
            self.assertRaises(NetworkBlocked, sock.connect, ('127.0.0.1', 9))
            self.assertRaises(NetworkBlocked, sock.connect_ex, ('127.0.0.1', 9))
        self.assertRaises(NetworkBlocked, socket.create_connection, ('127.0.0.1', 9), 1)
        self.assertRaises(NetworkBlocked, socket.getaddrinfo, 'localhost', 9)
        self.assertEqual([name for name, _ in NETWORK_ATTEMPTS[before:]],
                         ['connect', 'connect_ex', 'create_connection', 'getaddrinfo'])
        del NETWORK_ATTEMPTS[before:]  # remove only this self-test's intentional attempts

IMPORT_CHECK = r'''
import os, socket, sys
def refuse(*args, **kwargs):
    raise SystemExit('import tried the network or .env')
sys.addaudithook(lambda event, args: event == 'open' and str(args[0]).endswith('.env') and refuse())
socket.socket.connect = socket.socket.connect_ex = socket.create_connection = socket.getaddrinfo = refuse
import baseline, provider
print(provider.CALLS, sorted(k for k in os.environ if k.startswith('OPENAI_')))
'''

class ProviderTest(OfflineTest):
    def test_import_needs_no_key_file_or_network(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith('OPENAI_')}
        with tempfile.TemporaryDirectory() as tmp:  # a copy beside a real .env, so reading it at import would show
            for name in ('baseline.py', 'provider.py'):
                shutil.copyfile(ROOT / name, Path(tmp) / name)
            (Path(tmp) / '.env').write_text(f'OPENAI_API_KEY={FAKE_KEY}\nOPENAI_MODEL={FAKE_MODEL}\n', encoding='utf-8')
            child = subprocess.run([sys.executable, '-X', 'utf8', '-c', IMPORT_CHECK], cwd=tmp, env=env,
                                   capture_output=True, text=True, timeout=120)
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(child.stdout.strip(), '[] []')

    def test_results_file_is_written_as_utf8(self):
        # Without encoding="utf-8", Windows writes cp1252 and the run fails on the rupee sign after the paid calls.
        tree = ast.parse((ROOT / 'baseline.py').read_text(encoding='utf-8'))
        opens = [node for node in ast.walk(tree) if isinstance(node, ast.Call) and getattr(node.func, 'id', None) == 'open'
                 and node.args and getattr(node.args[0], 'value', None) == 'results_baseline.json']
        self.assertEqual(len(opens), 1)
        self.assertEqual({k.arg: getattr(k.value, 'value', None) for k in opens[0].keywords}.get('encoding'), 'utf-8')

    def test_answer_sends_every_kb_entry_exactly_once(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        with contextlib.chdir(ROOT), contextlib.redirect_stderr(io.StringIO()):
            result = baseline.answer(USER)
            expected_prompt = baseline.SYSTEM_PROMPT.format(kb=baseline.load_kb())
        self.assertEqual(set(result), {'question', 'answer', 'input_tokens', 'output_tokens', 'latency_s'})
        self.assertEqual([result[k] for k in ('question', 'answer', 'input_tokens', 'output_tokens')],
                         [USER, 'fake answer', 1200, 40])
        self.assertEqual(len(sdk.requests), 1)
        instructions = sdk.requests[0]['instructions']
        self.assertEqual(instructions, expected_prompt)
        self.assertEqual(sdk.requests[0]['input'], USER)
        paths = sorted((ROOT / 'kb').glob('*.json'))
        self.assertEqual(len(paths), 17)
        for path in paths:  # whole raw files, not sentences: some sentences repeat across entries
            self.assertEqual(instructions.count(path.read_text(encoding='utf-8')), 1, path.name)
        decoder, tail = json.JSONDecoder(), instructions.split('KNOWLEDGE BASE:\n', 1)[1]
        entries, pos = [], 0
        while tail[pos:].strip():
            entry, pos = decoder.raw_decode(tail, len(tail) - len(tail[pos:].lstrip()))
            entries.append(entry)
        self.assertEqual(entries, [json.loads(p.read_text(encoding='utf-8')) for p in paths])
        self.assertEqual([e['id'] for e in entries], [f'kb-{n:03d}' for n in range(1, 18)])

    def test_request_is_exactly_the_documented_call(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        self.call_llm()
        self.assertEqual(sdk.requests, [dict(model=FAKE_MODEL, instructions=SYSTEM, input=USER, store=False,
                                             reasoning={'effort': 'none'}, max_output_tokens=220)])
        self.assertEqual(sdk.client_kwargs, [dict(api_key=FAKE_KEY, timeout=provider.TIMEOUT_S, max_retries=0)])
        timeout = sdk.client_kwargs[0]['timeout']
        self.assertTrue(isinstance(timeout, (int, float)) and math.isfinite(timeout) and 0 < timeout <= 120, timeout)
        self.assertEqual(sdk.context_events, ['enter', 'exit'])

    def test_success_returns_usage_and_records_returned_model(self):
        self.fake_sdk(fake_response(fake_usage(input_tokens=1200, output_tokens=40, cached=0, cache_write=0)))
        result, err = self.call_llm()
        self.assertEqual(result, ('fake answer', 1200, 40))
        self.assertEqual(provider.CALLS, [dict(
            requested_model=FAKE_MODEL, model_id=RETURNED_MODEL, response_id='resp_fake_001', status='completed',
            incomplete_reason=None, input_tokens=1200, cached_input_tokens=0, cache_write_tokens=0,
            output_tokens=40, error=None)])
        self.assertIs(type(provider.CALLS[0]['cached_input_tokens']), int)  # a verified 0, not None or False
        self.assertNotIn(FAKE_KEY, repr(provider.CALLS))
        # One trace line, so a caller that discards CALLS (baseline.py) still keeps the returned model ID.
        self.assertEqual(err.splitlines(), ['provider-call ' + json.dumps(provider.CALLS[0])])
        self.assertIn(RETURNED_MODEL, err)
        self.assertNotIn(FAKE_KEY, err)

    def test_cached_tokens_stay_inside_total_input(self):
        self.fake_sdk(fake_response(fake_usage(input_tokens=1500, output_tokens=60, cached=1152)))
        (_, input_tokens, output_tokens), _ = self.call_llm()
        record = provider.CALLS[0]
        self.assertEqual((input_tokens, output_tokens, record['cached_input_tokens']), (1500, 60, 1152))
        row = {k: record[k] for k in ('input_tokens', 'cached_input_tokens', 'output_tokens')}
        synthetic_rates = dict(input_rate=2, cached_rate=1, output_rate=4)  # synthetic, never real prices
        self.assertEqual(usd(row, synthetic_rates), Decimal((1500 - 1152) * 2 + 1152 * 1 + 60 * 4) / 1_000_000)

    def test_missing_usage_is_none_not_zero(self):
        self.fake_sdk(fake_response(None))
        result, err = self.call_llm()
        self.assertEqual(result, ('fake answer', None, None))
        self.assertEqual([provider.CALLS[0][k] for k in TOKEN_KEYS], [None] * 4)
        self.assertIn('usage', err.lower())
        provider.CALLS.clear()
        self.fake_sdk(fake_response(fake_usage(details=False)))
        self.assertEqual(self.call_llm()[0], ('fake answer', 1200, 40))
        self.assertEqual([provider.CALLS[0][k] for k in TOKEN_KEYS], [1200, None, None, 40])

    def test_timeout_propagates_once_and_is_recorded(self):
        sdk = self.fake_sdk(error=APITimeoutError('fake timeout'))
        self.assert_failure_recorded(APITimeoutError, 'APITimeoutError')
        self.assertEqual(len(sdk.requests), 1)
        self.assertEqual([provider.CALLS[0][k] for k in TOKEN_KEYS], [None] * 4)

    def test_failed_or_empty_response_raises_and_is_recorded(self):
        # A response that arrived but holds no usable answer must never become a stored empty answer.
        for status, text in (('failed', ''), ('cancelled', 'fake text'), (None, 'fake text'),
                             ('completed', ''), ('completed', None), ('incomplete', '')):
            with self.subTest(status=status, text=text):
                provider.CALLS.clear()
                self.fake_sdk(fake_response(fake_usage(), text=text, status=status))
                self.assert_failure_recorded(provider.ProviderError, 'ProviderError')
                self.assertEqual(provider.CALLS[0]['status'], status)
                self.assertEqual(provider.CALLS[0]['input_tokens'], 1200)  # billed usage is still kept
        self.assertTrue(issubclass(provider.ProviderError, RuntimeError))

    def test_error_after_the_response_is_recorded(self):
        response = fake_response(fake_usage())
        del response.output_text  # e.g. an SDK or response shape change
        self.fake_sdk(response)
        self.assert_failure_recorded(AttributeError, 'AttributeError')
        self.assertEqual(provider.CALLS[0]['model_id'], RETURNED_MODEL)

    def test_missing_credentials_raise_before_any_client(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        self.assertTrue(issubclass(provider.MissingCredentials, RuntimeError))
        for missing, other, value in (('OPENAI_API_KEY', 'OPENAI_MODEL', None), ('OPENAI_MODEL', 'OPENAI_API_KEY', '  ')):
            with self.subTest(missing=missing), mock.patch.dict(os.environ):
                if value is None:
                    del os.environ[missing]
                else:
                    os.environ[missing] = value  # blank counts as missing
                with self.assertRaises(provider.MissingCredentials) as caught:
                    baseline.call_llm(SYSTEM, USER)
                message = str(caught.exception)
                self.assertIn(missing, message)
                self.assertNotIn(other, message)
                self.assertNotIn(FAKE_KEY, message)
        self.assertEqual((sdk.client_kwargs, sdk.requests, provider.CALLS), ([], [], []))

    def test_missing_sdk_raises_before_recording(self):
        with mock.patch.object(provider, 'openai', None), self.assertRaises(RuntimeError) as caught:
            baseline.call_llm(SYSTEM, USER)
        self.assertIn('requirements.txt', str(caught.exception))
        self.assertNotIn(FAKE_KEY, str(caught.exception))
        self.assertEqual(provider.CALLS, [])

    def test_env_file_is_read_and_process_env_wins(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        del os.environ['OPENAI_API_KEY'], os.environ['OPENAI_MODEL']
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / '.env'
            env_file.write_text(f'OPENAI_API_KEY="{FAKE_KEY}"\nOPENAI_MODEL=fake-model-from-file\n'
                                '# OPENAI_MODEL=commented-out-model\n', encoding='utf-8')  # comment last, so parsing it would win
            before = dict(os.environ)
            with mock.patch.object(provider, 'ENV_PATH', env_file):
                self.call_llm()
                self.assertEqual(dict(os.environ), before)  # the file is read, never exported
                os.environ['OPENAI_MODEL'] = FAKE_MODEL
                self.call_llm()
        self.assertEqual([c['api_key'] for c in sdk.client_kwargs], [FAKE_KEY, FAKE_KEY])
        self.assertEqual([r['model'] for r in sdk.requests], ['fake-model-from-file', FAKE_MODEL])

    def test_env_file_syntax(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / '.env'
            env_file.write_text(
                '﻿# comment line\n\n'
                'export OPENAI_MODEL=fake-model-from-file\n'
                'INPUT_USD_PER_MILLION=0.20  # synthetic, per 1M\n'
                f'OPENAI_API_KEY="{FAKE_KEY}"  # quoted, then a comment\n'
                "PRICE_SOURCE='https://example.invalid/pricing #top'\n"
                'FX_SOURCE=https://example.invalid/fx#today\n'
                'BROKEN="unterminated\n'
                'NO_EQUALS_SIGN\n', encoding='utf-8')
            self.assertEqual(provider.read_env_file(env_file), {
                'OPENAI_MODEL': 'fake-model-from-file', 'INPUT_USD_PER_MILLION': '0.20', 'OPENAI_API_KEY': FAKE_KEY,
                'PRICE_SOURCE': 'https://example.invalid/pricing #top', 'FX_SOURCE': 'https://example.invalid/fx#today',
                'BROKEN': '"unterminated'})

    def test_incomplete_response_is_returned_and_flagged(self):
        self.fake_sdk(fake_response(fake_usage(), text='fake truncated ans', status='incomplete',
                                    reason='max_output_tokens'))
        (text, _, _), err = self.call_llm()
        self.assertEqual(text, 'fake truncated ans')
        self.assertEqual([provider.CALLS[0][k] for k in ('status', 'incomplete_reason', 'error')],
                         ['incomplete', 'max_output_tokens', None])
        self.assertIn('warning: response incomplete (max_output_tokens)', err)

    def test_warm_up_builds_one_client_and_sends_nothing(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            provider.warm_up()
        self.assertEqual(sdk.client_kwargs, [dict(api_key=FAKE_KEY, timeout=provider.TIMEOUT_S, max_retries=0)])
        self.assertEqual(sdk.context_events, ['enter', 'exit'])  # the client is closed again
        self.assertEqual((sdk.requests, provider.CALLS, err.getvalue()), ([], [], ''))
        del os.environ['OPENAI_API_KEY']
        self.assertRaises(provider.MissingCredentials, provider.warm_up)
        with mock.patch.object(provider, 'openai', None), mock.patch.dict(os.environ, OPENAI_API_KEY=FAKE_KEY):
            self.assertRaises(RuntimeError, provider.warm_up)

    def test_recorder_is_one_list_growing_once_per_request(self):
        calls = provider.CALLS
        self.fake_sdk(fake_response(fake_usage()))
        self.call_llm()
        self.assertIs(provider.CALLS, calls)
        self.assertEqual(len(calls), 1)
        self.fake_sdk(error=APITimeoutError('fake timeout'))
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(APITimeoutError):
            baseline.call_llm(SYSTEM, USER)
        self.assertIs(provider.CALLS, calls)
        self.assertEqual([r['error'] for r in calls], [None, 'APITimeoutError'])

class SmokeTest(OfflineTest):
    def run_smoke(self, *argv, cwd=ROOT):
        out = io.StringIO()
        with contextlib.chdir(cwd), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            smoke.main(list(argv))  # main() chdirs to the root; contextlib.chdir restores the cwd afterwards
        return out.getvalue()

    def prompt_bytes(self, question=smoke.QUESTION):
        with contextlib.chdir(ROOT):
            return len((baseline.SYSTEM_PROMPT.format(kb=baseline.load_kb()) + question).encode('utf-8'))

    def test_plan_covers_the_frozen_questions(self):
        self.assertNotIn(smoke.QUESTION.casefold(), {q.casefold() for q in FROZEN})
        self.assertEqual(len(FROZEN), 15)
        self.assertGreaterEqual(smoke.PLANNED_CALLS, 1 + len(FROZEN) + 2 * len(FROZEN))  # smoke, starter, paired run
        bound = smoke.input_bound(self.prompt_bytes())
        for question in FROZEN:  # the bound uses the smoke question; every frozen prompt must still fit with framing room
            self.assertLessEqual(self.prompt_bytes(question) + 50, bound, question)

    def test_runs_the_same_from_any_working_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = self.run_smoke(cwd=tmp)
        self.assertIn(f'KB files in prompt=17 prompt_bytes={self.prompt_bytes()} ', out)

    def test_reports_where_key_and_model_come_from(self):
        self.assertIn('from environment', self.run_smoke().split('\n')[0])
        del os.environ['OPENAI_API_KEY'], os.environ['OPENAI_MODEL']
        with tempfile.TemporaryDirectory() as tmp:
            env_file = Path(tmp) / '.env'
            env_file.write_text(f'OPENAI_API_KEY={FAKE_KEY}\nOPENAI_MODEL=fake-model-from-file\n', encoding='utf-8')
            with mock.patch.object(provider, 'ENV_PATH', env_file), \
                    mock.patch.dict(os.environ, OPENAI_BASE_URL='https://example.invalid/v1'):
                out = self.run_smoke()
        self.assertEqual(out.split('\n')[0], 'model=fake-model-from-file from .env; key=set from .env')
        self.assertIn('OPENAI_BASE_URL', out)
        self.assertNotIn('example.invalid', out)  # names only, never values
        self.assertNotIn(FAKE_KEY, out)

    def test_rates_must_be_finite_and_above_zero(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        for key in smoke.NUMBERS:
            for bad in ('0', '-80', 'Infinity', 'NaN', '0.20 # per 1M', 'abc'):
                with self.subTest(key=key, value=bad), mock.patch.dict(os.environ, SMOKE_SETTINGS, **{key: bad}):
                    for argv in ((), ('--live',)):
                        with self.assertRaises(SystemExit) as caught:
                            self.run_smoke(*argv)
                        self.assertIn(key, str(caught.exception))
        self.assertEqual((sdk.client_kwargs, provider.CALLS), ([], []))

    def test_worst_case_matches_hand_arithmetic(self):
        values = dict(INPUT_USD_PER_MILLION='2', OUTPUT_USD_PER_MILLION='4', USD_TO_INR='80')  # synthetic
        self.assertEqual(smoke.input_bound(1000), 1000 + smoke.FRAMING_TOKENS)
        per_call = Decimal((1000 + smoke.FRAMING_TOKENS) * 2 + 220 * 4) / 1_000_000 * 80
        self.assertEqual(smoke.worst_case_inr(1000, values, calls=1), per_call)
        self.assertEqual(smoke.worst_case_inr(1000, values), per_call * smoke.PLANNED_CALLS)
        self.assertIsInstance(smoke.worst_case_inr(1000, values), Decimal)

    def test_without_live_nothing_is_sent(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        for settings in ({}, SMOKE_SETTINGS):
            with self.subTest(rates=bool(settings)), mock.patch.dict(os.environ, settings):
                self.assertNotIn(FAKE_KEY, self.run_smoke())
        self.assertEqual((sdk.client_kwargs, provider.CALLS), ([], []))

    def test_live_is_blocked_without_rates_or_over_budget(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        self.assertEqual(len(smoke.NEEDED), 8)
        for missing in smoke.NEEDED:
            with self.subTest(missing=missing), mock.patch.dict(os.environ, SMOKE_SETTINGS):
                del os.environ[missing]
                self.assertRaises(SystemExit, self.run_smoke, '--live')
        one_call = smoke.worst_case_inr(self.prompt_bytes(), SMOKE_SETTINGS, calls=1)
        # Enough for one call but not for the whole plan: the budget guards every planned call, not just this one.
        for budget in (one_call * 2, smoke.worst_case_inr(self.prompt_bytes(), SMOKE_SETTINGS) - one_call / 2):
            with self.subTest(budget=budget), mock.patch.dict(os.environ, SMOKE_SETTINGS, BUDGET_INR=str(budget)):
                self.assertRaises(SystemExit, self.run_smoke, '--live')
        self.assertEqual((sdk.client_kwargs, provider.CALLS), ([], []))

    def test_the_zero_rupee_budget_blocks_every_live_call(self):
        """Owner decision 2026-12-14 (DECISIONS.md ADR-045): budget ₹0, paid execution disabled by default."""
        self.assertIn('BUDGET_INR=0\n', (ROOT / '.env.example').read_text(encoding='utf-8'))
        sdk = self.fake_sdk(fake_response(fake_usage()))
        with mock.patch.dict(os.environ, SMOKE_SETTINGS, BUDGET_INR='0'):
            for argv in (('--live',), ()):
                with self.subTest(argv=argv):
                    self.assertRaises(SystemExit, self.run_smoke, *argv)
        self.assertEqual((sdk.client_kwargs, sdk.requests, provider.CALLS), ([], [], []))

    def test_live_sends_one_request_and_never_prints_the_key(self):
        sdk = self.fake_sdk(fake_response(fake_usage()))
        with mock.patch.dict(os.environ, SMOKE_SETTINGS):
            out = self.run_smoke('--live')
        self.assertEqual(len(sdk.requests), 1)
        self.assertEqual(sdk.requests[0]['input'], smoke.QUESTION)
        self.assertIn('LIVE RESULT', out)
        self.assertIn('resp_fake_001', out)  # the recorder trace is printed
        self.assertNotIn(FAKE_KEY, out)

class ArchiveTest(OfflineTest):
    def test_archive_moves_output_with_input_hashes_and_never_overwrites(self):
        from datetime import datetime, timezone
        from tools.archive_starter import archive, OUTPUT, TRACE
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for folder in ('kb', 'eval'):
                shutil.copytree(ROOT / folder, root / folder)
            for name in ('baseline.py', 'provider.py'):
                shutil.copyfile(ROOT / name, root / name)
            self.assertRaises(SystemExit, archive, root)  # nothing to archive yet
            first = b'[{"answer": "FAKE test data, not a real run"}]'
            trace = b'provider-call {"model_id": "FAKE test trace"}\n'
            (root / OUTPUT).write_bytes(first)
            (root / TRACE).write_bytes(trace)
            now = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
            folder = archive(root, now)
            self.assertEqual(folder, root / 'results' / 'starter-20260102T030405Z')
            self.assertEqual([(folder / n).read_bytes() for n in (OUTPUT, TRACE)], [first, trace])
            self.assertFalse((root / OUTPUT).exists() or (root / TRACE).exists())  # moved, not copied
            inputs = json.loads((folder / 'inputs.json').read_text(encoding='utf-8'))
            self.assertEqual(inputs['archived_at_utc'], now.isoformat())
            hashed = set(inputs['sha256'])
            self.assertEqual(len([h for h in hashed if h.startswith('kb/')]), 17)
            self.assertTrue({'eval/questions.txt', 'eval/expected.md', 'baseline.py', 'provider.py'} <= hashed)
            self.assertFalse(any(Path(h).is_absolute() for h in hashed))  # no local paths or user names
            # A failed rerun writes nothing, so there is nothing stale left to archive again.
            self.assertRaises(SystemExit, archive, root, datetime(2026, 1, 3, tzinfo=timezone.utc))
            # Same timestamp: refuse before moving, so the new output stays where it is.
            (root / OUTPUT).write_bytes(b'[{"answer": "FAKE second run"}]')
            self.assertRaises(FileExistsError, archive, root, now)
            self.assertEqual((folder / OUTPUT).read_bytes(), first)
            self.assertTrue((root / OUTPUT).is_file())
            # Without the trace the output is still archived, with a warning that model IDs were not kept.
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                second = archive(root, datetime(2026, 1, 4, tzinfo=timezone.utc))
            self.assertTrue((second / OUTPUT).is_file())
            self.assertIn('model IDs', err.getvalue())
        self.assertFalse((ROOT / 'results').exists() and any((ROOT / 'results').glob('starter-2026010*')))

if __name__ == '__main__':
    unittest.main()
