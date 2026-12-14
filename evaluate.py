"""Serial paired evaluator: the employer's baseline.answer against brew.answer on the 15 frozen questions.

python -X utf8 evaluate.py                          preflight only; sends nothing and writes nothing
python -X utf8 evaluate.py --live                   one paid paired run into results/run-<UTC time>/
python -X utf8 evaluate.py --live --new-run         deliberately start another paid run after an earlier live run
python -X utf8 evaluate.py --live --resume RUN_ID   rerun both arms for every question without an accepted pair

This is measurement code, not production code, so it reads eval/. It never fills grades: the measured
table comes only from tools/report.py after the owner grades results/<run_id>/grades.csv.
"""
import argparse, contextlib, hashlib, json, os, platform, shutil, subprocess, time
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import baseline, catalog, provider
from tools import smoke
from tools.archive_starter import sdk_version
from tools.check_starter import audit
from tools.report import ARMS, digests, usd

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / 'results'
LOCAL_ROUTES = ('health', 'tracking', 'health_tracking', 'clarify', 'unsupported')  # tools/report.py's list
RATES = ('INPUT_USD_PER_MILLION', 'CACHED_INPUT_USD_PER_MILLION', 'OUTPUT_USD_PER_MILLION', 'USD_TO_INR', 'BUDGET_INR')
NEEDED = ('OPENAI_API_KEY', 'OPENAI_MODEL') + RATES + ('PRICE_DATE', 'PRICE_SOURCE', 'FX_DATE', 'FX_SOURCE')
ATTESTATION = smoke.ATTESTATION
TOKENS = ('input_tokens', 'cached_input_tokens', 'output_tokens')
CODE_FILES = ('baseline.py', 'provider.py', 'brew.py', 'routing.py', 'retrieval.py', 'catalog.py', 'evaluate.py')
RECORD_KEYS = ('run_id', 'question_id', 'arm', 'question', 'answer', 'route', 'retrieved_ids', 'model_id',
               'input_tokens', 'cached_input_tokens', 'output_tokens', 'elapsed_s', 'starter_latency_s',
               'provider_calls', 'error', 'attempt_id')  # docs/MEASUREMENT.md, in that order
# Declared from provider.py's constants. The report cannot verify what was sent; the offline tests check the fake SDK.
SETTINGS = dict(store=False, reasoning={'effort': 'none'}, max_output_tokens=provider.MAX_OUTPUT_TOKENS,
                timeout_s=provider.TIMEOUT_S, retries=0, warm_up=True, serial=True,
                arm_order='odd question IDs baseline first, even IDs optimized first',
                timing='time.perf_counter around each whole arm call; baseline latency_s kept as starter_latency_s')
# PROVIDER=gemini (ADR-053): what provider.complete_gemini sends, plus what it deliberately does not send.
GEMINI_SETTINGS = dict(provider='gemini', api='generateContent v1beta', max_output_tokens=provider.MAX_OUTPUT_TOKENS,
                       thinking='model default, not sent', temperature='not sent', timeout_s=provider.TIMEOUT_S,
                       retries=0, redirects='refused', warm_up=True, serial=True, arm_order=SETTINGS['arm_order'],
                       timing=SETTINGS['timing'])


def provider_of(values):
    """The PROVIDER in force, or None when it names no known provider (reported as a problem)."""
    try:
        return provider.provider_name(values)
    except provider.MissingCredentials:
        return None


def run_settings(values):
    """The settings both arms share for the chosen provider."""
    return GEMINI_SETTINGS if provider_of(values) == 'gemini' else SETTINGS


def model_key(values):
    return provider.PROVIDERS[provider_of(values) or 'openai'][1]


def needed(values):
    """Every setting a live run needs: the chosen provider's key and model, the rates and their sources."""
    return provider.PROVIDERS[provider_of(values) or 'openai'] + NEEDED[2:]


free_tier = smoke.free_tier  # Gemini plus the owner's no-billing statement (ADR-054)


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def read_jsonl(path):
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def append_jsonl(path, item):
    """Append one line and close the file at once, so a crash keeps every earlier line."""
    with path.open('a', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(item, ensure_ascii=False) + '\n')


def write_json(path, data):
    """Replace path in one step, so an interrupted write never leaves half a manifest."""
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    os.replace(tmp, path)


