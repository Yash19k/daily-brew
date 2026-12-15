# Implementation notes

The detailed notes behind the [README](../README.md). They were moved here from the README on 2026-12-15, so the README can stay short. The design and its reasons are in [ARCHITECTURE.md](ARCHITECTURE.md) and [DECISIONS.md](../DECISIONS.md).

## Starter kit

The starter provided 17 KB entries, including two facts generated from the product JSON, plus content fixtures, offer logic, a retrieval diagnostic, starter integrity checks and paired arithmetic. The diagnostic (`tools/probe.py`) ranks candidate entries. It does not answer users.

## Provider (Phase 1)

`baseline.call_llm` delegates to [provider.py](../provider.py). With `PROVIDER=gemini` it calls Gemini `generateContent` through the standard library (ADR-053). With `PROVIDER=openai` it uses the original minimal OpenAI Responses API adapter.
- **Request.** One request per call, no retries. The 30 s timeout applies to each connect, read, write and pool wait, not to the whole call. Output is capped at 220 tokens. The OpenAI settings are `store=False` and `reasoning={"effort": "none"}`.
- **Usage.** The adapter records the returned model ID, status, and input, cached and output tokens in `provider.CALLS`. Missing usage is recorded as null, never 0. It also prints one `provider-call` JSON line per request to stderr, without the key.
- **Failures.** A failed, cancelled or unknown status, or empty text, raises `ProviderError` instead of becoming an empty answer. An incomplete answer is returned with a warning.

The employer's prompt, `load_kb`, `answer`, timer and return shape are unchanged. The only other baseline edit writes `results_baseline.json` as UTF-8, because without it Windows fails on ₹. Offline tests in [test_provider.py](../tests/test_provider.py) and [test_gemini.py](../tests/test_gemini.py) use fake transports and block the network.

The full-context control sends all 17 KB entries, but only kb-001 to kb-005 are the employer's original facts. The other 12 were drafted for this kit (ARCHITECTURE §12). Control token counts are therefore higher than the employer's five-fact starter would produce.

Each call builds a new client and HTTPS connection. The first call in a process also pays one-time setup, and the starter timer includes it in its first answer. The paired runner warms up first so that this cost does not land on one arm.

## Brew Buddy, the optimized assistant (Phase 2)

[brew.py](../brew.py): local rules first, then at most one model call with only the selected entries.
- **Routing** ([routing.py](../routing.py)). Health concerns win over everything: the reply refers to a doctor and gives no amounts or reassurance, even when a factual question is mixed in. A personal order-status request gets a support handoff; any factual part of the same question still goes to retrieval. Order numbers, ID-shaped codes, emails, phones, a self-stated name and a street address are redacted before any text can reach the model; a pin code or card ending is never echoed as an order number. Disguised emails ("name at gmail dot com", "at the rate"), identifiers typed with gaps, and a capitalised name in an introduction or sign-off are redacted too; dates, ranges and prices are kept. A last check keeps any text that still looks personal on this machine and asks the customer to rephrase (ADR-042). Local routes (`health`, `tracking`, `health_tracking`, `clarify`, `unsupported`) cost no tokens.
- **Retrieval** ([retrieval.py](../retrieval.py)). Lexical and explainable: an English and Hinglish concept table, light stemming, small typo fixes, IDF weights, answer-type signals (duration, temperature, amount, price), product and flavour scoping, and one entry reserved per clause of a multi-part question. Ranking is on content; the KB ID is only the final tie-break. A single incidental word or a bare unit word is not evidence. Closeout rules beside the concept table, which is not grown (ADR-043):
  - A delivery-time question gets the address-change entry only when it also asks about an address change (ADR-038).
  - Expiry words next to a coupon ask whether the offer is current (ADR-039).
  - An unclear "stronger than" comparison asks: caffeine or flavour? (ADR-040)
