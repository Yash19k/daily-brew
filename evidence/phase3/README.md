# Phase 3 storefront screenshots

Captured on 2026-12-14 with headless Microsoft Edge against `python -X utf8 app.py` (Flask, port 5000), using the live offer config (`BREW15`, inside its window).

| File | How it was captured | What it shows |
| --- | --- | --- |
| `*-1440x900-first-screen.png` | Direct 1440 × 900 window | Desktop hero with the 3D bottle, offer banner, flavour switch and price |
| `*-500x900-first-screen.png` | Direct 500 × 900 window | Narrow (mobile-layout) hero with the 3D bottle |
| `*-375x812-first-screen.png` | 375 × 812 iframe | Exact 375 px layout: flavour, pack size and price above the fold |

Limitations, observed rather than assumed:
- Headless Edge cannot draw WebGL inside an iframe, at any width, so the 375 px iframe captures show the hero without the 3D bottle. The same page in a direct window (500 and 1440 px) does draw it. The 375 px bottle has not been seen on a physical phone.
- Headless Edge will not make a window narrower than about 500 px, which is why the direct captures are 500 px wide.
- Horizontal overflow was measured, not eyeballed: at 375 and 320 px the document `scrollWidth` equals the viewport width for both products.
- Offer transitions were checked with the labelled fixture clock (`DAILY_BREW_NOW`): hidden → shown at 2026-12-01 00:00 +05:30, and removed at 2027-01-01 00:00 +05:30.
