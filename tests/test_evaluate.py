"""Offline tests for evaluate.py and tools/publish_run.py. Run python -X utf8 -m unittest tests.test_evaluate -v.

Every key, model, price, FX rate, answer and grade here is SYNTHETIC and labelled so in the files written.
Every run is written to a temporary folder; the real results/ and evidence/ are checked to stay untouched.
Importing test_provider installs its network guard and supplies the fake OpenAI SDK.
"""
import contextlib, csv, hashlib, io, json, os, shutil, tempfile, unittest
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from unittest import mock

from tests import test_provider as tp  # installs the network guard on import
import baseline, evaluate, provider
from tools import publish_run, smoke
from tools.report import digests, report, summarize, usd

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ('run_id', 'question_id', 'arm', 'question', 'answer', 'route', 'retrieved_ids', 'model_id',
          'input_tokens', 'cached_input_tokens', 'output_tokens', 'elapsed_s', 'starter_latency_s',
          'provider_calls', 'error', 'attempt_id')  # typed from docs/MEASUREMENT.md, not imported from evaluate
SYNTHETIC_ENV = dict(INPUT_USD_PER_MILLION='2', CACHED_INPUT_USD_PER_MILLION='1', OUTPUT_USD_PER_MILLION='4',
                     USD_TO_INR='80', BUDGET_INR='100000', PRICE_DATE='SYNTHETIC-DATE',
                     PRICE_SOURCE='SYNTHETIC test rates, not real prices', FX_DATE='SYNTHETIC-DATE',
                     FX_SOURCE='SYNTHETIC test FX, not a real rate')
ANSWER = 'SYNTHETIC answer from a fake SDK, not a real model response'
LOCAL = {5: 'health', 6: 'health', 7: 'unsupported', 8: 'tracking', 11: 'unsupported'}  # the fake arm's routes only
SMALL_KB = '{"id": "synthetic", "topic": "test", "text": "SYNTHETIC entry for offline tests"}\n'
NOW = datetime(2026, 1, 2, 3, 4, 5, tzinfo=timezone.utc)
ALL_ARMS = [(arm, q) for q in range(1, 16) for arm in evaluate.arm_order(q)]
COPY_DIRS = ('kb', 'products', 'config', 'eval', 'docs', 'prompts',
             *(f'.claude/skills/brew-{name}' for name in ('plan', 'eval', 'ui', 'audit')))
COPY_FILES = ('baseline.py', 'CLAUDE.md', '.env.example', 'AI_NOTES.md', 'tools/fixture-lock.json')
TEMPLATE = None  # a fixture-only copy of the repo, made once per module


def setUpModule():
    global TEMPLATE
    tmp = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(tmp.cleanup)
    base = Path(tmp.name)
    # The real .env is never read, and a forgotten folder argument can never reach the real results/ or evidence/.
    for target, name, value in ((provider, 'ENV_PATH', base / 'absent.env'), (evaluate, 'RESULTS', base / 'guard-results'),
                                (publish_run, 'EVIDENCE', base / 'guard-evidence')):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        unittest.addModuleCleanup(patcher.stop)
    TEMPLATE = base / 'template'
    for folder in COPY_DIRS:
        shutil.copytree(ROOT / folder, TEMPLATE / folder, ignore=shutil.ignore_patterns('__pycache__'))
    for name in COPY_FILES:
        (TEMPLATE / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, TEMPLATE / name)


def repo_state():
    """Metadata only, never file contents: the real results/ folder's own timestamp, and evidence/ names, sizes, times."""
    results = ROOT / 'results'
    evidence = sorted((p.relative_to(ROOT).as_posix(), p.stat().st_size, p.stat().st_mtime_ns)
                      for p in (ROOT / 'evidence').rglob('*'))
    return (results.stat().st_mtime_ns if results.exists() else None), evidence


def load(folder):
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    return manifest, evaluate.read_jsonl(folder / 'records.jsonl'), evaluate.read_jsonl(folder / 'attempts.jsonl')