- **Trace.** `python -X utf8 tools/trace.py` shows the route, evidence, the top candidates and `sent=`, the exact redacted text a model route would send. It covers the frozen 15, or any question given as arguments, and never calls a model.
- **Owner decisions.** The owner approved the wider health rule (ADR-046): it covers more than the KB's three examples (for example diabetes, allergies, kidney or liver conditions, generic drug names such as warfarin, and "is N bottles a day safe") and prefers a doctor referral when unsure. The owner also approved referral-only replies to a health question with a factual part, accepting that the factual part goes unanswered (ADR-047).
- **Known limits.** The rules are lexical. The traces ([phase2-trace-after.txt](../evidence/phase2-trace-after.txt), [phase2-closeout-trace.txt](../evidence/phase2-closeout-trace.txt)) and [the as-built notes](PHASE2-RETRIEVAL.md#as-built-phase-2-offline) list the remaining misses. Every test case is a development case.

## Storefront (Phase 3)

Flask serves one Jinja template, [templates/product.html](../templates/product.html), at `/products/classic` and `/products/hazelnut`; `/` redirects to Classic and unknown slugs return 404. The design is the owner's 3D prototype (ADR-052), in [frontend/src/](../frontend/src/), built by Vite into `static/dist/`.
- **Data.** Every product fact comes from `products/*.json`, validated by `catalog.products()`. The prices, ingredients and four FAQs agree with kb-016/017, kb-001 and kb-005. Flask computes the unit price and saving and passes the data to the page as JSON. The page script HTML-escapes it before rendering.
- **Offer.** [config/offer.json](../config/offer.json) drives the banner. The server decides whether it is live (`enabled AND eligible AND start <= now < end`). The page then shows or hides it at the exact start and end, using the server's time and a clamped client timer (ADR-051). A missing or broken config hides the banner and keeps the products available.
- **Changing the frontend.** Run `npm ci` and then `npm run build` in `frontend/`, or `npm run watch` while editing, and commit the rebuilt `static/dist/`. The build writes a source fingerprint (`static/dist/build-stamp.json`), and a test fails if `static/dist/` is older than `frontend/`.
- **Without JavaScript.** The page shows a plain product summary with the same prices, ingredients, steps, FAQs and reviews.
- **Tests.** [test_storefront.py](../tests/test_storefront.py) covers the routes, prices, sections, escaping, the offer oracle, bad configs, KB consistency, the price-mutation check and bundle freshness. It skips when Flask is not installed.

## Evaluator

`evaluate.py` runs both arms serially and alternates which goes first. It warms up before the first timed call and times each whole arm call.
- **Ledgers (ADR-044).** Every attempt, failed ones included, goes to `attempts.jsonl` with its usage. `pairs.jsonl` closes each pair as accepted or not. `records.jsonl` holds only complete accepted pairs, which feed `tools/report.py`. A request can succeed inside a pair that is not accepted; the summary lists it as billed but unscored.
- **One system per run.** A second `--live` is refused unless you add `--new-run`. An incomplete run is continued with `--live --resume run-<UTC time>`, which reruns both arms only for questions without an accepted pair. A resume is refused if the model, settings, prompt, KB, questions or code changed since the run started.
- **Summary.** `summary.md` is written when the run finishes, before grading, so it says the grades are blank. The grades are in `grades.csv`, and `tools/report.py` reads both.
- **Budget.** `BUDGET_INR` is checked per run against the worst case. It is not cumulative.
- **Publishing.** `tools/publish_run.py` copies a reviewed, graded run into `evidence/` and refuses keys, emails and home paths.

## Live run commands

Only the owner runs live commands, following [PHASE4-RUN.md](PHASE4-RUN.md). The budget stays ₹0 (ADR-045). `BUDGET_INR=0` makes the tools refuse every call unless `PROVIDER=gemini` and the owner sets `FREE_TIER_NO_BILLING=yes` after confirming the Gemini project has no billing account (ADR-053, ADR-054).

```powershell
python -X utf8 tools/smoke.py                # offline: settings and worst-case INR, sends nothing
$stamp = Get-Date -Format yyyyMMddTHHmmss
cmd /c "python -X utf8 tools\smoke.py --live > results\smoke-live-$stamp.txt 2>&1"   # ONE request, saved as UTF-8
cmd /c "python -X utf8 baseline.py 2> results_baseline_calls.txt"   # employer starter: 15 requests
python -X utf8 tools/archive_starter.py      # move both files to results/starter-<UTC time>/ with input hashes
python -X utf8 evaluate.py                   # paired-run preflight: settings, hashes, worst-case INR; sends nothing
python -X utf8 evaluate.py --live            # ONE paired run: 15 questions x 2 arms -> results/run-<UTC time>/
# grade results/run-<UTC time>/grades.csv yourself: 1 or 0 per answer, and a reason for every 0
python -X utf8 tools/report.py results/run-<UTC time>
python -X utf8 tools/publish_run.py results/run-<UTC time>      # reviewed copy -> evidence/runs/
```

- **Model.** With `PROVIDER=gemini`, `GEMINI_MODEL` sets it: `gemini-3.5-flash-lite` (ADR-053). With `PROVIDER=openai`, the default `gpt-5.4-nano` was deprecated on 2026-10-01 and shuts down on 2027-04-01 ([sources](SOURCES.md)). Both arms must use the same model; a change is a new run version.
- **Before `--live`.** The first line of the offline smoke output says whether the model and key come from the environment or `.env`, since a key left in the environment wins. It also warns if SDK settings such as `OPENAI_BASE_URL` are set.
- **Files.** `cmd /c` is used because `>` in Windows PowerShell 5.1 writes UTF-16. Git ignores `results/` and the two root starter files, so raw or incomplete output cannot be committed by accident. A rejected key's error message echoes a masked fragment of it, so review any file before publishing it.
- **Starter failures.** If one call fails or times out, the starter stops and writes no answers, but earlier calls may already be billed. Keep `results_baseline_calls.txt` and count those calls.
