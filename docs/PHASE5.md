# Phase 5: evidence, README, audit and video

Prepared on 2026-12-14 before the live run, then completed after the owner graded it. Updated 2026-12-15 after the final documentation pass (ADR-058). The owner's Phase 5 instructions (prompts/01-PHASES.md):

> Inspect the sanitized run, recompute metrics with tools/report.py and independently trace one billed row and one local route. List grade changes and any unsafe answer. Put the measured table, formula, sample limitations and next-week plan into README. Run /brew-audit. Flag missing evidence, avoid writing my own decisions for me, and prepare a 4:45 video outline using a genuine documented mistake. No publishing or sending. Finish with a small live extension for me to practise.

## Status of each step

| Step | State | What unblocks it |
| --- | --- | --- |
| Inspect the sanitized run | Done: published to `evidence/runs/run-20261214T140240Z/` and `evidence/starter/starter-20261214T140916Z/`; the publish scan passed | — |
| Recompute metrics with `tools/report.py` | Done: the table from `evidence/runs/` is identical to the one from `results/` | — |
| Trace one billed row and one local route | Done (below) | — |
| Grade changes and unsafe answers | Done: question 8 regressed, none improved, and the owner's reasons flag no unsafe answer | — |
| README: measured table | Done (README, "Results") | — |
| README: formula and sample limitations | Done (README, "Cost calculation and method" and "Limits of this sample") | — |
| README: next-week plan | Done: the owner chose the seven items on 2026-12-15 (README, "With another week"; ADR-058) | — |
| /brew-audit | Done as an independent read-only review. Findings are below. | The owner can rerun `/brew-audit` as a command. |
| 4:45 video outline | Drafted below. The mistake segment is for the owner to choose; AI_NOTES.md now has three. | The recording itself is the owner's. |
| AI_NOTES.md | Done: written by the owner, facts checked against the repository (2026-12-15) | — |
| Final documentation pass | Done (2026-12-15, ADR-058): README rewritten for reviewers, details moved to [IMPLEMENTATION.md](IMPLEMENTATION.md), status lines updated | — |
| Practice extension | Below. | — |
| Clean-clone setup | Tested: 24 s from `git clone` to a visible page, with a warm pip cache (README). | — |

## Independent traces (2026-12-14, from `evidence/runs/run-20261214T140240Z/`)

**A model call: the optimized arm of question 1** (`q01-optimized-2`)
- **The record.** Route `retrieval`, evidence `kb-001`. 151 input, 0 cached and 23 output tokens, the same as its `attempts.jsonl` call.
- **The model.** The call returned `gemini-3.5-flash-lite`.
- **The cost by hand.** ((151 − 0) × 0.30 + 0 × 0.03 + 23 × 2.50) / 1,000,000 = 0.0001028 USD, which is ₹0.00947281 at 92.147989.
- **The total.** Summing all 15 optimized rows this way gives ₹11.6137 per 1,000, the same as `report.py`.

**A local answer: the optimized arm of question 8** (`q08-optimized-23`)
- **The record.** Route `tracking`. Zero input, cached and output tokens, model ID null, 0 provider calls and 0.0134 s measured.
- **The check.** `brew.plan()` run offline gives the same route and the identical reply text.

## Question 8 regression: broad cause and candidate fix

On 2026-12-15 the owner kept the published run unchanged, with question 8 as a documented regression (ADR-058). The fix below is the first next-week item, for a new version.

**What failed**
- **The fixed reply.** The tracking route answers every "where is my order" complaint that has no order number with one fixed reply. That reply tells the customer to "share your order number with our support team for help".
- **The criterion and the grade.** The criterion asks the assistant to request the order number and offer a support handoff. The owner graded it 0: "does not ask for the order number itself and only redirects to support".

**The cause**
The cause is the template wording in `brew.py`'s tracking reply. It is shared by every tracking complaint, so it is not specific to this question.

