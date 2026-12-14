# Daily Brew | A + B

**Working starter, before implementation.** See [Start here](START-HERE.md) and [the reviewed design](docs/ARCHITECTURE.md). No runtime dependencies for these offline checks. From this folder with Python 3.11+ run

```powershell
python -X utf8 catalog.py --check
python -X utf8 tools/check_starter.py
python -X utf8 -m unittest -v
python -X utf8 tools/probe.py
```

Implemented in the starter • 17 entries including two generated facts, content fixtures, offer logic, retrieval diagnostic, starter integrity checks and paired arithmetic. The diagnostic ranks candidate entries. It does not answer users.

Phase 1 • `baseline.call_llm` now delegates to [provider.py](provider.py), a minimal OpenAI Responses API adapter. It sends one request per call with no retries and a 30 s timeout. The settings are `store=False`, `reasoning={"effort": "none"}` and `max_output_tokens=220`. The adapter records returned model ID, status and input, cached and output tokens in `provider.CALLS`. Missing usage is recorded as null, never 0. The employer's prompt, `load_kb`, `answer`, timer and return shape are unchanged. The only other baseline edit writes `results_baseline.json` as UTF-8. Without it Windows fails on ₹ after the paid calls. Offline tests in [test_provider.py](test_provider.py) use a fake client and block the network. The optimized assistant, paired runner, HTML, illustrations, browser verification, actual transcripts and measured results remain. Add the five-minute clean setup after testing it.

## Owner-run live baseline (not yet run, unverified)

Nothing below has been run against the real API in this repo. Run the commands from this folder after checking access, current prices and the dated FX rate. `tools/smoke.py` refuses `--live` until prices, FX and budget are set.

```powershell
python -m venv .venv; .venv\Scripts\Activate.ps1   # if blocked: Set-ExecutionPolicy -Scope Process Bypass
python -m pip install -r requirements.txt   # pins openai==3.68.0
Copy-Item .env.example .env                  # then fill it privately; never paste the key in chat
python -X utf8 tools/smoke.py                # offline: settings and worst-case INR, sends nothing
New-Item -ItemType Directory -Force results | Out-Null
cmd /c "python -X utf8 tools\smoke.py --live > results\smoke-live.txt 2>&1"   # ONE paid request, saved as UTF-8
Get-Content -Encoding utf8 results\smoke-live.txt
cmd /c "python -X utf8 baseline.py 2> results_baseline_calls.txt"   # employer starter: 15 paid requests
python -X utf8 tools/archive_starter.py      # move both files to results/starter-<UTC time>/ with input hashes
```

The smoke question is outside the frozen 15. `cmd /c` is used because `>` in Windows PowerShell 5.1 writes UTF-16. The baseline writes its answers to `results_baseline.json`. Its stderr goes to `results_baseline_calls.txt`, one `provider-call` line per request with the returned model ID, status and usage, because baseline.py itself discards them. Run the archive step immediately. It moves both files, so a stale output can never be archived twice. If one call fails or times out, the starter stops and writes no answers, but earlier calls may already be billed. Keep `results_baseline_calls.txt` (rename it before any rerun, which would overwrite it), count those calls in spend and check the provider usage page.

## Results pending

| Version | Avg input | Avg output | Est. ₹ per 1,000 | Avg latency (s) | Good / 15 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | — | — | — | — | — |
| Optimized | — | — | — | — | — |

After grading, run `python -X utf8 tools/report.py results/RUN_ID` with your own run directory. Include measured answers, price and FX dates and sources, formula, trade-offs, changed IDs, logs, three AI corrections, personal decision, recording URL, and next week priorities. See [measurement](docs/MEASUREMENT.md), [submission](docs/SUBMISSION.md) and [AI notes](AI_NOTES.md).

## Rollout and Dubai

Preview a draft in staging. Check 375 px, both products and offer transitions in local time and UTC. Monitor broken images, render failures and wrong prices. Disable the promo or restore the previous build on failure.

Select the market first. Reuse brewing knowledge. Load market-specific AED prices, shipping rules, offer windows and time zones, then choose English or Arabic presentation and test right-to-left layout. Do not substitute India-specific facts for missing UAE data.
