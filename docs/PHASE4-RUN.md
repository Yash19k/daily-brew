# Phase 4 run sheet: owner-only commands

Only the owner runs the commands in steps 3 to 6. No AI agent runs them or reads their raw output before the owner has reviewed it (CLAUDE.md). The provider is Gemini `gemini-3.5-flash-lite` on the free tier (DECISIONS.md ADR-053). The budget stays ₹0 (ADR-045), and the free-tier rule is ADR-054. Run every command from the repository root in Windows PowerShell.

## 1. On the day, before any key is used

Check each of these yourself. Do not continue if any one fails.

1. In Google AI Studio, the API key's Cloud project has **no linked billing account**. Never click "Set up billing" or "Upgrade".
2. The account is a personal Google account, not a Workspace enterprise account.
3. The AI Studio rate-limit page shows a non-zero free quota for `gemini-3.5-flash-lite`. The run needs 1 smoke request, 15 starter requests and at most 30 paired requests, sent one at a time.
4. Re-read the pricing page (aistudio.google.com/docs/pricing) and note today's paid-tier input, cached-input and output prices per million tokens. Note a dated USD to INR rate and its source. These figures give the theoretical cost only.
5. Remember that free-tier prompts may be read by reviewers. The frozen questions and the KB are fictional. Do not send real customer messages.

## 2. Offline checks (anyone may run these; they send nothing)

```powershell
git status --short                        # expect no output: a clean checkout
python -X utf8 tools/check_starter.py      # frozen questions, criteria, seeds and baseline.py unchanged
python -X utf8 catalog.py --check          # kb-016/017 match products/*.json (stale-KB protection)
python -X utf8 -m unittest                 # offline suite; a network attempt fails it
```

## 3. Settings in `.env` (owner only)

Copy `.env.example` to `.env` and fill it in privately:

```
PROVIDER=gemini
GEMINI_API_KEY=<your key>
GEMINI_MODEL=gemini-3.5-flash-lite
FREE_TIER_NO_BILLING=yes          # only after step 1.1 passed today
INPUT_USD_PER_MILLION=<today's figure>
CACHED_INPUT_USD_PER_MILLION=<today's figure>
OUTPUT_USD_PER_MILLION=<today's figure>
USD_TO_INR=<today's figure>
PRICE_SOURCE=<URL>   PRICE_DATE=<date>   FX_SOURCE=<URL>   FX_DATE=<date>
BUDGET_INR=0
```

Leave `BUDGET_INR=0`. With `FREE_TIER_NO_BILLING=yes` and `PROVIDER=gemini`, the billable worst case is 0. The tools still print the published-price worst case as a theoretical figure. Any other combination refuses every call.

## 4. Smoke request

```powershell
python -X utf8 tools/smoke.py      # sends nothing: provider=gemini, model and key sources, billable worst case 0
$stamp = Get-Date -Format yyyyMMddTHHmmss
cmd /c "python -X utf8 tools\smoke.py --live > results\smoke-live-$stamp.txt 2>&1"   # ONE request
```

Open the file and check four things:
- `model_id` holds a `modelVersion`.
- `input_tokens` and `output_tokens` are numbers.
- `status` is `completed`, not `incomplete`.
- `reasoning_tokens` is present.

If the answer is truncated, stop and record the fact. Do not raise the 220-token cap just to get a better score. A change to the cap would be a new, recorded decision.

## 5. The measured runs

```powershell
cmd /c "python -X utf8 baseline.py 2> results_baseline_calls.txt"   # employer starter: 15 requests
python -X utf8 tools/archive_starter.py                              # move both files to results/starter-<UTC time>/
python -X utf8 evaluate.py           # preflight, sends nothing; it must show: hashes OK, KB OK, provider gemini, billable worst case 0
python -X utf8 evaluate.py --live    # ONE paired run: 15 questions x 2 arms -> results/run-<UTC time>/
```

The paired run:
- **Shared settings.** Both arms use the same settings, a warm-up and a serial order: odd question IDs run the baseline first, even IDs the optimized arm first.
- **Record.** Every attempt is recorded with an attempt ID.
- **Stopping.** The run stops at the first failure. A quota refusal shows as `HTTPError 429`.
- **Resuming.** `python -X utf8 evaluate.py --live --resume RUN_ID` reruns both arms only for unaccepted pairs. A resume is refused if any of these changed: the provider, the model, the settings, the code, the KB, the prompt or the no-billing statement.
- **Failures.** Keep every failed attempt. A timeout is never counted as a success.

## 6. Grading and the report (owner only)

1. Grade all 30 answers personally in `results/<run>/grades.csv`, against `eval/expected.md`. No AI agent fills or suggests grades.
2. `python -X utf8 tools/report.py results/<run>` builds the measured table.
3. Confirm the actual expenditure: the AI Studio usage page and Cloud Billing should both show ₹0. Report that figure separately from the list-price INR in `summary.md` and the report, and never add the two together.
4. Review the files, then publish them with `python -X utf8 tools/publish_run.py results/<run>` (and the starter folder). The scan refuses keys, including `AIza…` and `GEMINI_API_KEY=`, and email addresses.

Then return to the AI session for Phase 5.