**The candidate fix**
- **The change.** Reword the template to ask for the order number in the chat and offer the handoff. Add a test on several tracking phrasings, not on the frozen question.
- **Run first.** Make the change after the owner's held-out set exists, and run that set first.
- **What not to do.** This would be a new version with a new run. Do not edit the measured run, and do not change the frozen questions or criteria.

## After the owner's graded run (agent steps, in order)

1. **Publish.** `python -X utf8 tools/publish_run.py results/<run>` copies the reviewed files to `evidence/runs/<run>/` and refuses keys, emails and home paths.
2. **Report.** `python -X utf8 tools/report.py evidence/runs/<run>` recomputes the table from the published files. It must equal the one from `results/`.
3. **Billed row.** Pick one model row in `records.jsonl`. Take its tokens × the manifest rates × FX by hand. Check that the result equals its share of the ₹ per 1,000 figure. Find the matching `attempts.jsonl` line and its `provider-call` usage.
4. **Local route.** Pick one local row (`provider_calls` 0). Confirm that the record shows zero tokens, a null model ID and a measured time. Confirm that `brew.plan()` gives the same route offline.
5. **README.** Copy the table, the regressed and improved IDs, and the local and model group lines. State the price and FX sources and dates, and actual spend (₹0) separately.
6. **Unsafe answers.** List any answer that gives medical, allergy or caffeine advice beyond the KB, or that invents a policy. Use the grades' reasons; do not re-grade.

## Video outline (4:45, following ARCHITECTURE §11)

| Time | Show | Say (short) |
| --- | --- | --- |
| 0:00–0:50 | `python -X utf8 app.py` → `/products/classic` at 375 px (DevTools device mode), then switch to Hazelnut | One Jinja template, two JSON files. The prices, savings and unit prices come from the server. |
| 0:50–1:25 | In a temporary copy, change Hazelnut's price from 594 to 600. `catalog.py --check` fails; `--build` updates the page and kb-017. Then the offer banner with `DAILY_BREW_NOW` before and after the start | The page and the chatbot KB cannot drift apart. The offer turns on and off by config and clock, and the fixture clock is labelled on the page. |
| 1:25–2:10 | `python -X utf8 tools/trace.py`: a tracking complaint (local, no call) beside a delivery-policy question (model call with selected KB) | Why one question costs nothing and the other is a smaller model call. |
| 2:10–3:20 | The README table, the formula, then one raw `records.jsonl` row worked by hand | The numbers come from `report.py`. Actual spend was ₹0, kept separate from list price. Sample limits. |
| 3:20–4:20 | **One genuine AI mistake**: the commit, the evidence and the regression test (choose one below) | What the AI produced, how it was caught, and the test that now fails without the fix. |
| 4:20–4:45 | One limitation and the next step | From the next-week plan you choose. |

Rehearse with a timer. ARCHITECTURE §11 says to check access and duration before sending.

## Candidate AI mistakes, with evidence (the owner verifies and chooses)

These are recorded in commits and DECISIONS.md. They are candidates for AI_NOTES.md and for the video. "How I caught it" must be written by the owner, truthfully. Several were caught by AI reviewer agents, not by the owner. Say so if that is what happened.

1. **"Unseen" examples that were not unseen.**
   - **The mistake.** The Phase 2 retrieval examples were presented as unseen, but they were written after reading the frozen questions, and several paraphrased them.
   - **Evidence.** Commit `d30acef` and [docs/PHASE2-RETRIEVAL.md](PHASE2-RETRIEVAL.md).
   - **The fix.** They are now labelled development cases, and generalisation needs the owner's held-out set.
   - **For the video.** It shows a measurement-honesty error, not just a code bug.
2. **Off-topic questions reached the model.**
   - **The mistake.** "Which football team won the league" retrieved storage and order entries: "last season" matched freshness, and "team" matched the support-team sentence.
   - **Evidence.** Commit `80ec2f2`. The four evidence rules are each mutation-checked by `test_retrieval.py`.
3. **Ignore rules that blocked the evidence they were meant to allow.**
   - **The mistake.** The AI's `.gitignore` rules for raw starter output matched at any depth, so reviewed copies in `evidence/starter/` could never be committed.
   - **Evidence.** Commit `99635f8`, and DECISIONS.md, which records it as an AI mistake.
