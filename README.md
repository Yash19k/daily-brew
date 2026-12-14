# Daily Brew | A + B

**Working starter, before implementation.** See [Start here](START-HERE.md) and [the reviewed design](docs/ARCHITECTURE.md). No runtime dependencies for these offline checks. From this folder with Python 3.11+ run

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

Still to do: the optimized assistant, paired runner, HTML, illustrations, browser verification, actual transcripts and measured results. Add the five-minute clean setup after testing it.

## Owner-run live baseline (not yet run, unverified)

Nothing below has been run against the real API in this repo. Run the commands from this folder after checking access, current prices and the dated FX rate. `tools/smoke.py` refuses `--live` until prices, FX and budget are set.

```powershell
python -m venv .venv; .venv\Scripts\Activate.ps1   # if blocked: Set-ExecutionPolicy -Scope Process Bypass
python -m pip install -r requirements.txt   # pins openai==3.68.0
python -X utf8 -m unittest                   # rerun the offline tests with the real SDK installed; still no network
Copy-Item .env.example .env                  # then fill it privately; never paste the key in chat
python -X utf8 tools/smoke.py                # offline: settings and worst-case INR, sends nothing
New-Item -ItemType Directory -Force results | Out-Null
$stamp = Get-Date -Format yyyyMMddTHHmmss
cmd /c "python -X utf8 tools\smoke.py --live > results\smoke-live-$stamp.txt 2>&1"   # ONE paid request, saved as UTF-8
Get-Content -Encoding utf8 "results\smoke-live-$stamp.txt"
cmd /c "python -X utf8 baseline.py 2> results_baseline_calls.txt"   # employer starter: 15 paid requests
python -X utf8 tools/archive_starter.py      # move both files to results/starter-<UTC time>/ with input hashes
```

**Model.** Set by `OPENAI_MODEL`; the `.env.example` default is `gpt-5.4-nano`. OpenAI deprecated it on 2026-10-01, and it shuts down on 2027-04-01 ([sources](docs/SOURCES.md)). Both arms must use the same model. If it has to change, treat that as a new run version: record why, and keep earlier runs separate.

Before `--live`, check the first line of the offline smoke output. It says whether the model and key come from the environment or `.env`, since a key left in the environment wins and is the one billed. It also warns if `OPENAI_BASE_URL` or similar SDK settings are set. The smoke question is outside the frozen 15. `cmd /c` is used because `>` in Windows PowerShell 5.1 writes UTF-16. Each smoke run gets its own timestamped file. Git ignores `results/` and the two root starter files, so raw, private or incomplete output cannot be committed by accident. A rejected key's error message echoes a masked fragment of it, so review any file before copying it to `evidence/` for publication. The baseline writes its answers to `results_baseline.json`. Its stderr goes to `results_baseline_calls.txt`, one `provider-call` line per request with the returned model ID, status and usage, because baseline.py itself discards them. Run the archive step immediately. It moves both files, so a stale output can never be archived twice. If one call fails or times out, the starter stops and writes no answers, but earlier calls may already be billed. Keep `results_baseline_calls.txt` (rename it before any rerun, which would overwrite it), count those calls in spend and check the provider usage page.

## Results pending

| Version | Avg input | Avg output | Est. ₹ per 1,000 | Avg latency (s) | Good / 15 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | — | — | — | — | — |
| Optimized | — | — | — | — | — |

After grading, run `python -X utf8 tools/report.py results/RUN_ID` with your own run directory. Include measured answers, price and FX dates and sources, formula, trade-offs, changed IDs, logs, three AI corrections, personal decision, recording URL, and next week priorities. See [measurement](docs/MEASUREMENT.md), [submission](docs/SUBMISSION.md) and [AI notes](AI_NOTES.md).

## Rollout and Dubai

Preview a draft in staging. Check 375 px, both products and offer transitions in local time and UTC. Monitor broken images, render failures and wrong prices. Disable the promo or restore the previous build on failure.

Select the market first. Reuse brewing knowledge. Load market-specific AED prices, shipping rules, offer windows and time zones, then choose English or Arabic presentation and test right-to-left layout. Do not substitute India-specific facts for missing UAE data.
