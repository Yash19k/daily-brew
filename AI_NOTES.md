# AI_NOTES.md | Daily Brew

## How I used AI

I used ChatGPT to review the assignment and plan the architecture, Claude Code to implement and test the project, and Codex to explore a separate 3D storefront prototype. I chose to integrate that prototype while keeping Flask and the product JSON files as the source of product information.

AI reviewers challenged the implementation, and their findings guided corrections. I graded all 30 answers in the final comparison myself. ChatGPT helped draft these notes from the project history and the recorded results.

## Three problems found during development

### 1. The right delivery policy won by accident

**What went wrong.** For the Hinglish delivery question (Q10), the AI-written search scored the delivery policy (`kb-004`) and the address-change instructions (`kb-013`) equally, at 8.09. The delivery policy came first only because its file ID was smaller.

**How it surfaced.** Claude Code traced the score of every candidate. That exposed the tie and raised a question: would the same answer win if the files were renumbered?

**What changed.** The ranker now gives extra weight to evidence that answers the kind of question asked. Here the customer wanted a duration, so the delivery policy scores 12.88 against 8.09. Regression tests renumber and shuffle the files to check that the winning content stays the same.

**Evidence.** [test_retrieval.py](tests/test_retrieval.py): `test_duration_signal_separates_timeline_from_address` and `test_same_winning_text_and_evidence_after_permutation_and_shuffle`. Before: [evidence/phase1-probe-before-phase2.txt](evidence/phase1-probe-before-phase2.txt). After: [evidence/phase2-closeout-trace.txt](evidence/phase2-closeout-trace.txt).

### 2. One successful request looked like a completed comparison

**What went wrong.** The evaluator marked a single request `accepted` as soon as it succeeded. If the baseline answered and the optimized version then timed out, the log could say "accepted" although there was no complete pair to grade.

**How it surfaced.** The Phase 2 checkpoint flagged the ambiguity, and I asked for a clear distinction between a successful request and an accepted pair. The scoring file already excluded incomplete pairs; the attempt log told a different story.

**What changed.** Each request is recorded at once in `attempts.jsonl`, each comparison's outcome in `pairs.jsonl`, and only complete, accepted pairs in `records.jsonl`. Usage from failed attempts is kept without being counted as a graded answer.

**Evidence.** [ADR-044](DECISIONS.md), commit `fe5ee87` and [test_evaluate.py](tests/test_evaluate.py). The [live run summary](evidence/runs/run-20261214T140240Z/summary.md) shows five pairs that were started but not accepted, alongside the 15 accepted pairs.

### 3. A football question matched coffee and order policies

**What went wrong.** The search found apparently relevant entries for "Which football team won the league last season?". "Team" matched "support team", and "last" was read as a question about how long a product lasts.

**How it surfaced.** Claude Code found it while testing off-topic development questions and checking which entries were selected. Each matching word made sense alone, but none gave the assistant evidence about football.

**What changed.** An entry now counts as evidence only if it matches the subject of the question; incidental words are not enough. The regression test covers this failure. Other off-topic questions can still slip through, and the stricter filter can miss unfamiliar ways of asking a valid question.

**Evidence.** Commit `80ec2f2` and the football case in [test_retrieval.py](tests/test_retrieval.py).

## One decision I made against an AI recommendation

The AI proposed keeping the address-change instructions (`kb-013`) beside the delivery timeline (`kb-004`) when customers ask how long delivery takes (ADR-036). I decided to leave out the address instructions unless the customer also asks about changing the destination (ADR-038).

My reasoning was simple. If someone asks "How many days will delivery take?", the delivery policy already answers it. Adding address-change instructions costs tokens and can distract the model from what the customer asked.

The tricky part was deciding when to keep them. "Can you deliver to my office instead?" asks about a change of address without using the word "address". An AI reviewer agent caught that the first version of the filter missed this case. We narrowed the rule to delivery-time questions and added regression tests for both situations.

**What I learned.** Two entries can share a topic but answer different questions. I now check what each entry adds before including it in the prompt.

**Evidence.** ADR-036 and ADR-038 in [DECISIONS.md](DECISIONS.md), commit `4b9712c`, and the delivery tests in [test_retrieval.py](tests/test_retrieval.py) and [test_regression.py](tests/test_regression.py).

## How I checked the final result

Both versions answered the same 15 questions with the same Gemini model and settings. I graded each answer against [the written criteria](eval/expected.md). The measured table is in the [README](README.md#results): the baseline got 15/15 good answers and the optimized version 14/15. Estimated list-price cost fell by about 70% (₹38.98 to ₹11.61 per 1,000 questions) and average latency by about 51% (2.83 s to 1.38 s). The cost figures are projections from measured tokens, not a bill.

**What I learned from Q8.** The optimized assistant apologized and told the customer to share their order number with support. The baseline asked for the order number itself and offered a handoff. I marked the optimized reply as a failure because it left the customer to take that next step. The routing test confirmed the message took the tracking route, but it could not tell whether the reply completed the handoff.

The optimized version lost one good answer, so I cannot claim quality stayed unchanged. Next, I would revise the tracking reply and test it on fresh examples, keeping the original results.

[Run summary](evidence/runs/run-20261214T140240Z/summary.md) · [Recorded answers](evidence/runs/run-20261214T140240Z/records.jsonl) · [Manual grades](evidence/runs/run-20261214T140240Z/grades.csv) · [AI logs](ai-logs/)
