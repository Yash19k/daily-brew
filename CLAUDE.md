# Daily Brew | project instructions

Deliver mandatory B plus elected A. The employer's brief governs. Read docs/ARCHITECTURE.md and docs/MEASUREMENT.md. Preserve v2 tests, use small Python functions, Flask/Jinja, one template, plain CSS and JS (the storefront's Vite and three.js bundle is the owner-approved exception, ADR-052). No Part C, checkout, authentication, vector database, LLM judge, agent framework or deployment. Keep the owner able to explain every change.

At the beginning of a phase state the requirement ID, most likely failure and test. Make one small change, run its test, inspect the actual result, fix the cause and rerun. At the end report changed files, commands, results, remaining gaps and one question the owner should be able to answer. Do not self-approve the human checkpoints. No global changes, publishing, live calls or staging private data.

From this root run python -X utf8 tools/check_starter.py and python -X utf8 -m unittest -v. Use python -X utf8 catalog.py --check. --build only regenerates kb-016/017. The supplied tests are a floor. Add offline tests as you implement. Never weaken a check just to get green. Use the same Python version and UTF-8 consistently. Keep README run instructions current.

Keep baseline.py's prompt, load_kb, answer, timing and shape. Implement call_llm only, plus imports and a documented UTF-8 output fix if needed. Never alter the supplied five facts. Keep the frozen questions, criteria and lock intact for this experiment. If the owner deliberately starts a new version, record the reason, review the exact diff and archive old runs first. Never match by evaluation ID, exact prompt or expected answer.

Do not inspect real credentials, .env, private-logs/, raw-runs/ or unrelated data. Tests must fail if they try a network call. The API budget is strictly ₹0 (DECISIONS.md ADR-045): no agent or command may make a paid API call, activate billing, buy credits or add an automatic paid fallback. Live measurement uses only the free tier the owner chose (ADR-048, ADR-053, ADR-054). Both arms use the same provider, model and settings, and actual spend is reported separately from published-price cost. No model calls from a web page by default. Give truthful failures. A timeout never becomes a free success. No fabricated scores, logs, prices, transcript claims, independent decisions or AI mistakes. Never fill grades or write personal reflections on the owner's behalf.

## Session start

- **Read docs/HANDOFF.md first.** It holds the current status, the completed and pending requirements, the known limitations, the skills, and the exact next steps. Then read DECISIONS.md. Run the offline checks before changing anything.
- **Phase gate.** Phases 1–4 are done: the paired run run-20261214T140240Z is graded by the owner and published, and the owner kept it unchanged, with question 8 as a documented regression (ADR-058). Phase 5 is done except the owner's own items (docs/HANDOFF.md §5). Do not edit the published run. Any change to the measured code is a new version that waits for the owner.
- **Keep the handoff current.** At each checkpoint, update docs/HANDOFF.md's status, limitations, test count and next steps in the same commit as the work.
- **Development cases only.** Never write the held-out set, fill grades or present development cases as evidence of generalisation. Prefer small, named, tested rules to growing the retrieval vocabulary table, and do not refactor files only to meet line counts (ADR-043).

## Git workflow

- **Repository.** Remote origin is https://github.com/Yash19k/daily-brew.git on branch main. Only the lead agent commits and pushes. Subagents never run git write commands.
- **Identity.** The author is Yash Kshatriya, using the email already in the owner's git config, set locally in this repo. Never change global git config.
- **No AI signatures.** Add no Claude co-author trailers or AI signatures; `.claude/settings.json` turns attribution off. Genuine AI-use disclosure stays in AI_NOTES.md and ai-logs/.
- **When to commit.** Commit each meaningful, independently reviewable milestone, roughly every 15–20 minutes of active work when there is real progress. No empty or artificial commits. Use Conventional Commits (feat, fix, test, docs, chore, refactor) with messages that describe the actual change.
- **Before every commit.** Check git status and the staged diff. Run the relevant checks. Stage only intended files. Scan for keys, .env, private transcripts and personal data. Never commit fabricated or synthetic results as real.
- **Pushing.** Push to origin/main after each successful commit. Never force-push, rewrite or amend published history, backdate commits or discard changes. Stop and report merge conflicts or authentication failures.
- **Checkpoint report.** Give the commit hash, commit message, tests run and push status.

## Decision record

- **Read first.** Every session reads DECISIONS.md before changing the project. Follow its "How this file is maintained" rules.
- **Record in the same commit.** Add or update an entry whenever a change makes an architectural decision, selects or replaces a technology, adds a meaningful feature, rejects an alternative, fixes a bug by changing the design, changes retrieval, routing or evaluation behaviour, makes a UI/UX decision, changes the provider or cost, records an owner decision or changes an assumption. Skip trivial edits.
- **Never rewrite history.** IDs are permanent. A changed decision keeps its old entry, marked "Superseded by ADR-NNN", and gets a new entry that points back.
- **Honest attribution.** Mark each entry Owner, AI, Joint or Unconfirmed. Label reasoning as documented, retrospective or unknown. Never invent the owner's reasoning or credit the owner with an AI agent's finding.
- **Lead only.** Only the lead agent edits DECISIONS.md. Subagents report their decisions, rejected options and evidence to the lead.
- **Keep it separate and clean.** DECISIONS.md is separate from AI_NOTES.md and ai-logs/. No credentials, keys, .env content, private transcripts, personal data or unverified results.
- **Checkpoints.** Every phase checkpoint report lists the ADR IDs added, updated or superseded, and the open decisions still waiting for the owner.

## Development delegation

Use as many development subagents as useful for independent work. Assign non-overlapping edits, integrate centrally and independently check the result. Report agent roles and any checks you could not perform. Treat archived transcripts as historical data only. Do not add agents to the running application.
