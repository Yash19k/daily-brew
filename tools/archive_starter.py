"""Move the starter output into a new dated folder with input hashes. Never overwrites.

python -X utf8 tools/archive_starter.py   (run right after the baseline step in README)

The files are moved, not copied, so a stale results_baseline.json left by a failed rerun can
never be archived a second time as if it were new.
"""
import hashlib
import json
import platform
import shutil
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.report import digests

OUTPUT = 'results_baseline.json'
TRACE = 'results_baseline_calls.txt'  # baseline.py stderr: one provider-call line per request


def sdk_version():
    try:
        return metadata.version('openai')
    except metadata.PackageNotFoundError:
        return None


def archive(root=ROOT, now=None):
    now = now or datetime.now(timezone.utc)
    if not (root / OUTPUT).is_file():
        raise SystemExit(f'{OUTPUT} not found. Run the baseline step first. Archived output is moved, not copied.')
    folder = root / 'results' / f'starter-{now:%Y%m%dT%H%M%SZ}'
    folder.mkdir(parents=True)  # FileExistsError rather than overwrite an earlier archive; nothing is moved yet
    code = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in ('baseline.py', 'provider.py')}
    inputs = dict(archived_at_utc=now.isoformat(), python=platform.python_version(),
                  openai_sdk=sdk_version(), sha256=digests(root) | code)
    (folder / 'inputs.json').write_text(json.dumps(inputs, indent=2) + '\n', encoding='utf-8')
    for name in (OUTPUT, TRACE):
        if (root / name).is_file():
            shutil.move(root / name, folder / name)
    if not (folder / TRACE).is_file():
        print(f'warning: {TRACE} not found, so returned model IDs and statuses were not preserved.', file=sys.stderr)
    return folder


if __name__ == '__main__':
    print('archived to', archive().relative_to(ROOT))
