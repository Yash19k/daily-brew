# Paired run run-20261214T140240Z

Status: **complete** (live). Returned model gemini-3.5-flash-lite, requested gemini-3.5-flash-lite.
Started 2026-12-14T14:02:40+00:00, finished 2026-12-14T14:25:54+00:00 (UTC). Inputs unchanged after every pass: yes.
Prices per million tokens (USD): input 0.30, cached 0.03, output 2.50 (https://aistudio.google.com/docs/pricing, 2026-12-14). FX 92.147989 INR per USD (https://www.x-rates.com/calculator/?from=USD&to=INR&amount=1, 2026-12-14T13:57Z).
Actual expenditure: not measured here; expected INR 0 (FREE_TIER_NO_BILLING=yes). The owner confirms it on the AI Studio usage page and in Cloud Billing. List-price INR below is theoretical and never added to it.

## Attempts

- Accepted pairs (both arms succeeded; the only scored rows): 15/15
- Pairs started but not accepted: 5: q02-pass1 (baseline: HTTPError); q02-pass2 (baseline: TimeoutError); q02-pass3 (baseline: TimeoutError); q02-pass4 (baseline: HTTPError); q12-pass5 (baseline: HTTPError)
- Pairs interrupted before being closed (no pairs.jsonl line): none
- Arm requests: 40, succeeded 35, failed 5: q02-baseline-4 HTTPError; q02-baseline-6 TimeoutError; q02-baseline-8 TimeoutError; q02-baseline-10 HTTPError; q12-baseline-32 HTTPError
- Succeeded but not scored, because the other arm failed or the pair was interrupted: q02-optimized-3; q02-optimized-5; q02-optimized-7; q02-optimized-9; q12-optimized-31
- Incomplete (truncated) model answers, kept as observations: none
- Provider requests attempted, failures included (reconcile with billing): 35

## Routes and calls (accepted pairs)

- Optimized routes: health 2, retrieval 10, tracking 1, unsupported 2
- Provider calls: baseline 15, optimized 10. Calls avoided by local routes: 5, question IDs [5, 6, 7, 8, 11]

## Token split (descriptive, this sample only)

List-price INR = tokens x the rates above x FX, computed with tools.report.usd. It is not an invoice. The split describes this sample and cannot establish the independent effect of each component.

| Group | Question IDs | Arm | Input | Cached | Output | List-price INR |
|---|---|---|---:|---:|---:|---:|
| Skipped-call | [5, 6, 7, 8, 11] | baseline | 5463 | 0 | 172 | 0.190645 |
| Skipped-call | [5, 6, 7, 8, 11] | optimized | 0 | 0 | 0 | 0.000000 |
| Retrieval | [1, 2, 3, 4, 9, 10, 12, 13, 14, 15] | baseline | 10989 | 0 | 392 | 0.394089 |
| Retrieval | [1, 2, 3, 4, 9, 10, 12, 13, 14, 15] | optimized | 1685 | 0 | 554 | 0.174206 |

## Grades

Grades are blank: grades.csv is an unfilled copy of eval/grades.csv. The measured table comes only from `python -X utf8 tools/report.py results/run-20261214T140240Z` after the owner grades all 30 answers.
