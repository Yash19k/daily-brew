# Measurement protocol

## Provider and setup

Use the OpenAI Python SDK with Responses API as a default. Check access and pricing first. The model reference for gpt-5.4-nano lists USD 0.20 input, 0.02 cached input and 1.25 output per million standard text tokens. These are planning references only. Verify the actual account tier, model and rates on the run date. Do not assume access. If unavailable, select one accessible low-cost model, use it in both arms, record why and use its metering rules. See SOURCES.md.

- Use instructions=system, input=user, store=False, reasoning={"effort": "none"} for this model and max_output_tokens=220. Do not add tools or hidden context. Check incomplete output. Use a finite timeout, no automatic retries and no user history. Preserve returned model ID.
- Return response.output_text and usage.input_tokens, usage.output_tokens. Record usage.input_tokens_details.cached_tokens where available. Distinguish a verified zero from an absent field. Preserve the starter’s three-value interface by recording extra usage in a per-call recorder consumed by the serial evaluator. Clear it before each call to avoid reusing the last result for a local answer.
- Use one KB snapshot for both arms. The original baseline timer excludes file loading. Time both answer calls externally with time.perf_counter. Report this elapsed value in the table, keep the starter timer separately. Control the output limit, model, question order and settings.
- Preflight a conservative upper bound with enough allowance for full prompts, maximum output, all planned runs, demo and failed calls. Log usage and reconcile the provider billing page. Keep well under ₹200. The voluntary ₹100 limit is for the entire project. **Superseded on 2026-12-14: the owner's budget is strictly ₹0, and no paid call may be made (DECISIONS.md ADR-045). `BUDGET_INR=0` makes the tools refuse every live run; Phase 4 uses a genuinely free tier, with actual spend and published-price cost reported separately.** Block paid activity if remaining funds, rates or account access are unknown.
- Use a current dated INR/USD conversion with source. List-price estimates and actual invoice costs can differ because of credits, taxes, currency conversion and caching. Label both.

## Run files to implement

Create results/<run-id>/manifest.json containing timestamp, git revision if available, model, pricing URL and date, rates, FX source/date, token limit, runtime/SDK versions, questions/expected/KB hashes, and settings. Use unique IDs and do not overwrite previous attempts.

Save records.jsonl, grades.csv and summary.md together. Required record keys:

```text
run_id, question_id, arm, question, answer, route, retrieved_ids, model_id,
input_tokens, cached_input_tokens, output_tokens, elapsed_s,
starter_latency_s, provider_calls, error, attempt_id
```

Each arm has exactly one accepted observation per prompt. Use both in the report even when the outcome disappoints. Record attempts and errors separately when incomplete. Publish the initial starter results_baseline.json separately from the final paired run and label which files underlie the score. Grade the final 30 answers using eval/expected.md and a copy of eval/grades.csv, setting good to 1 or 0 and adding reasons. Leave the blank template intact.

## Arithmetic to unit-test

For each row, cost in USD = ((input − cached) × input_rate + cached × cached_rate + output × output_rate) / 1,000,000. Use nonnegative counts and cached ≤ input. If a model has additional billed token classes, extend the formula. Sum row costs × dated exchange rate × 1,000 / 15. Divide total input, output and elapsed by 15 for each arm. Count the good rows. Include real no-call routes with zero tokens, zero model cost and measured nonzero wall time.

Synthetic unit test only. With 100 total input, 20 cached, 10 output and artificial rates 2, 1, 4 USD per million, cost is (80×2 + 20×1 + 10×4) / 1,000,000 = 0.000220 USD. Never publish this as observed performance.

## Review before presenting

Report how many calls local routing avoided. Retrieval reduces prompt size on remaining calls. Compare those rows against the same question IDs in the control. Show the cost difference for each disjoint group, including output and cache effects. This decomposition is descriptive. It cannot establish the independent effect of every component. Show question IDs that changed from good to bad and vice versa. If quality regresses, explain the miss, retain the original run and fix the broad cause. No selecting the fastest trial or targeting a prompt by exact string. Separate optional extra probes from the 15 graded questions.

## Interface to tools/report.py

Use one accepted records.jsonl file with exactly 30 rows. Supply numeric IDs 1 through 15, arms baseline and optimized, question copied exactly, nonempty answer, route, retrieved_ids, returned model_id, integer token fields, positive unrounded elapsed_s, starter_latency_s (null for optimized), provider_calls (0 or 1), error (null), run_id and attempt_id. Keep attempts in a separate ledger. evaluate.py keeps three. attempts.jsonl has every arm request, with `succeeded` meaning only that this request gave a usable, metered answer. pairs.jsonl gets one line, with `accepted`, for every pair that finished or failed; a pair whose requests appear in attempts.jsonl without a pairs.jsonl line was interrupted, and the summary lists it. records.jsonl has only the rows of accepted pairs. A request can succeed inside a pair that was not accepted: it is billed but never scored (DECISIONS.md ADR-044). Store failures even if you later repeat both sides. If a required field is unknown, reconcile it before accepting. Keep graded bad answers.

Local replies require three zero token fields, model_id null, zero calls and a route named health, tracking, health_tracking, clarify or unsupported. A mixed response with a real call is a model row. Baseline always calls the provider. Save one run_id across the accepted records and manifest. Baseline and optimized must use the same returned model_id for model calls.

The manifest requires run_id, model_id, input_rate, cached_rate, output_rate (USD per million), inr_per_usd, price_source, price_date, fx_source, fx_date, nonempty settings and hashes from tools.report.digests() before the run. Also save prompt hash, start time, code revision, SDK, attempt history and arm order for manual inspection. evaluate.py also saves `code_hashes`, the SHA-256 of the code both arms run, and refuses `--resume` if the model, input hashes, settings, prompt hash or code hashes differ from the run start. Verify hashes after the run. The report CLI checks input digests against the current tree. To reproduce older results, check out the recorded files. It cannot verify invoices, settings actually sent or the truth of a grade. Reconcile those independently.

Copy eval/grades.csv into the run directory. The owner fills the blank cells, 1 or 0, and reasons for all failures. Run python -X utf8 tools/report.py results/RUN_ID from the root. Copy only verified results into the README. Distinguish savings per 1,000 from observed spend on this small sample. If already using a cached provider, optionally recompute a separate uncached estimate labelled as a scenario. Do not combine the estimates.
