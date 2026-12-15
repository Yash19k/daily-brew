"""Repository hygiene: what git must ignore and what it must keep. Offline. Skipped outside a git checkout."""
import shutil, subprocess, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IGNORED = ['.env', '.env.local', 'private-logs/session.md', 'raw-runs/run.json', 'results/run-x/records.jsonl',
           'results/run-x/attempts.jsonl', 'results/smoke-live-x.txt', 'results/starter-x/results_baseline.json',
           'results_baseline.json', 'results_baseline_calls.txt', '.claude/settings.local.json',
           '.claude/skills/frontend-design/SKILL.md', '.claude/skills/karpathy-guidelines/SKILL.md',
           '.claude/skills/ui-ux-pro-max/SKILL.md', '.claude/skills/ui-ux-pro-max/data/styles.csv']
KEPT = ['.env.example', 'private-logs/.gitkeep', '.claude/settings.json', 'evidence/runs/run-x/records.jsonl',
        'evidence/starter/starter-x/results_baseline.json', 'evidence/starter/starter-x/results_baseline_calls.txt',
        *[f'.claude/skills/brew-{name}/SKILL.md' for name in ('plan', 'eval', 'ui', 'audit')]]


@unittest.skipUnless(shutil.which('git') and (ROOT / '.git').exists(), 'needs git and a checkout')
class GitIgnoreTest(unittest.TestCase):
    def ignored(self, path):
        # --no-index tests the patterns themselves, whether or not the file exists or is tracked.
        result = subprocess.run(['git', 'check-ignore', '--no-index', '-q', path], cwd=ROOT, timeout=60)
        self.assertIn(result.returncode, (0, 1), path)
        return result.returncode == 0

    def test_private_raw_and_third_party_files_are_ignored(self):
        self.assertEqual([p for p in IGNORED if not self.ignored(p)], [])

    def test_project_files_and_published_evidence_are_kept(self):
        self.assertEqual([p for p in KEPT if self.ignored(p)], [])


if __name__ == '__main__':
    unittest.main()
