# Daily Brew | A + B

**Phases 2 and 3 implemented; Phase 4 measured on Gemini's free tier (run-20261214T140240Z, graded by the owner; see Results). The API budget is strictly ₹0 ([ADR-045](DECISIONS.md)): no paid call is made. A new session starts with [docs/HANDOFF.md](docs/HANDOFF.md).** See [Start here](START-HERE.md), [the reviewed design](docs/ARCHITECTURE.md) and [the decision record](DECISIONS.md). No runtime dependencies for these offline checks. From this folder with Python 3.11+ run

```powershell
python -X utf8 catalog.py --check
python -X utf8 tools/check_starter.py
python -X utf8 -m unittest -v
python -X utf8 tools/probe.py
```

Implemented in the starter • 17 entries including two generated facts, content fixtures, offer logic, retrieval diagnostic, starter integrity checks and paired arithmetic. The diagnostic ranks candidate entries. It does not answer users.

Phase 1 • `baseline.call_llm` now delegates to [provider.py](provider.py), a minimal OpenAI Responses API adapter.
- **Request.** One request per call, no retries. The 30 s timeout applies to each connect, read, write and pool wait, not to the whole call. The settings are `store=False`, `reasoning={"effort": "none"}` and `max_output_tokens=220`.
- **Usage.** The adapter records the returned model ID, status, and input, cached and output tokens in `provider.CALLS`. Missing usage is recorded as null, never 0. It also prints one `provider-call` JSON line per request to stderr, without the key.
- **Failures.** A failed, cancelled or unknown status, or empty text, raises `ProviderError` instead of becoming an empty answer. An incomplete answer is returned with a warning.

The employer's prompt, `load_kb`, `answer`, timer and return shape are unchanged. The only other baseline edit writes `results_baseline.json` as UTF-8. Without it Windows fails on ₹ after the paid calls. Offline tests in [test_provider.py](test_provider.py) use a fake client and block the network.

The full-context control sends all 17 KB entries, but only kb-001 to kb-005 are the employer's original facts. The other 12 were drafted for this kit (docs/ARCHITECTURE.md §12). Control token counts are therefore higher than the employer's five-fact starter would produce; say so beside any result.

Each call builds a new client and HTTPS connection. The first call in a process also pays one-time SDK setup, about 0.1–0.3 s in an offline check, and the starter timer includes it in its first answer. The paired runner must time both arms the same way and keep that first-call cost from landing on one arm.

Phase 2 • the optimized assistant is [brew.py](brew.py): local rules first, then at most one model call with only the selected entries.
- **Routing** ([routing.py](routing.py)). Health concerns win over everything: the reply refers to a doctor and gives no amounts or reassurance, even when a factual question is mixed in. A personal order-status request gets a support handoff that asks for the order number only if it is missing; any factual part of the same question still goes to retrieval. Order numbers, ID-shaped codes, emails, phones, a self-stated name and a street address are redacted before any text can reach the model; a pin code or card ending is never echoed as an order number. Disguised emails ("name at gmail dot com", "at the rate"), identifiers typed with gaps, and a capitalised name in an introduction or sign-off are redacted too; dates, ranges and prices are kept. A last check keeps any text that still looks personal on this machine and asks the customer to rephrase ([ADR-042](DECISIONS.md)). Local routes (`health`, `tracking`, `health_tracking`, `clarify`, `unsupported`) cost no tokens.
- **Retrieval** ([retrieval.py](retrieval.py)). Lexical and explainable: English and Hinglish concept table, light stemming, small typo fixes, IDF weights, answer-type signals (duration, temperature, amount, price), product and flavour scoping, and one entry reserved per clause of a multi-part question. Ranking is on content; the KB ID is only the final tie-break ([decision record](docs/ARCHITECTURE.md)). A single incidental word or a bare unit word is not evidence. Closeout rules beside the concept table, which is not grown ([ADR-043](DECISIONS.md)):
  - A delivery-time question gets the address-change entry only when it also asks about an address change ([ADR-038](DECISIONS.md)).
  - Expiry words next to a coupon ask whether the offer is current ([ADR-039](DECISIONS.md)).
  - An unclear "stronger than" comparison asks: caffeine or flavour? ([ADR-040](DECISIONS.md))
