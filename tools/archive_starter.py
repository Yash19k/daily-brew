"""Copy results_baseline.json into a new dated folder with input hashes. Never overwrites.

python -X utf8 tools/archive_starter.py   (run right after python -X utf8 baseline.py)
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


def sdk_version():
    try:
        return metadata.version('openai')
    except metadata.PackageNotFoundError:
        return None


def archive(root=ROOT, now=None):
    now = now or datetime.now(timezone.utc)
    source = root / 'results_baseline.json'
    if not source.is_file():
        raise SystemExit('results_baseline.json not found. Run python -X utf8 baseline.py first.')
    folder = root / 'results' / f'starter-{now:%Y%m%dT%H%M%SZ}'
    folder.mkdir(parents=True)  # FileExistsError rather than overwrite an earlier archive
    shutil.copy2(source, folder / source.name)
    code = {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in ('baseline.py', 'provider.py')}
    inputs = dict(archived_at_utc=now.isoformat(), python=platform.python_version(),
                  openai_sdk=sdk_version(), sha256=digests(root) | code)
    (folder / 'inputs.json').write_text(json.dumps(inputs, indent=2) + '\n', encoding='utf-8')
    return folder


if __name__ == '__main__':
    print('archived to', archive().relative_to(ROOT))
