# Daily Brew | reviewed starter v2

Extract the folder, open PowerShell in Daily-Brew next to CLAUDE.md and use Python 3.11+. Keep the original ZIP separately. This is a private working kit. It includes code and AI-authored draft facts. Review them, retain this review session in your AI history and describe your own contributions honestly. Do not submit the kit as completed work.

```powershell
python -X utf8 tools/check_starter.py
python -X utf8 -m unittest -v
python -X utf8 tools/probe.py
```

The first two should pass without dependencies. The last prints two candidate rankings for each prompt, including unsafe or unhelpful matches. Explain questions 5, 10 and 11 before coding. Check the content, budget and exact five-day deadline from the email. If you already collected outputs on v1, retain them separately. Use one unchanged question version for every pair. The v2 set was revised before any live run here.

If starting in an empty folder outside another repo, run git init. Inspect git status and the staged diff before committing this clean starter. Keep your Git history. Read docs/ARCHITECTURE.md. Start Claude Code in this directory and paste the contents of prompts/KICKOFF.txt. It directs Claude to implement prompts/00-START.md. Continue one section of prompts/01-PHASES.md at a time. The project commands /brew-plan, /brew-eval, /brew-ui and /brew-audit are optional reviews. If unavailable, give the corresponding .claude/skills/brew-*/SKILL.md to Claude as text. No plugin installation needed.

After each session export to a fresh file in private-logs/ or an outside private folder. Review locally for secrets and personal data. Put genuine redacted copies in ai-logs/ and mark redactions. Never use a summary as an implementation transcript. Save this planning and audit history too. Keep the employer's PDF private.

Before paid work, verify model access, dated prices, currency conversion and your remaining budget. The supplied .env.example is only a schema. Never paste a key in chat or a recording. Demo and evaluation are separate. No paid code is connected in this kit. See README for what remains.
