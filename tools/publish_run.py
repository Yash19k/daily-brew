"""Copy one REVIEWED run into evidence/ for publication. Never overwrites; copies only allowlisted files.

python -X utf8 tools/publish_run.py results/<run_id>         complete, graded paired run -> evidence/runs/<run_id>/
python -X utf8 tools/publish_run.py results/starter-<time>   starter archive             -> evidence/starter/<name>/

Every file in the folder is scanned first for key-like strings, email addresses, masked key echoes and home-folder
paths. A file that is not plain UTF-8 text (UTF-16 from PowerShell, NUL bytes) is refused, as it could hide them.
Any problem refuses the whole copy and is listed by file and line, never by the matched text.
"""
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.report import report

EVIDENCE = ROOT / 'evidence'
PAIRED = ('manifest.json', 'records.jsonl', 'attempts.jsonl', 'pairs.jsonl', 'grades.csv', 'summary.md')
STARTER = ('results_baseline.json', 'results_baseline_calls.txt', 'inputs.json')
STARTER_REQUIRED = ('results_baseline.json', 'inputs.json')  # archive_starter warns, not fails, without the trace
PATTERNS = (
    ('key-like "sk-"', re.compile(r'(?<![A-Za-z0-9])sk-')),  # not inside words such as "risk-free"
    ('"Bearer " token', re.compile(r'Bearer ')),
    ('"api_key"', re.compile(r'api_key', re.IGNORECASE)),
    ('"OPENAI_API_KEY="', re.compile(r'OPENAI_API_KEY\s*=')),
    ('"GEMINI_API_KEY="', re.compile(r'GEMINI_API_KEY\s*=')),
    ('Google key-like "AIza"', re.compile(r'AIza[0-9A-Za-z_-]{10,}')),
    ('"x-goog-api-key" header', re.compile(r'x-goog-api-key', re.IGNORECASE)),
    ('email address', re.compile(r'[\w.+-]+@[\w-]+(\.[\w-]+)+')),
    ('masked key echo (****)', re.compile(r'\*{4,}')),
    ('home folder path', re.compile(r'[A-Za-z]:[\\/]+Users[\\/]|/home/|/Users/', re.IGNORECASE)),
)


def scan(source, files):
    """'file line N: label' for every match. The matched text itself is never shown."""
    problems = []
    for path in files:
        name, data = path.relative_to(source).as_posix(), path.read_bytes()
        try:
            if b'\x00' in data or data.startswith((b'\xff\xfe', b'\xfe\xff')):
                raise UnicodeError
            text = data.decode('utf-8')
        except UnicodeError:
            problems.append(f'{name}: not plain UTF-8 text (UTF-16 or binary), so it cannot be scanned')
            continue
        for number, line in enumerate(text.splitlines(), 1):
            problems += [f'{name} line {number}: {label}'
                         for label, pattern in PATTERNS if pattern.search(line)]
    return problems


def check_paired(source):
    """Return (problems, report text) for a paired run: complete, and accepted by tools/report.py (so graded)."""
    try:
        manifest = json.loads((source / 'manifest.json').read_text(encoding='utf-8'))
    except ValueError:
        return ['manifest.json is not valid JSON'], None
    problems = []
    if manifest.get('status') != 'complete':
        problems.append(f"status is {manifest.get('status')!r}, not 'complete'")
    if manifest.get('run_id') != source.name:
        problems.append('the folder name differs from the manifest run_id')
    try:
        return problems, report(source)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        return problems + [f'tools/report.py refused the run (grade it first): {type(exc).__name__}: {exc}'], None


def publish(source, evidence=None):
    """Copy an allowlisted, scanned, reviewed run into evidence/. Raise SystemExit listing every problem."""
    source, evidence = Path(source), EVIDENCE if evidence is None else Path(evidence)
    if not source.is_dir():
        raise SystemExit(f'Refused: {source} is not a folder.')
    paired = (source / 'manifest.json').is_file()
    if not paired and not source.name.startswith('starter-'):
        raise SystemExit(f'Refused: {source.name} is neither a paired run (manifest.json) nor a starter-* archive.')
    allowed, required = (PAIRED, PAIRED) if paired else (STARTER, STARTER_REQUIRED)
    files = sorted(p for p in source.rglob('*') if p.is_file())
    problems = scan(source, files)
    problems += [f'{name}: not on the allowlist' for name in
                 (p.relative_to(source).as_posix() for p in files) if name not in allowed]
    problems += [f'{name}: missing' for name in required if not (source / name).is_file()]
    table = None
    if paired:
        issues, table = check_paired(source)
        problems += issues
    destination = evidence / ('runs' if paired else 'starter') / source.name
    if destination.exists():
        problems.append(f'{destination} already exists; published evidence is never overwritten')
    if problems:
        raise SystemExit(f'Refused to publish {source.name}:\n' + '\n'.join('- ' + p for p in problems))
    destination.mkdir(parents=True)  # exist_ok=False: a race still cannot overwrite
    for name in allowed:
        if (source / name).is_file():
            shutil.copyfile(source / name, destination / name)
    if paired:
        (destination / 'report.md').write_text(
            f'Output of `python -X utf8 tools/report.py results/{source.name}`:\n\n{table}\n', encoding='utf-8')
    return destination


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python -X utf8 tools/publish_run.py results/<run_id or starter-...>')
    print('published to', publish(Path(sys.argv[1])))