def questions_of(root):
    """The frozen questions, read exactly as tools/report.py reads them."""
    return (root / 'eval' / 'questions.txt').read_text(encoding='utf-8').splitlines()


def kb_ids(root):
    """Every KB entry ID, from the entries' own 'id' field: what the baseline sends on every call."""
    return [json.loads(p.read_text(encoding='utf-8'))['id'] for p in sorted((root / 'kb').glob('*.json'))]


def arm_order(question_id):
    """Odd IDs run the baseline first, even IDs the optimized arm first."""
    return ARMS if question_id % 2 else ARMS[::-1]


def accepted_pairs(rows):
    """Question IDs with an accepted row for both arms."""
    arms = {}
    for row in rows:
        arms.setdefault(row['question_id'], set()).add(row['arm'])
    return {q for q, seen in arms.items() if seen == set(ARMS)}


def prompt_bytes(root, questions):
    """Largest baseline prompt in UTF-8 bytes. The optimized prompt holds a subset of the same KB text."""
    with contextlib.chdir(root):  # baseline.load_kb reads the cwd-relative kb/ folder
        system = baseline.SYSTEM_PROMPT.format(kb=baseline.load_kb())
    return max(len((system + q).encode('utf-8')) for q in questions)


def code_digests(root):
    """SHA-256 of the code the arms run (None for a missing file), so a resume can refuse changed code."""
    return {name: hashlib.sha256((root / name).read_bytes()).hexdigest() if (root / name).is_file() else None
            for name in CODE_FILES}


def prompt_digest():
    """SHA-256 of the baseline prompt template, which both arms use."""
    return hashlib.sha256(baseline.SYSTEM_PROMPT.encode('utf-8')).hexdigest()


def env_values():
    """Settings with provider.settings()' precedence: the process environment wins over .env. Values stripped."""
    merged = provider.read_env_file(provider.ENV_PATH) | dict(os.environ)
    return {k: str(v).strip() for k, v in merged.items()}


