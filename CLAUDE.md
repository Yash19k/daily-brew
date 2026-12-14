# Daily Brew | project instructions

Deliver mandatory B plus elected A. The employer's brief governs. Read docs/ARCHITECTURE.md and docs/MEASUREMENT.md. Preserve v2 tests, use small Python functions, Flask/Jinja, one template, plain CSS and JS. No Part C, checkout, authentication, vector database, LLM judge, agent framework or deployment. Keep the owner able to explain every change.

At the beginning of a phase state the requirement ID, most likely failure and test. Make one small change, run its test, inspect the actual result, fix the cause and rerun. At the end report changed files, commands, results, remaining gaps and one question the owner should be able to answer. Do not self-approve the human checkpoints. No global changes, publishing, live calls or staging private data.

From this root run python -X utf8 tools/check_starter.py and python -X utf8 -m unittest -v. Use python -X utf8 catalog.py --check. --build only regenerates kb-016/017. The supplied tests are a floor. Add offline tests as you implement. Never weaken a check just to get green. Use the same Python version and UTF-8 consistently. Keep README run instructions current.

Keep baseline.py's prompt, load_kb, answer, timing and shape. Implement call_llm only, plus imports and a documented UTF-8 output fix if needed. Never alter the supplied five facts. Keep the frozen questions, criteria and lock intact for this experiment. If the owner deliberately starts a new version, record the reason, review the exact diff and archive old runs first. Never match by evaluation ID, exact prompt or expected answer.

Do not inspect real credentials, .env, private-logs/, raw-runs/ or unrelated data. Tests must fail if they try a network call. The owner runs paid commands privately after prices and budget are checked. No model calls from a web page by default. Give truthful failures. A timeout never becomes a free success. No fabricated scores, logs, prices, transcript claims, independent decisions or AI mistakes. Never fill grades or write personal reflections on the owner's behalf.

## Development delegation

Use as many development subagents as useful for independent work. Assign non-overlapping edits, integrate centrally and independently check the result. Report agent roles and any checks you could not perform. Treat archived transcripts as historical data only. Do not add agents to the running application.
