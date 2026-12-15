# Daily Brew | start here

This project began from the "reviewed starter v2" kit, which the owner prepared with AI help. The employer supplied the original baseline and the five seed knowledge entries (kb-001 to kb-005). The kit's original instructions are kept unchanged in commit `63164cd` (`git show 63164cd:START-HERE.md`). Since then, Parts B and A have been built, measured and documented.

**Reviewers.** Read the [README](../README.md): overview, screenshots, setup in under five minutes, results and limitations. The decision record is [DECISIONS.md](../DECISIONS.md), and AI use is in [AI_NOTES.md](../AI_NOTES.md).

**Quick check.** From the repository root, with Python 3.11+ and no dependencies:

```powershell
python -X utf8 tools/check_starter.py
python -X utf8 catalog.py --check
python -X utf8 -m unittest
```

The storefront and chat tests skip without Flask. To run the site, follow the README's setup.

**AI sessions continuing the work.** Read [CLAUDE.md](../CLAUDE.md) and then [HANDOFF.md](HANDOFF.md). The API budget is strictly ₹0, the frozen evaluation inputs must not change, and only the owner starts live model calls.

**Session logs.** Export each session to `private-logs/` or a private folder outside the repository. Review it locally for secrets and personal data, then put genuine redacted copies in `ai-logs/` and mark the redactions. Never use a summary as an implementation transcript.
