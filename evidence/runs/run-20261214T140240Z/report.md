Output of `python -X utf8 tools/report.py results/run-20261214T140240Z`:

| Version | Avg input | Avg output | Est. INR / 1,000 | Avg seconds | Good / 15 |
|---|---:|---:|---:|---:|---:|
| baseline | 1096.80 | 37.60 | 38.9823 | 2.8313 | 15/15 |
| optimized | 112.33 | 36.93 | 11.6137 | 1.3755 | 14/15 |
Regressed IDs = [8]
Improved IDs = []
Local group [5, 6, 7, 8, 11] | control minus optimized for this sample = INR 0.19064497, 5463 input tokens
Model group [1, 2, 3, 4, 9, 10, 12, 13, 14, 15] | control minus optimized for this sample = INR 0.21988353, 9304 input tokens