def revision(root):
    """{'commit', 'dirty'} from read-only git commands, or None without git or a checkout."""
    try:
        head = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, capture_output=True, text=True, timeout=30)
        status = subprocess.run(['git', 'status', '--porcelain'], cwd=root, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if head.returncode or status.returncode:
        return None
    return dict(commit=head.stdout.strip(), dirty=bool(status.stdout.strip()))


def earlier_live_runs(results):
    """Names of run folders whose manifest says mode 'live'. An unreadable manifest counts, as it may have been paid."""
    names = []
    for path in sorted(results.glob('*/manifest.json')):
        try:
            live = json.loads(path.read_text(encoding='utf-8')).get('mode') == 'live'
        except (OSError, ValueError, AttributeError):
            live = True
        if live:
            names.append(path.parent.name)
    return names


def spend(values, size, calls):
    """Print the worst case for `calls` requests. Return (worst-case INR or None, problems)."""
    if any(not values.get(k) for k in RATES):
        print('worst case INR: unavailable until every rate and BUDGET_INR is set')
        return None, []  # the missing names are reported with the other settings
    invalid = smoke.invalid(values, RATES)
    if invalid:
        print('worst case INR: blocked; ' + ', '.join(invalid) + ' must each be a finite number above zero')
        return None, [', '.join(invalid) + ' must each be a finite number above zero']
    worst, budget = smoke.worst_case_inr(size, values, calls), Decimal(values['BUDGET_INR'])
    print(f'worst case INR: {worst:.2f} at published prices for {calls} planned calls ({smoke.input_bound(size)} '
          f'input tokens and {provider.MAX_OUTPUT_TOKENS} output tokens each, no cache discount); budget {budget}')
    print(f"prices {values.get('PRICE_DATE')} ({values.get('PRICE_SOURCE')}), "
          f"FX {values.get('FX_DATE')} ({values.get('FX_SOURCE')})")
    billable = Decimal(0) if free_tier(values) else worst
    if free_tier(values):
        print(f'billable worst case INR: 0 ({ATTESTATION}=yes: the owner states the Gemini project has no billing '
              'account, so the free tier refuses rather than bills). The published-price figure is theoretical.')
    elif values.get(ATTESTATION):
        print(f'{ATTESTATION} ignored: it applies only to PROVIDER=gemini')
    return worst, ([] if billable <= budget else [f'worst case INR {worst:.2f} exceeds BUDGET_INR {budget}'])


def check_resume(results, run_id, root, values):
    """Return (run_dir, manifest, question IDs to rerun, problems). Only an incomplete live run on unchanged inputs."""
    run_dir = results / run_id
    if Path(run_id).name != run_id or not (run_dir / 'manifest.json').is_file():
        raise SystemExit(f'Resume refused: no run {run_id} under {results}.')
    manifest = json.loads((run_dir / 'manifest.json').read_text(encoding='utf-8'))
    checks = [(manifest.get('mode') == 'live', 'it is not a live run'),
              (manifest.get('status') != 'complete', 'it is already complete'),
              (manifest.get('hashes_match_after') is not False, 'inputs changed during an earlier pass; use --new-run'),
              (manifest.get('hashes') == digests(root), 'eval/kb inputs differ from the run start'),
              (manifest.get('provider', 'openai') == provider_of(values), 'PROVIDER differs from the run'),
              (manifest.get('requested_model') == values.get(model_key(values)), f'{model_key(values)} differs from the run'),
              (manifest.get('settings') == run_settings(values), 'provider settings differ from the run'),
              (manifest.get('free_tier_no_billing', False) == free_tier(values), f'{ATTESTATION} differs from the run'),
              (manifest.get('prompt_sha256') == prompt_digest(), 'the prompt template differs from the run'),
              (manifest.get('code_hashes') == code_digests(root), 'code differs from the run start; use --new-run')]
    done = accepted_pairs(read_jsonl(run_dir / 'records.jsonl'))
    todo = [q for q in range(1, len(manifest['arm_order']) + 1) if q not in done]
    print(f'resume {run_id}: {len(done)} accepted pairs; both arms rerun for question IDs {todo}')
    return run_dir, manifest, todo, [f'cannot resume {run_id}: {why}' for ok, why in checks if not ok]


def preflight(root, results, args, values):
    """Print the plan. Return (problems, question IDs to run, worst-case INR, resumed run). Sends and writes nothing."""
    questions = questions_of(root)
    problems = [] if len(questions) == 15 else [f'eval/questions.txt has {len(questions)} lines, expected 15']
    print(f'questions: {len(questions)} (eval/questions.txt)')
    print('arm order: serial; odd question IDs baseline first, even IDs optimized first')
    name = provider_of(values)
    if name is None:
        print(f"PROVIDER={values.get('PROVIDER')!r} is not one of {', '.join(provider.PROVIDERS)}")
        problems.append('PROVIDER must be ' + ' or '.join(provider.PROVIDERS))
    print(f'provider: {name}')
    print('settings: ' + ', '.join(f'{k}={v}' for k, v in run_settings(values).items()))
    key_name, model_name = provider.PROVIDERS[name or 'openai']
    key = 'set' if values.get(key_name) else 'NOT SET'  # never the value
    print(f"model={values.get(model_name) or 'NOT SET'}; key={key}")
    overrides = [k for k in smoke.SDK_OVERRIDES if os.environ.get(k)] if name == 'openai' else []
    if overrides:
        print('WARNING: the SDK will also use ' + ', '.join(overrides) + ' from the environment.')
    try:
        audit(root)
        print(f'hashes OK: starter audit passed; {len(digests(root))} input digests (eval/questions.txt, '
              'eval/expected.md, kb/*.json)')
    except (ValueError, OSError, KeyError) as exc:
        print(f'hashes FAILED: {exc}')
        problems.append(f'starter audit failed: {exc}')
    try:
        catalog.sync(root)  # check only: product facts in kb-016/017 must match products/*.json
        print('KB OK: kb-016/017 match products/*.json')
    except (ValueError, OSError, KeyError) as exc:
        print(f'KB STALE: {exc}')
        problems.append(f'stale KB: {exc}')
    missing = [k for k in needed(values) if not values.get(k)]
    if missing:
        print('NOT SET: ' + ', '.join(missing))
        problems.append('not set: ' + ', '.join(missing))
    resumed, todo = None, list(range(1, len(questions) + 1))
    if args.resume:
        run_dir, manifest, todo, issues = check_resume(results, args.resume, root, values)
        resumed, problems = (run_dir, manifest), problems + issues
    else:
        earlier = earlier_live_runs(results)
        print('earlier live runs: ' + (', '.join(earlier) or 'none'))
        if earlier and not args.new_run:
            problems.append('an earlier live run exists (' + ', '.join(earlier) + '); add --new-run to start '
                            'another deliberately, or --resume RUN_ID to continue an incomplete one')
    worst, issues = spend(values, prompt_bytes(root, questions), 2 * len(todo))
    return problems + issues, todo, worst, resumed


def default_arms(root):
    """The real arms, both unchanged: baseline.answer and brew.answer."""
    try:
        import brew  # imported only for a live run, so the preflight works while brew.py is unfinished
    except Exception as exc:
        raise SystemExit(f'Live run refused: brew.py failed to import ({type(exc).__name__}: {exc}). '
                         'No request was sent.')
    return {'baseline': baseline.answer, 'optimized': lambda question: brew.answer(question, root=root)}


def create_run(root, results, values, worst, now=None):
    """Create results/<run_id>/ exclusively: manifest, empty ledgers and a blank copy of eval/grades.csv."""
    run_id = f"run-{(now or datetime.now(timezone.utc)):%Y%m%dT%H%M%SZ}"
    results.mkdir(parents=True, exist_ok=True)
    run_dir = results / run_id
    run_dir.mkdir()  # FileExistsError rather than overwrite an earlier run
    count = len(questions_of(root))
    manifest = dict(
        run_id=run_id, mode='live', status='incomplete', started_utc=utc_now(), finished_utc=None,
        provider=provider_of(values), requested_model=values[model_key(values)], model_id=None, input_rate=values['INPUT_USD_PER_MILLION'],
        cached_rate=values['CACHED_INPUT_USD_PER_MILLION'], output_rate=values['OUTPUT_USD_PER_MILLION'],
        inr_per_usd=values['USD_TO_INR'], price_source=values['PRICE_SOURCE'], price_date=values['PRICE_DATE'],
        fx_source=values['FX_SOURCE'], fx_date=values['FX_DATE'], budget_inr=values['BUDGET_INR'],
        worst_case_inr=f'{worst:.4f}', free_tier_no_billing=free_tier(values), settings=run_settings(values),
        hashes=digests(root), hashes_match_after=None,
        runtime=dict(python=platform.python_version(), openai=sdk_version()), code_revision=revision(root),
        code_hashes=code_digests(root), prompt_sha256=prompt_digest(),
        arm_order={str(q): list(arm_order(q)) for q in range(1, count + 1)},
        records_file='records.jsonl', attempts_file='attempts.jsonl', pairs_file='pairs.jsonl', grades_file='grades.csv',
        passes=[])
    write_json(run_dir / 'manifest.json', manifest)
    for name in ('records.jsonl', 'attempts.jsonl', 'pairs.jsonl'):
        (run_dir / name).touch(exist_ok=False)
    shutil.copyfile(root / 'eval' / 'grades.csv', run_dir / 'grades.csv')
    return run_dir, manifest


def review(arm, result, calls, ids):
    """Return (measured fields, None) for an acceptable arm result, else (None, reason name)."""
    if not isinstance(result, dict) or not isinstance(result.get('answer'), str) or not result['answer'].strip():
        return None, 'EmptyAnswer'
    if arm == 'baseline':
        route, retrieved, starter = 'baseline', ids, result.get('latency_s')
    else:
        route, retrieved, starter = result.get('route'), result.get('retrieved_ids'), None
    if not (isinstance(route, str) and route.strip() and isinstance(retrieved, list)):
        return None, 'InvalidRoute'
    failed = [c['error'] for c in calls if c.get('error')]
    if failed:  # e.g. a timeout the arm swallowed still never becomes a row
        return None, failed[0]
    if len(calls) > 1 or (arm == 'baseline' and not calls) or result.get('provider_calls', len(calls)) != len(calls):
        return None, 'CallCountMismatch'
    if calls and route in LOCAL_ROUTES:  # a model answer must never be counted as a free local one
        return None, 'InvalidLocalRow'
    if not calls:
        if route not in LOCAL_ROUTES or result.get('input_tokens') or result.get('output_tokens'):
            return None, 'InvalidLocalRow'
        usage = dict(model_id=None, input_tokens=0, cached_input_tokens=0, output_tokens=0)
    else:
        usage = {k: calls[0].get(k) for k in ('model_id',) + TOKENS}
        if not all(type(usage[k]) is int for k in TOKENS):
            return None, 'MissingUsage'  # an unknown count is reconciled, never guessed
        if min(usage[k] for k in TOKENS) < 0 or usage['cached_input_tokens'] > usage['input_tokens']:
            return None, 'InvalidUsage'
        if (result.get('input_tokens'), result.get('output_tokens')) != (usage['input_tokens'], usage['output_tokens']):
            return None, 'UsageMismatch'
        if not (isinstance(usage['model_id'], str) and usage['model_id'].strip()):
            return None, 'MissingModelId'
    return dict(usage, route=route, retrieved_ids=retrieved, starter_latency_s=starter, provider_calls=len(calls)), None


def attempt(manifest, answer, arm, question_id, question, attempt_id, ids, pair_id=None):
    """Time one arm call with a cleared recorder. Return (record or None, attempts-ledger line).

    'succeeded' in the line means this one arm request gave a usable, metered answer. It does not mean the
    answer is scored: only a pair whose two arms both succeed is accepted (pairs.jsonl, records.jsonl).
    """
    provider.CALLS.clear()  # a local answer must never inherit the previous call's usage
    start = time.perf_counter()
    try:
        result, error = answer(question), None
    except (Exception, KeyboardInterrupt) as exc:  # the type name only: a message can echo a masked key
        result, error = None, type(exc).__name__
    elapsed = time.perf_counter() - start
    calls = [dict(c) for c in provider.CALLS]  # kept even for failures: they hold billed usage
    fields = None
    if error is None:
        fields, error = review(arm, result, calls, ids)
    if fields and fields['model_id'] and manifest['model_id'] not in (None, fields['model_id']):
        fields, error = None, 'ModelIdMismatch'
    got = result if isinstance(result, dict) else {}
    line = dict(run_id=manifest['run_id'], attempt_id=attempt_id, pair_id=pair_id, question_id=question_id, arm=arm,
                succeeded=fields is not None, error=error, elapsed_s=elapsed,
                incomplete=any(c.get('status') == 'incomplete' for c in calls),
                route='baseline' if arm == 'baseline' else got.get('route'), answer=got.get('answer'), calls=calls)
    if fields is None:
        return None, line
    manifest['model_id'] = fields['model_id'] or manifest['model_id']
    row = dict(fields, run_id=manifest['run_id'], question_id=question_id, arm=arm, question=question,
               answer=result['answer'], elapsed_s=elapsed, error=None, attempt_id=attempt_id)
    return {k: row[k] for k in RECORD_KEYS}, line


def run_questions(run_dir, manifest, arms, questions, todo, ids):
    """Both arms per question, serially. Return None, or the first failed attempt as {question_id, arm, error}.

    Three ledgers: attempts.jsonl has every arm request ('succeeded' or not), pairs.jsonl has every pair
    started with whether it was accepted, and records.jsonl has only the rows of accepted pairs.
    """
    sequence = len(read_jsonl(run_dir / 'attempts.jsonl'))
    pass_number = len(manifest['passes'])
    for qid in todo:
        pair, lines, failed = [], [], None
        pair_id = f'q{qid:02d}-pass{pass_number}'
        for arm in arm_order(qid):
            sequence += 1
            row, line = attempt(manifest, arms[arm], arm, qid, questions[qid - 1], f'q{qid:02d}-{arm}-{sequence}', ids,
                                pair_id)
            append_jsonl(run_dir / 'attempts.jsonl', line)  # written at once, succeeded or not
            lines.append(line)
            if row is None:
                failed = dict(question_id=qid, arm=arm, error=line['error'])
                break
            pair.append(row)
        append_jsonl(run_dir / 'pairs.jsonl', dict(
            run_id=manifest['run_id'], pair_id=pair_id, question_id=qid, attempt_ids=[x['attempt_id'] for x in lines],
            accepted=failed is None, error=None if failed is None else f"{failed['arm']}: {failed['error']}"))
        if failed:
            return failed
        for row in pair:  # records.jsonl only ever holds whole accepted pairs
            append_jsonl(run_dir / 'records.jsonl', row)
    return None


def summary(manifest, rows, attempts, pair_lines=()):
    """Descriptive summary.md: status, failures, routes, calls and the token split. No averages, no quality claim."""
    by = {(r['arm'], r['question_id']): r for r in rows}
    pairs = sorted(accepted_pairs(rows))
    local = [q for q in pairs if by['optimized', q]['provider_calls'] == 0]
    model = [q for q in pairs if by['optimized', q]['provider_calls'] == 1]
    failed = [f"{a['attempt_id']} {a['error']}" for a in attempts if not a['succeeded']]
    scored = {r['attempt_id'] for r in rows}
    # A request can succeed inside a pair that was not accepted: billed, kept, never scored.
    unscored = [a['attempt_id'] for a in attempts if a['succeeded'] and a['attempt_id'] not in scored]
    rejected = [f"{p['pair_id']} ({p['error']})" for p in pair_lines if not p['accepted']]
    # A pair with requests but no pairs.jsonl line was interrupted (a crash or stop) before it was closed.
    closed = {p['pair_id'] for p in pair_lines}
    interrupted = sorted({a['pair_id'] for a in attempts if a.get('pair_id') and a['pair_id'] not in closed})
    truncated = [f"{a['attempt_id']} ({'in an accepted pair' if a['attempt_id'] in scored else 'not scored'})"
                 for a in attempts if a['incomplete']]
    routes = Counter(by['optimized', q]['route'] for q in pairs)
    calls = {arm: sum(by[arm, q]['provider_calls'] for q in pairs) for arm in ARMS}
    requests = sum(len(a['calls']) for a in attempts)
    fx, m = Decimal(str(manifest['inr_per_usd'])), manifest

    def group(name, ids, arm):
        chosen = [by[arm, q] for q in ids]
        inr = sum((usd(r, m) for r in chosen), Decimal(0)) * fx
        tokens = ' | '.join(str(sum(r[k] for r in chosen)) for k in TOKENS)
        return f'| {name} | {ids} | {arm} | {tokens} | {inr:.6f} |'

    return '\n'.join([
        f"# Paired run {m['run_id']}", '',
        f"Status: **{m['status']}** ({m['mode']}). Returned model {m['model_id']}, requested {m['requested_model']}.",
        f"Started {m['started_utc']}, finished {m['finished_utc']} (UTC). Inputs unchanged after every pass: "
        f"{'yes' if m['hashes_match_after'] else 'NO'}.",
        f"Prices per million tokens (USD): input {m['input_rate']}, cached {m['cached_rate']}, "
        f"output {m['output_rate']} ({m['price_source']}, {m['price_date']}). "
        f"FX {m['inr_per_usd']} INR per USD ({m['fx_source']}, {m['fx_date']}).",
        'Actual expenditure: not measured here; ' + (
            f'expected INR 0 ({ATTESTATION}=yes). The owner confirms it on the AI Studio usage page and in Cloud '
            'Billing.' if m.get('free_tier_no_billing') else 'reconcile with the provider invoice.')
        + ' List-price INR below is theoretical and never added to it.',
        '', '## Attempts', '',
        f"- Accepted pairs (both arms succeeded; the only scored rows): {len(pairs)}/{len(m['arm_order'])}",
        f"- Pairs started but not accepted: {len(rejected)}" + (': ' + '; '.join(rejected) if rejected else ''),
        '- Pairs interrupted before being closed (no pairs.jsonl line): ' + ('; '.join(interrupted) or 'none'),
        f"- Arm requests: {len(attempts)}, succeeded {len(attempts) - len(failed)}, failed {len(failed)}"
        + (': ' + '; '.join(failed) if failed else ''),
        '- Succeeded but not scored, because the other arm failed or the pair was interrupted: ' + ('; '.join(unscored) or 'none'),
        '- Incomplete (truncated) model answers, kept as observations: ' + ('; '.join(truncated) or 'none'),
        f'- Provider requests attempted, failures included (reconcile with billing): {requests}',
        '', '## Routes and calls (accepted pairs)', '',
        '- Optimized routes: ' + (', '.join(f'{k} {v}' for k, v in sorted(routes.items())) or 'none'),
        f"- Provider calls: baseline {calls['baseline']}, optimized {calls['optimized']}. "
        f"Calls avoided by local routes: {len(local)}, question IDs {local}",
        '', '## Token split (descriptive, this sample only)', '',
        'List-price INR = tokens x the rates above x FX, computed with tools.report.usd. It is not an invoice. '
        'The split describes this sample and cannot establish the independent effect of each component.', '',
        '| Group | Question IDs | Arm | Input | Cached | Output | List-price INR |',
        '|---|---|---|---:|---:|---:|---:|',
        group('Skipped-call', local, 'baseline'), group('Skipped-call', local, 'optimized'),
        group('Retrieval', model, 'baseline'), group('Retrieval', model, 'optimized'),
        '', '## Grades', '',
        'Grades are blank: grades.csv is an unfilled copy of eval/grades.csv. The measured table comes only from '
        f"`python -X utf8 tools/report.py results/{m['run_id']}` after the owner grades all 30 answers.", ''])


def finish(run_dir, manifest, root, info):
    """Re-check the input hashes, set the status, then write the manifest and summary."""
    try:
        info['hashes_match_after'] = digests(root) == manifest['hashes']
    except OSError:
        info['hashes_match_after'] = False
    info['finished_utc'] = utc_now()
    rows = read_jsonl(run_dir / 'records.jsonl')
    matched = all(p['hashes_match_after'] is not False for p in manifest['passes'])
    count = len(manifest['arm_order'])
    complete = matched and info['aborted'] is None and len(rows) == 2 * count and len(accepted_pairs(rows)) == count
    manifest.update(status='complete' if complete else 'incomplete', finished_utc=info['finished_utc'],
                    hashes_match_after=matched)
    write_json(run_dir / 'manifest.json', manifest)
    text = summary(manifest, rows, read_jsonl(run_dir / 'attempts.jsonl'), read_jsonl(run_dir / 'pairs.jsonl'))
    (run_dir / 'summary.md').write_text(text, encoding='utf-8')


def live(root, results, arms, values, todo, worst, resumed, now=None):
    """Warm up, then run one pass. Stops at the first failed attempt; the manifest is finished either way."""
    arms = arms or default_arms(root)
    try:
        provider.warm_up()  # one-time SDK setup lands in no arm; sends nothing
    except Exception as exc:
        raise SystemExit(f'Live run refused: warm-up failed ({type(exc).__name__}: {exc}). No request was sent.')
    run_dir, manifest = resumed or create_run(root, results, values, worst, now)
    info = dict(started_utc=utc_now(), finished_utc=None, warm_up=True, questions=todo, planned_calls=2 * len(todo),
                worst_case_inr=f'{worst:.4f}', aborted=None, hashes_match_after=None)
    manifest['passes'].append(info)
    write_json(run_dir / 'manifest.json', manifest)
    try:
        with contextlib.chdir(root):  # baseline.load_kb reads the cwd-relative kb/ folder
            info['aborted'] = run_questions(run_dir, manifest, arms, questions_of(root), todo, kb_ids(root))
    finally:
        finish(run_dir, manifest, root, info)
    return run_dir


def main(argv=None, root=ROOT, results=None, arms=None, now=None):
    """CLI. Returns the run folder after --live, else None. root, results, arms and now are injectable for tests."""
    parser = argparse.ArgumentParser(description='Serial paired evaluator. Without --live it sends and writes nothing.')
    parser.add_argument('--live', action='store_true', help='run real, paid provider calls')
    parser.add_argument('--new-run', action='store_true', help='start another live run although one exists')
    parser.add_argument('--resume', metavar='RUN_ID', help='continue an incomplete live run')
    args = parser.parse_args(argv)
    if (args.new_run or args.resume) and not args.live:
        parser.error('--new-run and --resume need --live')
    if args.new_run and args.resume:
        parser.error('use --new-run or --resume, not both')
    results = RESULTS if results is None else results
    values = env_values()
    problems, todo, worst, resumed = preflight(root, results, args, values)
    if not args.live:
        print('No request sent and nothing written. Add --live for one paid paired run.')
        return None
    if problems:
        raise SystemExit('Live run refused: ' + '; '.join(problems))
    run_dir = live(root, results, arms, values, todo, worst, resumed, now)
    manifest = json.loads((run_dir / 'manifest.json').read_text(encoding='utf-8'))
    pairs = len(accepted_pairs(read_jsonl(run_dir / 'records.jsonl')))
    print(f"{manifest['run_id']}: {manifest['status']}, {pairs}/{len(manifest['arm_order'])} accepted pairs. "
          f"See {run_dir / 'summary.md'}")
    if manifest['status'] != 'complete':
        print(f"Resume with: python -X utf8 evaluate.py --live --resume {manifest['run_id']}")
    return run_dir


if __name__ == '__main__':
    folder = main()
    if folder and json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))['status'] != 'complete':
        raise SystemExit(1)