def fill_grades(folder):
    """SYNTHETIC grades, written only inside a temporary folder so that report() can be exercised."""
    with (ROOT / 'eval' / 'grades.csv').open(encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row.update(baseline_good='1', optimized_good='1', baseline_reason='SYNTHETIC grade, offline test',
                   optimized_reason='SYNTHETIC grade, offline test')
    with (folder / 'grades.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (folder / 'grades.csv').open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


class FakeSDK(tp.FakeOpenAIModule):
    """SYNTHETIC fake SDK. Usage grows with the prompt; request number fail_at raises `error` or returns `special`."""
    def __init__(self, fail_at=None, error=None, special=None):
        super().__init__()
        self.fail_at, self.fail_error, self.special = fail_at, error, special

    @property
    def error(self):
        return self.fail_error if len(self.requests) == self.fail_at else None

    @error.setter
    def error(self, value):
        pass  # the parent's constructor assigns it; failures are set per request instead

    @property
    def response(self):
        if len(self.requests) == self.fail_at and self.special is not None:
            return self.special
        tokens = len(self.requests[-1]['instructions'] + self.requests[-1]['input']) // 4
        return tp.fake_response(tp.fake_usage(tokens, 40, cached=512 if tokens >= 512 else 0), text=ANSWER)

    @response.setter
    def response(self, value):
        pass


class EvalTest(tp.OfflineTest):
    def setUp(self):
        super().setUp()
        before = repo_state()
        self.addCleanup(lambda: self.assertEqual(repo_state(), before, 'the real results/ or evidence/ changed'))
        self.addCleanup(lambda: self.assertFalse(evaluate.RESULTS.exists() or publish_run.EVIDENCE.exists()))
        for key in SYNTHETIC_ENV:
            os.environ.pop(key, None)
        os.environ.update(SYNTHETIC_ENV)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root, self.results, self.evidence = self.tmp / 'root', self.tmp / 'results', self.tmp / 'evidence'
        shutil.copytree(TEMPLATE, self.root)
        self.questions = evaluate.questions_of(self.root)
        self.events = []

    def install_sdk(self, **failure):
        self.sdk = FakeSDK(**failure)
        patcher = mock.patch.object(provider, 'openai', self.sdk)
        patcher.start()
        self.addCleanup(patcher.stop)
        return self.sdk

    def watch_warm_up(self):
        real = provider.warm_up

        def warm_up():
            self.events.append(('warm_up',))
            real()
        patcher = mock.patch.object(provider, 'warm_up', warm_up)
        patcher.start()
        self.addCleanup(patcher.stop)

    def fake_arms(self, mutate=None):
        """The real baseline.answer (through the fake SDK) and a fake optimized arm with SYNTHETIC routes."""
        def baseline_arm(question):
            self.events.append(('baseline', self.questions.index(question) + 1, len(provider.CALLS)))
            return baseline.answer(question)

        def optimized_arm(question):
            qid = self.questions.index(question) + 1
            self.events.append(('optimized', qid, len(provider.CALLS)))
            if mutate:
                mutate(qid)
            if qid in LOCAL:
                return dict(question=question, answer='SYNTHETIC local reply from a fake arm', route=LOCAL[qid],
                            retrieved_ids=[], input_tokens=0, output_tokens=0, provider_calls=0)
            text, tokens_in, tokens_out = baseline.call_llm(baseline.SYSTEM_PROMPT.format(kb=SMALL_KB), question)
            return dict(question=question, answer=text, route='retrieval', retrieved_ids=['kb-001'],
                        input_tokens=tokens_in, output_tokens=tokens_out, provider_calls=1)
        return {'baseline': baseline_arm, 'optimized': optimized_arm}

    def run_eval(self, *argv, arms=None, real=False, now=NOW):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            folder = evaluate.main(list(argv), root=self.root, results=self.results, now=now,
                                   arms=None if real else (arms or self.fake_arms()))
        return folder, out.getvalue()

    def graded_copy(self, folder):
        copy = self.tmp / 'graded' / folder.name
        shutil.copytree(folder, copy)
        return copy, fill_grades(copy)


class PairedRunTest(EvalTest):
    def test_synthetic_paired_run_end_to_end(self):
        sdk = self.install_sdk()
        self.watch_warm_up()
        provider.CALLS.append(dict(model_id='SYNTHETIC stale record'))  # must never reach a row
        folder, out = self.run_eval('--live')
        manifest, rows, attempts = load(folder)
        self.assertEqual(folder, self.results / 'run-20260102T030405Z')
        self.assertEqual(manifest['status'], 'complete', out)
        # Alternating order, warm-up before the first timed call, and an empty recorder at every arm entry.
        self.assertEqual(self.events, [('warm_up',)] + [(arm, q, 0) for arm, q in ALL_ARMS])
        self.assertEqual([manifest['arm_order'][k] for k in ('1', '2')],
                         [['baseline', 'optimized'], ['optimized', 'baseline']])
        self.assertEqual((len(sdk.client_kwargs), len(sdk.requests)), (1 + 25, 25))  # warm-up client sends nothing
        for request in sdk.requests:  # what the fake SDK received matches the declared settings
            self.assertEqual([request['store'], request['reasoning'], request['max_output_tokens']],
                             [manifest['settings'][k] for k in ('store', 'reasoning', 'max_output_tokens')])
        self.assertEqual({(k['timeout'], k['max_retries']) for k in sdk.client_kwargs},
                         {(manifest['settings']['timeout_s'], manifest['settings']['retries'])})
        # Records: exactly the schema keys, one accepted row per arm and question.
        self.assertEqual(len(rows), 30)
        for row in rows:
            self.assertEqual(tuple(row), SCHEMA)
        by = {(r['arm'], r['question_id']): r for r in rows}
        self.assertEqual(set(by), set(ALL_ARMS))
        kb_ids = [f'kb-{n:03d}' for n in range(1, 18)]
        for q in range(1, 16):
            b, o = by['baseline', q], by['optimized', q]
            self.assertEqual([b['route'], b['retrieved_ids'], b['provider_calls'], b['model_id'], b['cached_input_tokens']],
                             ['baseline', kb_ids, 1, tp.RETURNED_MODEL, 512])  # read from provider.CALLS
            self.assertIsInstance(b['starter_latency_s'], float)
            self.assertIsNone(o['starter_latency_s'])
            for row in (b, o):
                self.assertEqual([row['question'], row['error'], row['run_id']],
                                 [self.questions[q - 1], None, manifest['run_id']])
                self.assertGreater(row['elapsed_s'], 0)
            if q in LOCAL:  # 5, 7 and 11 run right after a baseline call: no inherited usage
                self.assertEqual([o[k] for k in ('route', 'retrieved_ids', 'model_id', 'input_tokens',
                                                 'cached_input_tokens', 'output_tokens', 'provider_calls')],
                                 [LOCAL[q], [], None, 0, 0, 0, 0])
            else:
                self.assertEqual([o['route'], o['provider_calls'], o['model_id'], o['cached_input_tokens']],
                                 ['retrieval', 1, tp.RETURNED_MODEL, 0])
                self.assertLess(o['input_tokens'], b['input_tokens'])
        # Manifest.
        size = evaluate.prompt_bytes(self.root, self.questions)
        self.assertEqual(manifest['worst_case_inr'], f'{smoke.worst_case_inr(size, SYNTHETIC_ENV, 30):.4f}')
        self.assertEqual([manifest[k] for k in ('mode', 'model_id', 'requested_model', 'input_rate', 'cached_rate',
                                                'output_rate', 'inr_per_usd', 'price_source', 'budget_inr')],
                         ['live', tp.RETURNED_MODEL, tp.FAKE_MODEL, '2', '1', '4', '80',
                          SYNTHETIC_ENV['PRICE_SOURCE'], '100000'])
        self.assertEqual((manifest['hashes'], manifest['hashes_match_after']), (digests(ROOT), True))
        self.assertEqual(manifest['prompt_sha256'], hashlib.sha256(baseline.SYSTEM_PROMPT.encode('utf-8')).hexdigest())
        self.assertEqual([manifest['settings'][k] for k in ('store', 'max_output_tokens', 'retries', 'warm_up')],
                         [False, 220, 0, True])
        self.assertTrue({'runtime', 'code_revision', 'started_utc', 'finished_utc'} <= set(manifest))
        self.assertEqual((manifest['attempts_file'], manifest['pairs_file'], len(manifest['passes'])),
                         ('attempts.jsonl', 'pairs.jsonl', 1))
        # Attempts: one line per arm call, with its provider records.
        self.assertEqual([(a['arm'], a['question_id']) for a in attempts], ALL_ARMS)
        self.assertTrue(all(a['succeeded'] and a['error'] is None and not a['incomplete'] for a in attempts))
        self.assertTrue(all('accepted' not in a for a in attempts))  # acceptance belongs to pairs, not requests
        # Pairs: one line per question, naming both attempts, all accepted.
        pairs = evaluate.read_jsonl(folder / 'pairs.jsonl')
        self.assertEqual([(p['question_id'], p['accepted'], p['error']) for p in pairs],
                         [(q, True, None) for q in range(1, 16)])
        self.assertEqual([p['attempt_ids'] for p in pairs],
                         [[a['attempt_id'] for a in attempts if a['question_id'] == q] for q in range(1, 16)])
        self.assertEqual({a['pair_id'] for a in attempts}, {p['pair_id'] for p in pairs})
        self.assertEqual(sum(len(a['calls']) for a in attempts), 25)
        self.assertNotIn(tp.FAKE_KEY, ''.join(p.read_text(encoding='utf-8') for p in folder.iterdir()))
        # grades.csv stays blank; tools.report accepts the rows once SYNTHETIC grades fill a COPY.
        self.assertEqual((folder / 'grades.csv').read_bytes(), (ROOT / 'eval' / 'grades.csv').read_bytes())
        copy, grades = self.graded_copy(folder)
        questions = (ROOT / 'eval' / 'questions.txt').read_text(encoding='utf-8').splitlines()
        table = summarize(rows, grades, manifest, questions)
        self.assertIn('Local group [5, 6, 7, 8, 11]', table)
        self.assertEqual(report(copy), table)
        self.assertEqual((folder / 'grades.csv').read_bytes(), (ROOT / 'eval' / 'grades.csv').read_bytes())
        # Summary: descriptive, with the two disjoint groups priced by tools.report.usd.
        text = (folder / 'summary.md').read_text(encoding='utf-8')
        retrieval = [q for q in range(1, 16) if q not in LOCAL]
        for name, ids, arm in (('Skipped-call', sorted(LOCAL), 'baseline'), ('Skipped-call', sorted(LOCAL), 'optimized'),
                               ('Retrieval', retrieval, 'baseline'), ('Retrieval', retrieval, 'optimized')):
            chosen = [by[arm, q] for q in ids]
            tokens = [sum(r[k] for r in chosen) for k in ('input_tokens', 'cached_input_tokens', 'output_tokens')]
            inr = sum(usd(r, manifest) for r in chosen) * 80
            self.assertIn(f'| {name} | {ids} | {arm} | ' + ' | '.join(map(str, tokens)) + f' | {inr:.6f} |', text)
        for expected in ('Status: **complete**', 'Accepted pairs (both arms succeeded; the only scored rows): 15/15',
                         'Pairs started but not accepted: 0', 'Arm requests: 30, succeeded 30, failed 0',
                         'Succeeded but not scored, because the other arm failed or the pair was interrupted: none',
                         'truncated) model answers, kept as observations: none',
                         'Provider calls: baseline 15, optimized 10',
                         'Calls avoided by local routes: 5, question IDs [5, 6, 7, 8, 11]',
                         'health 2, retrieval 10, tracking 1, unsupported 2', 'SYNTHETIC test rates', 'Grades are blank',
                         f"`python -X utf8 tools/report.py results/{manifest['run_id']}`"):
            self.assertIn(expected, text)

    def test_real_baseline_and_brew_end_to_end_with_fake_sdk(self):
        """Never skipped: it fails until brew.py, retrieval.py and routing.py exist and import."""
        sdk = self.install_sdk()
        folder, out = self.run_eval('--live', real=True)
        manifest, rows, attempts = load(folder)
        self.assertEqual(manifest['status'], 'complete', out + json.dumps(attempts[-1:]))
        self.assertEqual(len(rows), 30)
        for row in rows:
            self.assertEqual(tuple(row), SCHEMA)
            self.assertGreater(row['elapsed_s'], 0)
        local = [r for r in rows if r['provider_calls'] == 0]
        for row in local:
            self.assertEqual([row[k] for k in ('arm', 'model_id', 'input_tokens', 'cached_input_tokens', 'output_tokens')],
                             ['optimized', None, 0, 0, 0])
            self.assertIn(row['route'], evaluate.LOCAL_ROUTES)
        self.assertEqual(len(sdk.requests), 30 - len(local))
        copy, _ = self.graded_copy(folder)
        self.assertIn('| optimized |', report(copy))
        self.assertEqual((folder / 'grades.csv').read_bytes(), (ROOT / 'eval' / 'grades.csv').read_bytes())


class ReviewTest(unittest.TestCase):
    """evaluate.review on hand-made SYNTHETIC arm results and provider records."""
    def test_accepts_only_reconciled_rows(self):
        ids = ['kb-001', 'kb-002']
        call = dict(model_id='SYNTHETIC-model', status='completed', input_tokens=100, cached_input_tokens=20,
                    output_tokens=10, error=None)
        base = dict(answer='SYNTHETIC answer', input_tokens=100, output_tokens=10, latency_s=0.5)
        model = dict(base, route='retrieval', retrieved_ids=['kb-001'], provider_calls=1)
        local = dict(answer='SYNTHETIC reply', route='health', retrieved_ids=[], input_tokens=0, output_tokens=0,
                     provider_calls=0)
        usage = dict(model_id='SYNTHETIC-model', input_tokens=100, cached_input_tokens=20, output_tokens=10)
        self.assertEqual(evaluate.review('baseline', base, [call], ids), (dict(
            usage, route='baseline', retrieved_ids=ids, starter_latency_s=0.5, provider_calls=1), None))
        self.assertEqual(evaluate.review('optimized', model, [call], ids), (dict(
            usage, route='retrieval', retrieved_ids=['kb-001'], starter_latency_s=None, provider_calls=1), None))
        self.assertEqual(evaluate.review('optimized', local, [], ids), (dict(
            model_id=None, input_tokens=0, cached_input_tokens=0, output_tokens=0, route='health', retrieved_ids=[],
            starter_latency_s=None, provider_calls=0), None))
        for arm, result, calls, error in [
                ('baseline', base | dict(answer='  '), [call], 'EmptyAnswer'), ('baseline', None, [call], 'EmptyAnswer'),
                ('baseline', base, [], 'CallCountMismatch'), ('optimized', model, [call, call], 'CallCountMismatch'),
                ('optimized', model, [], 'CallCountMismatch'), ('optimized', local, [call], 'CallCountMismatch'),
                ('optimized', local | dict(route='retrieval'), [], 'InvalidLocalRow'),
                ('optimized', local | dict(input_tokens=5), [], 'InvalidLocalRow'),
                ('optimized', model | dict(route='health'), [call], 'InvalidLocalRow'),  # a paid call is never local
                ('optimized', model | dict(route=''), [call], 'InvalidRoute'),
                ('optimized', model | dict(retrieved_ids=None), [call], 'InvalidRoute'),
                ('optimized', model, [call | dict(error='APITimeoutError')], 'APITimeoutError'),
                ('baseline', base, [call | dict(cached_input_tokens=None)], 'MissingUsage'),
                ('baseline', base | dict(output_tokens=None), [call | dict(output_tokens=None)], 'MissingUsage'),
                ('baseline', base, [call | dict(input_tokens=True)], 'MissingUsage'),
                ('baseline', base, [call | dict(cached_input_tokens=101)], 'InvalidUsage'),
                ('baseline', base | dict(input_tokens=99), [call], 'UsageMismatch'),
                ('baseline', base, [call | dict(model_id=None)], 'MissingModelId')]:
            with self.subTest(arm=arm, result=result, calls=calls):
                self.assertEqual(evaluate.review(arm, result, calls, ids), (None, error))


class DuplicateGuardTest(EvalTest):
    def test_second_live_run_needs_new_run_and_never_overwrites(self):
        sdk = self.install_sdk()
        first, _ = self.run_eval('--live')
        before = {p.name: p.read_bytes() for p in first.iterdir()}
        later = datetime(2026, 1, 2, 3, 5, tzinfo=timezone.utc)
        with self.assertRaises(SystemExit) as caught:
            self.run_eval('--live', now=later)
        self.assertIn('--new-run', str(caught.exception))
        self.assertEqual([p.name for p in self.results.iterdir()], [first.name])
        self.assertEqual(len(sdk.requests), 25)
        with self.assertRaises(FileExistsError):  # same second, same run ID: refused, nothing overwritten
            self.run_eval('--live', '--new-run', now=NOW)
        second, _ = self.run_eval('--live', '--new-run', now=later)
        self.assertEqual(second.name, 'run-20260102T030500Z')
        self.assertEqual(load(second)[0]['status'], 'complete')
        self.assertEqual({p.name: p.read_bytes() for p in first.iterdir()}, before)
        for argv in (['--new-run'], ['--resume', first.name], ['--live', '--new-run', '--resume', first.name]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit):
                self.run_eval(*argv)

    def test_resume_reruns_both_arms_only_for_unaccepted_questions(self):
        self.install_sdk(fail_at=6, error=tp.APITimeoutError('SYNTHETIC fake timeout'))  # Q3 optimized, after Q3 baseline
        first, _ = self.run_eval('--live')
        manifest, rows, attempts = load(first)
        self.assertEqual((manifest['status'], evaluate.accepted_pairs(rows)), ('incomplete', {1, 2}))
        self.assertEqual([(a['arm'], a['question_id'], a['succeeded']) for a in attempts[-2:]],
                         [('baseline', 3, True), ('optimized', 3, False)])
        # The baseline request succeeded, but its pair was not accepted, and the ledgers must say so.
        pairs = evaluate.read_jsonl(first / 'pairs.jsonl')
        self.assertEqual([(p['pair_id'], p['accepted'], p['error']) for p in pairs],
                         [('q01-pass1', True, None), ('q02-pass1', True, None),
                          ('q03-pass1', False, 'optimized: APITimeoutError')])
        self.assertNotIn('q03-baseline-5', {r['attempt_id'] for r in rows})
        summary = (first / 'summary.md').read_text(encoding='utf-8')
        self.assertIn('Succeeded but not scored, because the other arm failed or the pair was interrupted: q03-baseline-5', summary)
        self.assertIn('Pairs started but not accepted: 1: q03-pass1 (optimized: APITimeoutError)', summary)
        ledger = (first / 'attempts.jsonl').read_text(encoding='utf-8')
        self.install_sdk()  # a healthy fake SDK
        with self.assertRaises(SystemExit):
            self.run_eval('--live')  # an incomplete earlier run still blocks a plain --live
        folder, out = self.run_eval('--live', '--resume', first.name)
        self.assertEqual(folder, first)
        self.assertEqual(self.events[6:], [(arm, q, 0) for arm, q in ALL_ARMS if q >= 3])  # Q3's baseline too
        manifest, rows, attempts = load(first)
        self.assertEqual(manifest['status'], 'complete', out)
        self.assertEqual((len(rows), len(manifest['passes'])), (30, 2))
        self.assertEqual(len({(r['arm'], r['question_id']) for r in rows}), 30)
        self.assertTrue((first / 'attempts.jsonl').read_text(encoding='utf-8').startswith(ledger))  # nothing deleted
        pairs = evaluate.read_jsonl(first / 'pairs.jsonl')
        self.assertEqual([p['pair_id'] for p in pairs if p['question_id'] == 3], ['q03-pass1', 'q03-pass2'])
        self.assertEqual([p['accepted'] for p in pairs], [True, True, False] + [True] * 13)
        self.assertIn('Succeeded but not scored, because the other arm failed or the pair was interrupted: q03-baseline-5',
                      (first / 'summary.md').read_text(encoding='utf-8'))
        self.assertEqual(len(attempts), 6 + 26)
        self.assertEqual(len({a['attempt_id'] for a in attempts}), 32)
        self.assertEqual({r['attempt_id'] for r in rows if r['question_id'] == 3}, {'q03-baseline-7', 'q03-optimized-8'})
        for run_id, reason in ((first.name, 'already complete'), ('run-missing', 'no run run-missing')):
            with self.subTest(run_id=run_id), self.assertRaises(SystemExit) as caught:
                self.run_eval('--live', '--resume', run_id)
            self.assertIn(reason, str(caught.exception))


    def test_resume_is_refused_when_anything_that_shapes_an_answer_changed(self):
        self.install_sdk(fail_at=6, error=tp.APITimeoutError('SYNTHETIC fake timeout'))
        first, _ = self.run_eval('--live')
        self.install_sdk()
        kb, code = self.root / 'kb' / 'kb-006.json', self.root / 'baseline.py'
        changes = [
            ('OPENAI_MODEL differs', lambda: mock.patch.dict(os.environ, OPENAI_MODEL='SYNTHETIC-other-model')),
            ('inputs differ', lambda: self.edited(kb)),
            ('provider settings differ', lambda: mock.patch.dict(evaluate.SETTINGS, max_output_tokens=999)),
            ('prompt template differs', lambda: mock.patch.object(baseline, 'SYSTEM_PROMPT', baseline.SYSTEM_PROMPT + ' ')),
            ('code differs', lambda: self.edited(code))]
        for reason, change in changes:
            with self.subTest(reason=reason), change(), self.assertRaises(SystemExit) as caught:
                self.run_eval('--live', '--resume', first.name)
            self.assertIn(reason, str(caught.exception))
        self.assertEqual(len(self.sdk.requests), 0)  # every refusal came before any request
        self.run_eval('--live', '--resume', first.name)
        self.assertEqual(load(first)[0]['status'], 'complete')

    @contextlib.contextmanager
    def edited(self, path):
        """Append a comment-like byte to a file for the duration of a with block."""
        original = path.read_bytes()
        path.write_bytes(original + b'\n# SYNTHETIC edit\n' if path.suffix == '.py' else original + b' ')
        try:
            yield
        finally:
            path.write_bytes(original)


class FailureTest(EvalTest):
    def test_ctrl_c_stops_the_run_and_still_finishes_the_manifest(self):
        self.install_sdk()

        def interrupt(qid):
            if qid == 2:
                raise KeyboardInterrupt
        folder, _ = self.run_eval('--live', arms=self.fake_arms(interrupt))
        manifest, rows, attempts = load(folder)
        self.assertEqual((manifest['status'], evaluate.accepted_pairs(rows)), ('incomplete', {1}))
        self.assertEqual(manifest['passes'][0]['aborted']['error'], 'KeyboardInterrupt')
        self.assertTrue((folder / 'summary.md').is_file())
        self.assertIn('interrupted before being closed (no pairs.jsonl line): none',
                      (folder / 'summary.md').read_text(encoding='utf-8'))

    def test_a_pair_killed_before_its_pairs_line_is_reported_as_interrupted(self):
        """A hard kill leaves requests in attempts.jsonl with no pairs.jsonl line; the summary must say so."""
        self.install_sdk()

        def interrupt(qid):
            if qid == 2:
                raise KeyboardInterrupt
        folder, _ = self.run_eval('--live', arms=self.fake_arms(interrupt))
        manifest, rows, attempts = load(folder)
        pairs = evaluate.read_jsonl(folder / 'pairs.jsonl')
        killed = pairs[-1]['pair_id']
        text = evaluate.summary(manifest, rows, attempts, pairs[:-1])  # as if the kill came before the line
        self.assertIn(f'interrupted before being closed (no pairs.jsonl line): {killed}', text)

    def test_timeout_aborts_and_is_recorded_without_its_message(self):
        sdk = self.install_sdk(fail_at=6, error=tp.APITimeoutError('SYNTHETIC fake timeout'))
        folder, _ = self.run_eval('--live')
        manifest, rows, attempts = load(folder)
        self.assertEqual(manifest['status'], 'incomplete')
        self.assertEqual(manifest['passes'][0]['aborted'], dict(question_id=3, arm='optimized', error='APITimeoutError'))
        self.assertEqual((len(sdk.requests), len(attempts), len(rows)), (6, 6, 4))  # stopped at once; no half pair kept
        self.assertEqual(evaluate.accepted_pairs(rows), {1, 2})
        failed = attempts[-1]
        self.assertEqual([failed[k] for k in ('succeeded', 'error', 'answer')], [False, 'APITimeoutError', None])
        self.assertEqual([c['error'] for c in failed['calls']], ['APITimeoutError'])
        for path in folder.iterdir():
            self.assertNotIn('SYNTHETIC fake timeout', path.read_text(encoding='utf-8'))
        summary = (folder / 'summary.md').read_text(encoding='utf-8')
        self.assertIn('Arm requests: 6, succeeded 5, failed 1: q03-optimized-6 APITimeoutError', summary)

    def test_provider_error_keeps_billed_usage(self):
        failed = tp.fake_response(tp.fake_usage(input_tokens=1500, output_tokens=7), text='', status='failed')
        self.install_sdk(fail_at=1, special=failed)
        folder, _ = self.run_eval('--live')
        manifest, rows, attempts = load(folder)
        self.assertEqual((manifest['status'], rows, len(attempts)), ('incomplete', [], 1))
        self.assertEqual([attempts[0][k] for k in ('succeeded', 'error')], [False, 'ProviderError'])
        self.assertEqual([attempts[0]['calls'][0][k] for k in ('status', 'input_tokens', 'output_tokens', 'error')],
                         ['failed', 1500, 7, 'ProviderError'])
        self.assertNotIn('no usable answer', (folder / 'attempts.jsonl').read_text(encoding='utf-8'))

    def test_missing_usage_is_not_accepted(self):
        for n, usage in enumerate((None, tp.fake_usage(details=False))):  # no usage at all; no cached-token detail
            with self.subTest(usage=usage):
                self.results = self.tmp / f'results-{n}'
                self.install_sdk(fail_at=1, special=tp.fake_response(usage, text=ANSWER))
                folder, _ = self.run_eval('--live')
                manifest, rows, attempts = load(folder)
                self.assertEqual((manifest['status'], rows, len(attempts)), ('incomplete', [], 1))
                self.assertEqual([attempts[0][k] for k in ('succeeded', 'error', 'answer')], [False, 'MissingUsage', ANSWER])

    def test_a_changed_model_id_is_not_accepted(self):
        other = tp.fake_response(tp.fake_usage(), text=ANSWER)
        other.model = 'SYNTHETIC-other-model'
        self.install_sdk(fail_at=2, special=other)
        manifest, rows, attempts = load(self.run_eval('--live')[0])
        self.assertEqual((manifest['status'], rows, attempts[1]['error']), ('incomplete', [], 'ModelIdMismatch'))

    def test_truncated_answer_is_accepted_and_flagged(self):
        self.install_sdk(fail_at=1, special=tp.fake_response(tp.fake_usage(), text='SYNTHETIC truncated answer',
                                                             status='incomplete', reason='max_output_tokens'))
        folder, _ = self.run_eval('--live')
        manifest, rows, attempts = load(folder)
        self.assertEqual(manifest['status'], 'complete')
        self.assertEqual([attempts[0][k] for k in ('succeeded', 'incomplete')], [True, True])
        self.assertEqual(sum(a['incomplete'] for a in attempts), 1)
        self.assertIn('kept as observations: q01-baseline-1 (in an accepted pair)',
                      (folder / 'summary.md').read_text(encoding='utf-8'))

    def test_inputs_changing_mid_run_make_it_incomplete_for_good(self):
        self.install_sdk()
        path = self.root / 'kb' / 'kb-006.json'
        original = path.read_bytes()

        def mutate(qid):
            if qid == 4:
                path.write_bytes(original + b' ')
        folder, _ = self.run_eval('--live', arms=self.fake_arms(mutate))
        manifest, rows, _ = load(folder)
        self.assertEqual((manifest['status'], manifest['hashes_match_after'], len(rows)), ('incomplete', False, 30))
        self.assertIn('Inputs unchanged after every pass: NO', (folder / 'summary.md').read_text(encoding='utf-8'))
        path.write_bytes(original)  # restored, yet the run can never be resumed to 'complete'
        with self.assertRaises(SystemExit) as caught:
            self.run_eval('--live', '--resume', folder.name)
        self.assertIn('inputs changed during an earlier pass', str(caught.exception))


class PreflightTest(EvalTest):
    def snapshot(self):
        return {p.relative_to(self.tmp).as_posix(): p.read_bytes() for p in self.tmp.rglob('*') if p.is_file()}

    def test_preflight_sends_nothing_and_writes_nothing(self):
        sdk = self.install_sdk()
        self.watch_warm_up()
        for rates in (True, False):
            with self.subTest(rates=rates), mock.patch.dict(os.environ):
                if not rates:
                    for key in SYNTHETIC_ENV:
                        del os.environ[key]
                before = self.snapshot()
                folder, out = self.run_eval()
                self.assertEqual((folder, self.snapshot()), (None, before))
                for expected in ('questions: 15', 'odd question IDs baseline first, even IDs optimized first',
                                 'max_output_tokens=220', 'retries=0', 'hashes OK', 'earlier live runs: none',
                                 'worst case INR: ' + ('' if rates else 'unavailable'),
                                 'No request sent and nothing written'):
                    self.assertIn(expected, out)
                self.assertNotIn(tp.FAKE_KEY, out)
        self.assertFalse(self.results.exists())
        self.assertEqual((sdk.client_kwargs, sdk.requests, provider.CALLS, self.events), ([], [], [], []))

    def test_worst_case_covers_every_planned_call(self):
        size = evaluate.prompt_bytes(self.root, self.questions)
        with contextlib.chdir(self.root):
            system = baseline.SYSTEM_PROMPT.format(kb=baseline.load_kb())
        self.assertEqual(size, max(len((system + q).encode('utf-8')) for q in self.questions))
        with contextlib.redirect_stdout(io.StringIO()):
            worst, problems = evaluate.spend(SYNTHETIC_ENV, size, 30)
        self.assertEqual((worst, problems), (Decimal((size + smoke.FRAMING_TOKENS) * 2 + 220 * 4) / 1_000_000 * 80 * 30, []))

    def test_live_is_refused_without_settings_with_bad_rates_or_over_budget(self):
        sdk = self.install_sdk()
        self.watch_warm_up()
        worst = smoke.worst_case_inr(evaluate.prompt_bytes(self.root, self.questions), SYNTHETIC_ENV, 30)
        cases = [({key: None}, key) for key in evaluate.NEEDED]
        cases += [({key: bad}, key) for key in evaluate.RATES for bad in ('0', '-80', 'NaN', 'Infinity', 'abc')]
        cases.append(({'BUDGET_INR': str(worst - Decimal('0.01'))}, 'exceeds BUDGET_INR'))
        cases.append(({'BUDGET_INR': '0'}, 'BUDGET_INR'))  # the owner's ₹0 budget (ADR-045) refuses every run
        for change, expected in cases:
            with self.subTest(change=change), mock.patch.dict(os.environ):
                for key, value in change.items():
                    if value is None:
                        del os.environ[key]
                    else:
                        os.environ[key] = value
                with self.assertRaises(SystemExit) as caught:
                    self.run_eval('--live')
                self.assertIn(expected, str(caught.exception))
                self.assertNotIn(tp.FAKE_KEY, str(caught.exception))
        expected_md = self.root / 'eval' / 'expected.md'
        expected_md.write_text(expected_md.read_text(encoding='utf-8') + 'SYNTHETIC edit\n', encoding='utf-8')
        with self.assertRaises(SystemExit) as caught:
            self.run_eval('--live')
        self.assertIn('starter audit failed', str(caught.exception))
        self.assertFalse(self.results.exists())
        self.assertEqual((sdk.client_kwargs, sdk.requests, provider.CALLS, self.events), ([], [], [], []))


class PublishTest(EvalTest):
    def graded_run(self):
        self.install_sdk()
        folder, _ = self.run_eval('--live')
        fill_grades(folder)  # SYNTHETIC grades, inside a temporary run folder only
        return folder

    def refused(self, folder):
        with self.assertRaises(SystemExit) as caught:
            publish_run.publish(folder, self.evidence)
        return str(caught.exception)

    def test_accepts_a_synthetic_graded_run_once(self):
        folder = self.graded_run()
        destination = publish_run.publish(folder, self.evidence)
        self.assertEqual(destination, self.evidence / 'runs' / folder.name)
        self.assertEqual(sorted(p.name for p in destination.iterdir()), sorted(publish_run.PAIRED + ('report.md',)))
        for name in publish_run.PAIRED:
            self.assertEqual((destination / name).read_bytes(), (folder / name).read_bytes())
        self.assertIn(report(folder), (destination / 'report.md').read_text(encoding='utf-8'))
        before = {p.name: p.read_bytes() for p in destination.iterdir()}
        self.assertIn('already exists', self.refused(folder))
        self.assertEqual({p.name: p.read_bytes() for p in destination.iterdir()}, before)

    def test_refuses_an_ungraded_or_incomplete_run(self):
        self.install_sdk()
        folder, _ = self.run_eval('--live')
        self.assertIn('ungraded', self.refused(folder))
        fill_grades(folder)
        manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        evaluate.write_json(folder / 'manifest.json', manifest | dict(status='incomplete'))
        self.assertIn("status is 'incomplete'", self.refused(folder))
        self.assertFalse(self.evidence.exists())

    def test_refuses_key_like_strings_and_emails_without_echoing_them(self):
        folder = self.graded_run()
        leak = ('SYNTHETIC leak: Incorrect API key provided: sk-proj-****wxyz. Authorization: Bearer abc. '
                'api_key OPENAI_API_KEY=abc mail fake.owner@example.com')
        with (folder / 'attempts.jsonl').open('a', encoding='utf-8') as f:
            f.write(json.dumps({'note': leak}) + '\n')
        message = self.refused(folder)
        for label in ('key-like "sk-"', '"Bearer " token', '"api_key"', '"OPENAI_API_KEY="', 'email address',
                      'masked key echo'):
            self.assertIn(f'attempts.jsonl line 31: {label}', message)
        for secret in ('sk-proj', 'wxyz', 'example.com', 'Bearer abc'):
            self.assertNotIn(secret, message)
        self.assertFalse(self.evidence.exists())
        clean = self.tmp / 'clean.txt'
        clean.write_text('risk-free, whisk-ed, a task-based plan, **bold** text', encoding='utf-8')
        self.assertEqual(publish_run.scan(self.tmp, [clean]), [])

    def test_refuses_files_outside_the_allowlist(self):
        folder = self.graded_run()
        (folder / 'extra').mkdir()
        (folder / 'extra' / 'notes.txt').write_text('SYNTHETIC extra file', encoding='utf-8')
        self.assertIn('extra/notes.txt: not on the allowlist', self.refused(folder))
        self.assertFalse(self.evidence.exists())

    def test_every_file_is_scanned_and_unreadable_text_is_refused(self):
        folder = self.graded_run()
        with (folder / 'summary.md').open('a', encoding='utf-8') as f:  # the file that sorts last
            f.write('SYNTHETIC traceback line: C:\\Users\\someone\\project\\evaluate.py\n')
        self.assertIn('summary.md line', self.refused(folder))
        source = self.results / 'starter-20260102T030405Z'
        source.mkdir(parents=True)
        (source / 'results_baseline.json').write_text('[{"answer": "FAKE test data"}]', encoding='utf-8')
        (source / 'inputs.json').write_text('{"note": "FAKE inputs"}', encoding='utf-8')
        # PowerShell 5.1 "2>" writes UTF-16. Without a byte-order mark it even decodes as UTF-8, and its NUL
        # bytes would hide a key from every pattern.
        (source / 'results_baseline_calls.txt').write_bytes('FAKE sk-proj-not-a-real-key\n'.encode('utf-16-le'))
        message = self.refused(source)
        self.assertIn('results_baseline_calls.txt: not plain UTF-8 text', message)
        self.assertNotIn('sk-proj', message)
        self.assertFalse(self.evidence.exists())

    def test_refuses_missing_files_and_a_renamed_run(self):
        folder = self.graded_run()
        (folder / 'summary.md').unlink()
        self.assertIn('summary.md: missing', self.refused(folder))
        other = self.graded_run_renamed(folder)
        self.assertIn('differs from the manifest run_id', self.refused(other))
        self.assertFalse(self.evidence.exists())

    def graded_run_renamed(self, folder):
        """A complete graded copy of the run under another folder name."""
        self.results = self.tmp / 'results-again'
        copy = self.graded_run()
        return copy.rename(copy.with_name('run-renamed'))

    def test_copies_a_starter_archive_once(self):
        source = self.results / 'starter-20260102T030405Z'
        source.mkdir(parents=True)
        files = {'results_baseline.json': '[{"answer": "FAKE test data, not a real run"}]',
                 'results_baseline_calls.txt': 'provider-call {"model_id": "FAKE test trace"}\n',
                 'inputs.json': '{"note": "FAKE inputs for an offline test"}'}
        for name, text in files.items():
            (source / name).write_text(text, encoding='utf-8')
        destination = publish_run.publish(source, self.evidence)
        self.assertEqual(destination, self.evidence / 'starter' / source.name)
        self.assertEqual({p.name: p.read_text(encoding='utf-8') for p in destination.iterdir()}, files)
        self.assertIn('already exists', self.refused(source))
        other = self.results / 'misc'
        other.mkdir()
        self.assertIn('neither a paired run', self.refused(other))


if __name__ == '__main__':
    unittest.main()