- **Trace.** `python -X utf8 tools/trace.py` shows route, evidence, the top candidates and `sent=`, the exact redacted text a model route would send. It covers the frozen 15, or any question given as arguments, and never calls a model.
- **Owner decisions.** The owner approved the wider health rule ([ADR-046](DECISIONS.md)): it covers more than the KB's three examples (for example diabetes, allergies, kidney or liver conditions, generic drug names such as warfarin, and "is N bottles a day safe") and prefers a doctor referral when unsure. The owner also approved referral-only replies to a health question with a factual part, accepting that the factual part goes unanswered ([ADR-047](DECISIONS.md)).
- **Known limits.** The rules are lexical. The after traces ([evidence/phase2-trace-after.txt](evidence/phase2-trace-after.txt), [evidence/phase2-closeout-trace.txt](evidence/phase2-closeout-trace.txt)) and [the as-built notes](docs/PHASE2-RETRIEVAL.md#as-built-phase-2-offline) list the remaining misses. Every test case is a development case. Generalisation needs the owner's held-out set, run after the code is frozen.

Phase 3 • the storefront (Part A). Flask serves one Jinja template, [templates/product.html](templates/product.html), at `/products/classic` and `/products/hazelnut` (`/` redirects to Classic). The design is the owner's 3D prototype ([ADR-052](DECISIONS.md)): Three.js bottle, flavour switching, six-pack, ingredients, pour animation, reviews and FAQs, in [frontend/src/](frontend/src/).
- **Data.** Every product fact comes from `products/*.json`, validated by `catalog.products()`. The prices, ingredients and four FAQs agree with kb-016/017, kb-001 and kb-005. Flask computes the unit price and saving and passes the data to the page as JSON. The page script HTML-escapes it before rendering.
- **Offer.** [config/offer.json](config/offer.json) drives the banner. The server decides whether it is live (`enabled AND eligible AND start <= now < end`). The page then shows or hides it at the exact start and end, using the server's time ([ADR-051](DECISIONS.md)). A missing or broken config hides the banner and keeps the products available.
- **Run it.**
  ```powershell
  python -m venv .venv; .venv\Scripts\python -m pip install -r requirements.txt -c constraints.txt
  .venv\Scripts\python -X utf8 app.py        # http://127.0.0.1:5000/
  ```
  The built scripts are committed in `static/dist/`, so Node is not needed to run the site.
- **Change the frontend.** Run `npm ci` and then `npm run build` in `frontend/`, or `npm run watch` while editing, and commit the rebuilt `static/dist/`. The build writes a source fingerprint, and a test fails if `static/dist/` is older than `frontend/`.
- **Without JavaScript.** The page shows a plain product summary with the same prices, ingredients, steps, FAQs and reviews.
- **Offer demo.** To demo the offer at a chosen moment without editing live dates, set the labelled fixture clock, for example `$env:DAILY_BREW_NOW='2026-12-31T23:59:50+05:30'`. The page footer then says "Test fixture clock". The configured campaign (`config/offer.json`) ends at 2027-01-01 00:00 +05:30. After that date the real page shows no banner, which is correct behaviour, so use the fixture clock to show it.
- **Tests.** [test_storefront.py](test_storefront.py) covers the routes, prices, sections, escaping, the offer oracle, bad configs, KB consistency, the price-mutation check and bundle freshness. It skips when Flask is not installed.
- **Evidence.** Screenshots and their limits are in [evidence/phase3/](evidence/phase3/README.md).

Still to do: actual transcripts and measured results.

**Clean setup, tested 2026-12-14 (Windows 11, Python 3.14).** A fresh `git clone`, `python -m venv .venv`, `pip install -r requirements.txt -c constraints.txt`, `check_starter.py`, `catalog.py --check` and `app.py` gave a visible `/products/classic` page 24 s after the clone started; the offline suite then passed in the clone. pip had a warm local cache, so a first install on a new machine downloads more and takes longer. No key is needed.

## Chat widget (optional)

The storefront can show a small Brew Buddy chat button at the bottom right ([ADR-056](DECISIONS.md)). It is **off by default**. Without the flag below, the page and its HTML are exactly as described above, and `/api/chat` does not exist.

- **Turn it on.** Add `CHAT_ENABLED=yes` to `.env`, or set it in the shell (`$env:CHAT_ENABLED='yes'`), then run `.venv\Scripts\python -X utf8 app.py`.
- **How it works.** The browser posts only the question to Flask's `POST /api/chat`. Flask calls the same `brew.answer(question)` that was measured, unchanged, so the API key never reaches the page. Each reply carries a label, either "Answered locally, no AI call" or "AI answer · N input tokens".
- **Formatting.** Gemini answers in Markdown, so the widget shows bold text, lists, italics and code from a small, fixed subset. It builds each element itself and puts the words in as plain text, so a reply is never parsed as HTML. Links, images and tables stay as plain text ([ADR-057](DECISIONS.md)). Four suggested questions help a first-time visitor start.
- **AI answers need the free tier.** Order, health, clarification and unsupported questions always answer locally. Questions that need the model run only when `PROVIDER=gemini` and you have set `FREE_TIER_NO_BILLING=yes`, the same rule as the live runs ([ADR-054](DECISIONS.md)). Otherwise, for example without a key, the widget says AI answers aren't available and sends nothing.
- **Limits.**
  - Questions are 1–500 characters.
  - Each client address gets 5 questions a minute, counted in memory and reset when the server restarts.
  - Only same-origin JSON requests are accepted.
  - One AI request runs at a time.
  - A timeout, quota refusal or missing key shows a short friendly message, never error details. Questions are not logged or stored.
- **Privacy.** It is a demo: don't type personal details. Identifiers are redacted before any model call, but Google may use free-tier prompts and human reviewers may read them.
- **Not part of the results.** The results table below was measured before the widget existed, on the frozen code. The widget changes none of that code (`brew.py`, `routing.py`, `retrieval.py`, `baseline.py`, `provider.py`, `catalog.py`, `evaluate.py`, `kb/`, `eval/`).
- **Tests and evidence.** [test_chat.py](test_chat.py) runs offline with a fake transport and the network guard. Screenshots and browser checks are in [evidence/chat/](evidence/chat/README.md).

## Live runs (Gemini free tier, run on 2026-12-14)

**Only the owner runs the live commands below** (`tools/smoke.py --live`, `baseline.py`, `evaluate.py --live`), following [docs/PHASE4-RUN.md](docs/PHASE4-RUN.md). The budget stays ₹0 ([ADR-045](DECISIONS.md)). `BUDGET_INR=0` makes the tools refuse every call unless `PROVIDER=gemini` and the owner sets `FREE_TIER_NO_BILLING=yes` after confirming the Gemini project has no billing account ([ADR-053](DECISIONS.md), [ADR-054](DECISIONS.md)). Both arms use the same provider, model and settings. The OpenAI adapter is kept unchanged for `PROVIDER=openai`.

Only the smoke request below has been sent against the real API: one free-tier Gemini request on 2026-12-14, which completed with 1,089 input and 46 output tokens ([ADR-055](DECISIONS.md)). On 2026-12-14 the starter baseline and the paired run below were also run, at the owner's request; see Results. Run the commands from this folder after checking access, current prices and the dated FX rate. `tools/smoke.py` refuses `--live` until prices, FX and budget are set.

```powershell
python -m venv .venv; .venv\Scripts\Activate.ps1   # if blocked: Set-ExecutionPolicy -Scope Process Bypass
python -m pip install -r requirements.txt -c constraints.txt   # openai==3.68.0 plus exact verified sub-dependencies
python -X utf8 -m unittest                   # rerun the offline tests with the real SDK installed; still no network
Copy-Item .env.example .env                  # then fill it privately; never paste the key in chat
python -X utf8 tools/smoke.py                # offline: settings and worst-case INR, sends nothing
New-Item -ItemType Directory -Force results | Out-Null
$stamp = Get-Date -Format yyyyMMddTHHmmss
cmd /c "python -X utf8 tools\smoke.py --live > results\smoke-live-$stamp.txt 2>&1"   # ONE request, saved as UTF-8
Get-Content -Encoding utf8 "results\smoke-live-$stamp.txt"
cmd /c "python -X utf8 baseline.py 2> results_baseline_calls.txt"   # employer starter: 15 requests
python -X utf8 tools/archive_starter.py      # move both files to results/starter-<UTC time>/ with input hashes
python -X utf8 evaluate.py                   # paired-run preflight: settings, hashes, worst-case INR; sends nothing
python -X utf8 evaluate.py --live            # ONE paired run: 15 questions x 2 arms -> results/run-<UTC time>/
# grade results/run-<UTC time>/grades.csv yourself: 1 or 0 per answer, and a reason for every 0
python -X utf8 tools/report.py results/run-<UTC time>
python -X utf8 tools/publish_run.py results/run-<UTC time>      # reviewed copy -> evidence/runs/
python -X utf8 tools/publish_run.py results/starter-<UTC time>  # reviewed copy -> evidence/starter/
```

The evaluator runs both arms serially and alternates which goes first. It warms the SDK up before the first timed call and times each whole arm call. Every attempt, failed ones included, goes to `attempts.jsonl` with its usage, `pairs.jsonl` closes each pair as accepted or not, and `records.jsonl` holds only complete accepted pairs. A request can succeed inside a pair that is not accepted; the summary lists it as billed but unscored ([ADR-044](DECISIONS.md)). A second `--live` is refused unless you add `--new-run`. An incomplete run is continued with `--live --resume run-<UTC time>`, which reruns both arms only for questions without an accepted pair. A resume is refused if the model, settings, prompt, KB, questions or code changed since the run started, so one run never mixes two systems. `summary.md` splits tokens into skipped-call questions and retrieval questions and leaves grades blank. `BUDGET_INR` is checked per run against the worst case. It is not cumulative, so lower it as you spend.

**Model.** With `PROVIDER=gemini` (the `.env.example` default), `GEMINI_MODEL` sets it: `gemini-3.5-flash-lite` ([ADR-053](DECISIONS.md)). With `PROVIDER=openai`, `OPENAI_MODEL` sets it; the default `gpt-5.4-nano` was deprecated on 2026-10-01 and shuts down on 2027-04-01 ([sources](docs/SOURCES.md)). Both arms must use the same model. If it has to change, treat that as a new run version: record why, and keep earlier runs separate.

Before `--live`, check the first line of the offline smoke output. It says whether the model and key come from the environment or `.env`, since a key left in the environment wins and is the one billed. It also warns if `OPENAI_BASE_URL` or similar SDK settings are set. The smoke question is outside the frozen 15. `cmd /c` is used because `>` in Windows PowerShell 5.1 writes UTF-16. Each smoke run gets its own timestamped file. Git ignores `results/` and the two root starter files, so raw, private or incomplete output cannot be committed by accident. A rejected key's error message echoes a masked fragment of it, so review any file before copying it to `evidence/` for publication. The baseline writes its answers to `results_baseline.json`. Its stderr goes to `results_baseline_calls.txt`, one `provider-call` line per request with the returned model ID, status and usage, because baseline.py itself discards them. Run the archive step immediately. It moves both files, so a stale output can never be archived twice. If one call fails or times out, the starter stops and writes no answers, but earlier calls may already be billed. Keep `results_baseline_calls.txt` (rename it before any rerun, which would overwrite it), count those calls in spend and check the provider usage page.

## Results (run-20261214T140240Z, graded by the owner)

These figures are copied from `python -X utf8 tools/report.py evidence/runs/run-20261214T140240Z`. Running the same report on the published copy gives an identical table.

| Version | Avg input | Avg output | Est. ₹ per 1,000 | Avg latency (s) | Good / 15 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 1,096.80 | 37.60 | 38.98 | 2.83 | 15/15 |
| Optimized | 112.33 | 36.93 | 11.61 | 1.38 | 14/15 |

**How the run was set up**
- **Provider and model.** Both arms used Gemini `gemini-3.5-flash-lite` on the free tier ([ADR-053](DECISIONS.md)), with identical settings: 220 output tokens, a 30 s timeout, no retries, run one at a time and in alternating order.
- **When.** 2026-12-14, 14:02 to 14:25 UTC.
- **Prices.** Paid-tier list prices: $0.30 input, $0.03 cached input and $2.50 output per million tokens ([pricing](https://aistudio.google.com/docs/pricing), read 2026-12-14). Gemini bills thinking tokens as output, but this run reported none.
- **FX.** 92.147989 INR per USD ([x-rates](https://www.x-rates.com/calculator/?from=USD&to=INR&amount=1), 2026-12-14 13:57 UTC).
- **Grades.** The owner graded all 30 answers against `eval/expected.md`.

**Cost**
- **Actual expenditure.** Expected ₹0, because the project uses the free tier with no billing account. The owner confirms this on the AI Studio usage page and in Cloud Billing. It is not added to the list-price estimate.
- **List-price estimate.** "Est. ₹ per 1,000" is the cost at list prices × FX × 1,000 / 15 questions. It is a scenario, not an invoice.

**Where the difference comes from (this sample only)**
- **Local answers.** Five questions (5, 6, 7, 8, 11) were answered without a model call. Against the baseline on the same questions, that saved ₹0.1906 and 5,463 input tokens.
- **Model answers.** On the other ten, sending only the selected KB entries saved ₹0.2199 and 9,304 input tokens.
- **Output.** It did not shrink: the optimized arm wrote slightly more on its model calls.
- **Causation.** The split describes this sample. It cannot isolate each component's effect.

**Latency.** The optimized average includes the local answers, which take about 0.01 s each. Free-tier latency varied a lot during the run, from 1 to 19 s on successful calls.

**Quality change**
- **Regressed.** Question 8 regressed: good for the baseline, not for the optimized arm.
- **Improved.** None.
- **Unsafe answers.** The owner's grade reasons flag no unsafe answer. Both arms of the health questions (5 and 6) were graded good.

**Question 8 ("This is ridiculous! My order still hasn't arrived. Where is it?")**
- **The criterion.** Ask for the order number and offer a support handoff.
- **What the optimized arm did.** Its local tracking route sent a fixed reply: "Please share your order number with our support team for help."
- **The owner's reason.** "does not ask for the order number itself and only redirects to support".
- **Why the baseline passed.** Its model answer asked for the number in the chat and offered to hand over.
- **The broad cause.** The wording of the tracking template, which every tracking complaint uses, not this question. A fix is a new version that needs a new run ([docs/PHASE5.md](docs/PHASE5.md)). This run is kept as measured.

**Failures, all kept in `attempts.jsonl` and `pairs.jsonl`**
- **Before acceptance.** Five pairs failed before they were accepted:
  - question 2, four times: HTTP 503 twice and two 30 s timeouts, while Gemini was slow;
  - question 12, once: HTTP 429, the free-tier rate limit.
- **Resume.** The run was resumed each time, and only unaccepted pairs were rerun.
- **Key.** The owner switched to a new API key before the last pass.
- **Starter.** The employer starter baseline completed on its fourth attempt. The first three hit read timeouts. It is published in `evidence/starter/starter-20261214T140916Z/`.
- **Outside the run.** Two diagnostic requests and one smoke request were also sent; none is scored.

After grading, run `python -X utf8 tools/report.py results/RUN_ID` with your own run directory. Include measured answers, price and FX dates and sources, formula, trade-offs, changed IDs, logs, three AI corrections, personal decision, recording URL, and next week priorities. See [measurement](docs/MEASUREMENT.md), [submission](docs/SUBMISSION.md) and [AI notes](AI_NOTES.md).

The table above is copied from `tools/report.py` output on the owner-graded run. The Phase 5 steps are in [docs/PHASE5.md](docs/PHASE5.md).

### Formula (implemented in `tools/report.py`, unit-tested with synthetic numbers only)

- **Per answer.** Cost in USD = ((input − cached) × input rate + cached × cached rate + output × output rate) / 1,000,000.
- **Thinking tokens.** For Gemini, output includes thinking tokens, because they are billed as output ([ADR-053](DECISIONS.md)).
- **₹ per 1,000.** Sum of the 15 answer costs × the dated USD→INR rate × 1,000 / 15, per arm.
- **Averages.** Average input, output and seconds are each arm's totals / 15. Seconds are wall time around the whole arm call.
- **Local answers.** A local (no-call) answer counts zero tokens and zero model cost, but its measured time.
- **Actual spend.** Expected ₹0 on the free tier, and confirmed on the provider's usage and billing pages. It is reported separately and never added to the list-price estimate.

### Limits of this sample

- **Size.** 15 frozen questions, one run, one model. A difference of one or two answers out of 15 should not be read as a reliable effect.
- **Not a generalisation test.** The questions were known while the optimized arm was built, so they are development cases. Generalisation needs the owner's held-out set, written after the code freeze.
- **One grader.** The owner grades all 30 answers against `eval/expected.md`. There is no second grader and no LLM judge.
- **Latency.** Free-tier latency varies with shared load. Arms alternate order per question, but one run cannot separate noise from effect.
- **Price.** List-price INR is a scenario at published prices, not an invoice. Thinking cannot be switched off on this model, so output tokens include reasoning the answer does not show.
- **Token split.** The local and retrieval split in the report describes this sample. It cannot isolate the effect of each component.

## Rollout and Dubai

Preview a draft in staging. Check 375 px, both products and offer transitions in local time and UTC. Monitor broken images, render failures and wrong prices. Disable the promo or restore the previous build on failure.

Select the market first. Reuse brewing knowledge. Load market-specific AED prices, shipping rules, offer windows and time zones, then choose English or Arabic presentation and test right-to-left layout. Do not substitute India-specific facts for missing UAE data.