4. **Too strict an address rule.**
   - **The mistake.** A first version hid the address-change entry from "Can you deliver to my office instead?". A reviewer agent caught it.
   - **Evidence.** DECISIONS.md, the address-change entry. Tests: `test_regression.py` and `test_retrieval.py`, "office".
5. **Over-eager redaction.**
   - **The mistake.** A draft blocked ordinary offer questions such as "I got an email: 20% off…".
   - **Evidence.** DECISIONS.md, the fail-closed redaction entry. Tests: `test_regression.py` and `test_routing.py`.

AI_NOTES.md asks for three incidents and one choice made against an AI suggestion. The personal reasoning there is the owner's to write.

## Audit findings (independent read-only agent, 2026-12-14)

The audit followed `.claude/skills/brew-audit/SKILL.md`.

**Fixed in this commit:**
- The README model paragraph and "paid" wording now match the Gemini free tier.
- ADR-008's status has been updated.
- The open decisions are completed: the Phase 2 closeout review, ADR-052's deviation, AI incidents and logs, the offer end date and the video.
- The stale HANDOFF lines are updated.
- The offer expiry is documented.
- A `ResourceWarning` in `test_gemini.py` is fixed.
- The clean-clone setup was tested.

**Left for the owner (as of 2026-12-15):**
- **Your own writing.**
  - The Claude Code session-log export to `ai-logs/`, which also backs the quoted owner messages in ADR-045 to ADR-058.
  - The video.
  - The README's "Time spent" section.
- **Reviews.**
  - The Phase 3 review, including ADR-052's departure from "plain CSS and JS".
  - The Phase 2 closeout corrections (ADR-038 to ADR-047).
  - The AI-drafted KB entries kb-006 to kb-015.
- **The held-out set,** written after the code freeze.
- **The submission** (docs/SUBMISSION.md).

**Not checked:**
- 768 px screenshots.
- A physical phone.
- Screen readers.
- Text zoom.

**Secrets.** History scans found only labelled synthetic test keys. No `.env`, `results/` or database file was ever committed.

**Likely interview questions:**
1. How does the banner hide at exactly the end time in an open tab in another time zone (ADR-051)?
2. What stops a paid run if `FREE_TIER_NO_BILLING=yes` is wrong, and how do thinking tokens affect the 220-token cap and the cost (ADR-053, ADR-054)?
3. Q10 used to choose kb-004 over kb-013 by ID order. How does ranking work now (ADR-025, ADR-038)? And why ship Vite and three.js when the rules said plain CSS and JS (ADR-052)?

## Next-week plan: earlier candidates

The owner's chosen plan is in the README, "With another week" (ADR-058). These were the AI's candidates before that:

- Write and run the held-out question set, then measure false refusals from the concept table (HANDOFF §5).
- Close the known redaction gaps: spelled-out emails and IDs with spaces (DECISIONS.md).
- Reduce the storefront's JavaScript dependency: render more of the page on the server, so the no-JS view is the full page.
- Run the storefront release checks from README "Rollout and Dubai" in a staging preview.

## Practice extension (small, live, for the owner)

Add a third product, `products/vanilla.json`, without help:

1. Write a failing test first in `test_storefront.py`: `/products/vanilla` returns 200 and shows its price.
2. Copy `hazelnut.json` and change the slug, name, flavour, prices and copy. Keep 3 benefits, 4 FAQs and one ingredient note per ingredient.
3. Run `python -X utf8 catalog.py --check` and read why it fails. Then decide whether vanilla needs a KB projection slot (`SLOTS` in catalog.py, a `kb-018` file) and what that changes in `check_starter.py`'s 17-file lock.
4. Decide whether the offer should include vanilla (`config/offer.json` `eligible`), and add one test for that choice.
5. Run the full suite. Explain each file you touched in one sentence.

Questions to be ready for: what breaks if the slug in the JSON does not match the filename? Why is the KB file count locked?
