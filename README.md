# Daily Brew | A + B

**Working starter, before implementation.** See [Start here](START-HERE.md) and [the reviewed design](docs/ARCHITECTURE.md). No runtime dependencies for these offline checks. From this folder with Python 3.11+ run

```powershell
python -X utf8 catalog.py --check
python -X utf8 tools/check_starter.py
python -X utf8 -m unittest -v
python -X utf8 tools/probe.py
```

Implemented in the starter • 17 entries including two generated facts, content fixtures, offer logic, retrieval diagnostic, starter integrity checks and paired arithmetic. The diagnostic ranks candidate entries. It does not answer users. The baseline adapter still raises NotImplementedError. Provider, optimized assistant, paired runner, HTML, illustrations, browser verification, actual transcripts and measured results remain. Add the five-minute clean setup after testing it.

## Results pending

| Version | Avg input | Avg output | Est. ₹ per 1,000 | Avg latency (s) | Good / 15 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | — | — | — | — | — |
| Optimized | — | — | — | — | — |

After grading, run `python -X utf8 tools/report.py results/RUN_ID` with your own run directory. Include measured answers, price and FX dates and sources, formula, trade-offs, changed IDs, logs, three AI corrections, personal decision, recording URL, and next week priorities. See [measurement](docs/MEASUREMENT.md), [submission](docs/SUBMISSION.md) and [AI notes](AI_NOTES.md).

## Rollout and Dubai

Preview a draft in staging. Check 375 px, both products and offer transitions in local time and UTC. Monitor broken images, render failures and wrong prices. Disable the promo or restore the previous build on failure.

Select the market first. Reuse brewing knowledge. Load market-specific AED prices, shipping rules, offer windows and time zones, then choose English or Arabic presentation and test right-to-left layout. Do not substitute India-specific facts for missing UAE data.
