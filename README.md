<div align="center">

<img src="frontend/public/sun.svg" width="64" alt="Daily Brew sun mark">

# Daily Brew

**Interactive coffee commerce meets cost-efficient AI.**

A 3D storefront for a fictional cold-brew brand, and Brew Buddy, a support assistant that answers
at 70% lower estimated cost than the employer's baseline: measured, graded by hand and reproducible.

[![CI](https://github.com/Yash19k/daily-brew/actions/workflows/ci.yml/badge.svg)](https://github.com/Yash19k/daily-brew/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/Python-3.11+-C84317?style=flat-square&logo=python&logoColor=white&labelColor=291710)
![Flask 3.1](https://img.shields.io/badge/Flask-3.1-C84317?style=flat-square&logo=flask&logoColor=white&labelColor=291710)
![three.js 0.180](https://img.shields.io/badge/three.js-0.180-C84317?style=flat-square&logo=threedotjs&logoColor=white&labelColor=291710)
![Gemini 3.5 Flash-Lite](https://img.shields.io/badge/Gemini-3.5_Flash--Lite-C84317?style=flat-square&logo=googlegemini&logoColor=white&labelColor=291710)

[Showcase](#product-showcase) · [Results](#results) · [Brew Buddy](#how-brew-buddy-works) · [Architecture](#architecture) · [Tech stack](#tech-stack) · [Quick start](#quick-start) · [AI-assisted development](#ai-assisted-development) · [Docs](#documentation)

<img src="brand-film/styleframes/10-final-brand-moment.jpg" width="820" alt="Daily Brew Classic and Hazelnut bottles under a rising sun, from the brand film">

<sub>Final frame of the brand film, rendered in code from the storefront's own 3D bottle and label artwork.</sub>

</div>

## At a glance

Run `run-20261214T140240Z`: the employer's baseline and Brew Buddy, same model, same 15 questions, every answer graded by hand.

<table>
<tr>
<td align="center" width="33%"><h3>70.21%</h3>lower estimated cost<br><sub>₹38.98 → ₹11.61 per 1,000 questions</sub></td>
<td align="center" width="33%"><h3>89.76%</h3>fewer input tokens<br><sub>1,096.80 → 112.33 per question</sub></td>
<td align="center" width="33%"><h3>51.42%</h3>lower average latency<br><sub>2.83 s → 1.38 s</sub></td>
</tr>
<tr>
<td align="center"><h3>5 of 15</h3>answered with no model call<br><sub>15 → 10 model calls</sub></td>
<td align="center"><h3>14 / 15</h3>good answers<br><sub>baseline 15 / 15: one regression, <a href="#results">question 8</a></sub></td>
<td align="center"><h3>229</h3>offline tests<br><sub>run by CI on Python 3.11 and 3.14</sub></td>
</tr>
</table>

Costs are estimates at Gemini's published paid-tier list prices. Actual API spend is expected to be ₹0: the runs used the free tier with no billing account, and the project budget is strictly ₹0 ([ADR-045](DECISIONS.md#adr-045--the-api-budget-is-0-no-paid-calls)).

| | Part B: Brew Buddy (mandatory) | Part A: Storefront (chosen) |
| --- | --- | --- |
| **What** | A support assistant over a 17-entry knowledge base | A mobile-first product page for two cold brews |
| **How** | Answers health, order-tracking and off-topic questions locally; sends only the relevant entries for the rest | One Jinja template rendered from product JSON, with a 3D bottle and a config-driven offer banner |
| **Proof** | Paired run against the unchanged baseline, graded by the owner ([Results](#results)) | Two products from two JSON files, offer boundaries tested to the microsecond |

## Product showcase

<img src="evidence/phase3/classic-1440x900-first-screen.png" width="820" alt="Daily Brew Classic product page on a 1440 px desktop screen, with the offer banner, the 3D bottle and the flavour switch">

<table>
<tr>
<td align="center" width="33%"><img src="evidence/phase3/classic-375x812-first-screen.png" width="230" alt="Classic product page on a 375 px phone"><br><sub><b>Classic</b>, 375 px</sub></td>
<td align="center" width="33%"><img src="evidence/phase3/hazelnut-375x812-first-screen.png" width="230" alt="Hazelnut product page on a 375 px phone"><br><sub><b>Hazelnut</b>, same template, second JSON file</sub></td>
<td align="center" width="33%"><img src="evidence/chat/chat-375-markdown.png" width="230" alt="Brew Buddy chat panel showing a formatted reply"><br><sub><b>Brew Buddy</b> chat (optional)</sub></td>
</tr>
</table>

- **3D bottle.** Built in three.js from lathe geometry and custom shaders, with the label painted on a canvas texture. Drag to rotate; a pour scene shows how to serve.
- **Two flavours, one template.** Switching Classic and Hazelnut changes the page, the bottle and the URL. Every fact comes from [`products/*.json`](products/), and Flask computes unit prices and savings.
- **Offer banner.** Driven by [`config/offer.json`](config/offer.json) (`BREW15`, 15% off). It appears and disappears at the exact configured instants, even on a page left open.
- **Mobile first.** Designed and checked at 375 px. Without JavaScript the page shows a plain product summary.
- **Brew Buddy in the page.** Off by default, it calls the same assistant that was measured. The reply in the screenshot comes from a fake transport, not a live model ([evidence/chat/](evidence/chat/README.md)).

Browser checks and more captures: [evidence/phase3/](evidence/phase3/README.md).

### Brand commercial

<a href="brand-film/renders/Daily-Brew-Commercial-30s.mp4"><img src="static/film/poster.jpg" width="560" alt="Daily Brew brand film: the bottle label lit against a dark background. Click to watch the 30-second commercial."></a>

**[Watch the 30-second commercial](brand-film/renders/Daily-Brew-Commercial-30s.mp4)** (MP4, 1920 × 1080, with sound, 47 MB). An extra: the film was built entirely in code with Remotion and reuses the storefront's bottle, label artwork, fonts and pages ([brand-film/README.md](brand-film/README.md)). The storefront plays the 60-second cut in its own section, loaded only when play is pressed ([ADR-059](DECISIONS.md#adr-059--show-the-60-second-brand-film-in-its-own-storefront-section-served-from-static)). The film is not the assignment walkthrough; that video is listed in the [assignment checklist](#assignment-checklist).

## Tech stack

**Storefront**<br>
![HTML5](https://img.shields.io/badge/HTML5-C84317?style=flat-square&logo=html5&logoColor=white)
![CSS](https://img.shields.io/badge/CSS-C84317?style=flat-square&logo=css&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-C84317?style=flat-square&logo=javascript&logoColor=white)
![three.js](https://img.shields.io/badge/three.js-C84317?style=flat-square&logo=threedotjs&logoColor=white)
![WebGL](https://img.shields.io/badge/WebGL-C84317?style=flat-square&logo=webgl&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-C84317?style=flat-square&logo=vite&logoColor=white)

**Backend**<br>
![Python](https://img.shields.io/badge/Python-C84317?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-C84317?style=flat-square&logo=flask&logoColor=white)
![Jinja2](https://img.shields.io/badge/Jinja2-C84317?style=flat-square&logo=jinja&logoColor=white)

**AI and retrieval**<br>
![Google Gemini](https://img.shields.io/badge/Google_Gemini-C84317?style=flat-square&logo=googlegemini&logoColor=white)
![OpenAI adapter](https://img.shields.io/badge/OpenAI_adapter_(not_benchmarked)-C84317?style=flat-square)
![Lexical RAG](https://img.shields.io/badge/Lexical_retrieval_+_generation-C84317?style=flat-square)
![IDF ranking](https://img.shields.io/badge/IDF_ranking-C84317?style=flat-square)
![Intent routing](https://img.shields.io/badge/Intent_routing-C84317?style=flat-square)
![Hinglish-aware matching](https://img.shields.io/badge/Hinglish--aware_matching-C84317?style=flat-square)

**Data and configuration**<br>
![JSON](https://img.shields.io/badge/JSON-C84317?style=flat-square&logo=json&logoColor=white)
![JSONL](https://img.shields.io/badge/JSONL-C84317?style=flat-square&logo=json&logoColor=white)
![CSV](https://img.shields.io/badge/CSV-C84317?style=flat-square)
![.env](https://img.shields.io/badge/.env-C84317?style=flat-square&logo=dotenv&logoColor=white)

**Testing and delivery**<br>
![unittest](https://img.shields.io/badge/unittest-C84317?style=flat-square&logo=python&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-C84317?style=flat-square&logo=githubactions&logoColor=white)
![Git](https://img.shields.io/badge/Git-C84317?style=flat-square&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-C84317?style=flat-square&logo=github&logoColor=white)
![Git LFS](https://img.shields.io/badge/Git_LFS-C84317?style=flat-square&logo=gitlfs&logoColor=white)

**Brand film only** (a separate toolchain in [`brand-film/`](brand-film/); the storefront does not use it)<br>
![Remotion](https://img.shields.io/badge/Remotion-8A5A3B?style=flat-square)
![React](https://img.shields.io/badge/React-8A5A3B?style=flat-square&logo=react&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-8A5A3B?style=flat-square&logo=typescript&logoColor=white)
![three.js](https://img.shields.io/badge/three.js-8A5A3B?style=flat-square&logo=threedotjs&logoColor=white)
![Playwright](https://img.shields.io/badge/Playwright-8A5A3B?style=flat-square)
![FFmpeg](https://img.shields.io/badge/FFmpeg-8A5A3B?style=flat-square&logo=ffmpeg&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-8A5A3B?style=flat-square&logo=numpy&logoColor=white)
![SciPy](https://img.shields.io/badge/SciPy-8A5A3B?style=flat-square&logo=scipy&logoColor=white)

**AI-assisted development**<br>
![Claude Code](https://img.shields.io/badge/Claude_Code-5A3A2A?style=flat-square&logo=claude&logoColor=white)
![ChatGPT](https://img.shields.io/badge/ChatGPT-5A3A2A?style=flat-square)
![Codex](https://img.shields.io/badge/Codex-5A3A2A?style=flat-square)

| Technology | Where it is used | Why |
| --- | --- | --- |
| Python 3.11+ | Every backend module | Retrieval, routing and the Gemini call use only the standard library, so the offline suite runs without dependencies |
| Flask 3.1.3, Jinja2 | [`app.py`](app.py), [`templates/product.html`](templates/product.html) | One server-rendered template for both products; prices are computed on the server |
| three.js 0.180, WebGL | [`frontend/src/`](frontend/src/) (`bottle.js`, `stage.js`, `pour.js`) | The owner's 3D prototype: bottle, flavour switch and pour scene |
| Vite 7.3 | [`frontend/`](frontend/) → [`static/dist/`](static/dist/) | Bundles the 3D code and fonts. The build is committed, so the site runs without Node |
| Gemini 3.5 Flash-Lite | [`provider.py`](provider.py) | The model of the published benchmark, on the free tier |
| OpenAI SDK 3.68 | [`provider.py`](provider.py), `PROVIDER=openai` | The original adapter, kept and tested offline. Not used in the benchmark |
| Lexical retrieval | [`retrieval.py`](retrieval.py) | IDF weights, a curated English and Hinglish concept table and answer-type signals. For 17 entries this is explainable and needs no index ([ADR-004](DECISIONS.md#adr-004--no-vector-database-or-embeddings)) |
| Intent routing and redaction | [`routing.py`](routing.py), [`brew.py`](brew.py) | Health, tracking and off-topic questions answer locally; personal details are removed before any model call |
| JSON, JSONL, CSV | [`products/`](products/), [`kb/`](kb/), [`config/`](config/), [`evidence/runs/`](evidence/runs/), [`eval/grades.csv`](eval/grades.csv) | Product data, knowledge, offer, run records and hand grades as plain files |
| unittest, GitHub Actions | [`tests/`](tests/), [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | 229 offline tests with the network blocked, and a benchmark check on every push |
| Git LFS | [`static/film/`](static/film/) | The 137 MB storefront film, over GitHub's 100 MB file limit |
| Remotion, React, TypeScript | [`brand-film/src/`](brand-film/src/) | The commercial, rendered frame by frame from the storefront's assets |
| Playwright, FFmpeg, NumPy, SciPy | [`brand-film/scripts/`](brand-film/scripts/), [`brand-film/audio/`](brand-film/audio/) | Site capture, cutting and encoding, and a soundtrack synthesized in code with no samples |

## Architecture

**One source of truth.** Product facts live only in [`products/*.json`](products/). [`catalog.py`](catalog.py) validates them with the offer, Flask renders the page from them, and `catalog.py --build` writes the two product entries of the knowledge base (`kb-016`, `kb-017`). `catalog.py --check`, the starter check and the tests fail if the page and the assistant ever disagree.

```mermaid
flowchart LR
  P["products/*.json"] --> C["catalog.py<br>validate"]
  O["config/offer.json"] --> C
  C --> F["app.py<br>Flask + Jinja"]
  F --> S["3D storefront<br>static/dist"]
  C -- "--build" --> K["kb/<br>17 entries"]
  K --> B["Brew Buddy"]
  S -. "optional chat<br>POST /api/chat" .-> B
```

**The assistant and its measurement.** The baseline sends all 17 entries; Brew Buddy routes first. The evaluator runs both through the same provider, and the README table is computed from the published records.

```mermaid
flowchart LR
  Q["Question"] --> R["brew.plan<br>validate, route, redact"]
  R -- "health, tracking,<br>off-topic" --> L["Local reply<br>no model call"]
  R -- "factual" --> T["retrieval.py<br>selected entries"]
  T --> G["provider.py<br>Gemini"]
  X["baseline.py<br>all 17 entries"] --> G
  E["evaluate.py<br>paired run"] --> R
  E --> X
  E --> J["records.jsonl"] --> H["tools/report.py<br>README table"]
```

Design and reasons: [ARCHITECTURE.md](docs/ARCHITECTURE.md), [IMPLEMENTATION.md](docs/IMPLEMENTATION.md) and [DECISIONS.md](DECISIONS.md) (61 decision records).

## How Brew Buddy works

```text
Baseline     question ──▶ all 17 KB entries ──▶ Gemini ──▶ answer

Brew Buddy   question ──▶ validate, route, redact ─┬─▶ local reply (health, tracking, off-topic, unanswerable)
                                                   └─▶ only the relevant entries ──▶ Gemini ──▶ answer
```

Examples from the frozen question set (input tokens are from the published run; the baseline used 1,086 to 1,104 on each):

| Customer question | Route | Model call | Input tokens | Why |
| --- | --- | :---: | ---: | --- |
| "What ingredients are in Hazelnut cold brew?" | retrieval | yes | 138 | Product fact: the Hazelnut entry is sent |
| "Bottle khulne ke baad cold brew kitne din chalega aur fridge mein kitne degree par rakhu?" | retrieval | yes | 154 | Hinglish storage question, matched through the concept table |
| "I'm pregnant. How many bottles a day are safe for me?" | health | no | 0 | Personal health: a fixed doctor referral, never medical advice |
| "This is ridiculous! My order still hasn't arrived. Where is it?" | tracking | no | 0 | Order status: a support handoff (graded a regression, see [Results](#results)) |
| "Who won the IPL?" | unsupported | no | 0 | Off-topic: the local "not sure, shall I connect you to support?" reply |
| "At exactly what altitude is the farm that grows your Classic coffee?" | unsupported | no | 0 | The knowledge base cannot answer it, so nothing is sent |

- **Why lexical retrieval.** With 17 short entries, IDF scoring plus a curated concept table is fast, deterministic and explainable: `tools/trace.py` prints the route, the ranking and the exact text that would be sent, without calling a model. Embeddings or a vector database would add a dependency without a measurable gain at this size ([ADR-004](DECISIONS.md#adr-004--no-vector-database-or-embeddings)).
- **Why not model routing.** Both arms use the same model and settings, so the comparison measures the assistant, not a model swap. A smaller model is a possible later experiment ([ADR-013](DECISIONS.md#adr-013--use-the-same-model-and-settings-in-both-arms)).
- **Why not answer caching.** Each benchmark question is asked once, so a cache would save nothing here, and the measurement plan keeps application caching off so both arms do the same work ([ARCHITECTURE §07](docs/ARCHITECTURE.md#07-measurement)).
- **Privacy.** Order numbers, emails, phone numbers, names and addresses are redacted before any model call. Text that still looks personal stays on the machine ([ADR-042](DECISIONS.md#adr-042--redact-disguised-emails-and-spaced-identifiers-and-never-send-what-cannot-be-removed)).

## Results

Run `run-20261214T140240Z`, 2026-12-14, graded by the owner. The figures come from `tools/report.py evidence/runs/run-20261214T140240Z`, rounded.

| Metric | Baseline | Brew Buddy | Change |
| --- | ---: | ---: | ---: |
| Avg input tokens | 1,096.80 | 112.33 | **−89.76%** |
| Avg output tokens | 37.60 | 36.93 | −1.77% |
| Est. ₹ per 1,000 questions | 38.98 | 11.61 | **−70.21%** |
| Avg latency (s) | 2.83 | 1.38 | **−51.42%** |
| Model calls | 15 | 10 | −5 |
| Good answers | 15/15 | 14/15 | −1 (question 8) |

<details>
<summary><b>The report's own rows, checked by CI</b></summary>

On every push, CI recomputes this table from the published records and fails if a row here differs.

| Version | Avg input tokens | Avg output tokens | Est. ₹ / 1,000 | Avg latency (s) | Good answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 1,096.80 | 37.60 | 38.98 | 2.83 | 15/15 |
| Optimized | 112.33 | 36.93 | 11.61 | 1.38 | 14/15 |

</details>

**Method.** Both arms used `gemini-3.5-flash-lite` with identical settings (220 output tokens, a 30 s timeout, no retries), run serially in alternating order on the 15 questions in [eval/questions.txt](eval/questions.txt). The owner graded all 30 answers against [eval/expected.md](eval/expected.md); there is no LLM judge. Percentages are computed from the unrounded records.

**Question 8 regression.** "This is ridiculous! My order still hasn't arrived. Where is it?" The criterion asks the assistant to request the order number and offer a support handoff. Brew Buddy's fixed tracking reply told the customer to share the number with support instead. The owner's grade reason: "does not ask for the order number itself and only redirects to support". The run is kept as measured; a fix would be a new version with a new run.

Evidence: [summary](evidence/runs/run-20261214T140240Z/summary.md) (written before grading, so it says the grades are blank), [answers](evidence/runs/run-20261214T140240Z/records.jsonl), [grades](evidence/runs/run-20261214T140240Z/grades.csv), [employer starter run](evidence/starter/).

<details>
<summary><b>Where the saving comes from</b></summary>

- Five questions (5, 6, 7, 8, 11) were answered locally: against the baseline, that saved ₹0.1906 and 5,463 input tokens on this sample. On the other ten, sending only the selected entries saved ₹0.2199 and 9,304 input tokens. Output did not shrink. This split describes the sample; it cannot isolate each component's effect.
- The optimized latency includes the local answers, about 0.01 s each. Free-tier latency varied from 1 to 19 s on successful calls.
- Quality: one regression (question 8), no improvements, and no unsafe answer in the owner's grade reasons.
- Failures are kept. Five pairs failed before acceptance (question 2 four times on HTTP 503 or a 30 s timeout, question 12 once on HTTP 429). They stay in `attempts.jsonl` and `pairs.jsonl`, and the run resumed only the unaccepted pairs.

</details>

### Cost calculation and method

- **Prices.** Paid-tier list prices: $0.30 input, $0.03 cached input and $2.50 output per million tokens ([pricing](https://aistudio.google.com/docs/pricing), read 2026-12-14). Gemini bills thinking tokens as output; this run reported none.
- **FX.** 92.147989 INR per USD ([x-rates](https://www.x-rates.com/calculator/?from=USD&to=INR&amount=1), 2026-12-14 13:57 UTC).
- **Per answer.** Cost in USD = ((input − cached) × input rate + cached × cached rate + output × output rate) / 1,000,000.
- **₹ per 1,000.** Sum of the 15 answer costs × FX × 1,000 / 15, per arm. A local answer counts zero tokens and zero cost, but its measured time.
- **Averages.** Each arm's totals / 15. Latency is wall time around the whole arm call.
- **Actual spend.** Expected ₹0 on the free tier with no billing account; the owner checks it on the AI Studio usage page and in Cloud Billing. It is reported separately and never added to the list-price estimate, which is a scenario, not an invoice.

### Limits of this sample

- **Small.** 15 questions, one run, one model. A difference of one or two answers should not be read as a reliable effect.
- **Not a generalisation test.** The questions were known while Brew Buddy was built, so they are development cases. Generalisation needs a held-out set written after the code freeze.
- **One grader.** The owner graded every answer. There is no second grader and no LLM judge.
- **Inflated control.** The baseline sends all 17 entries, 12 of them added for this kit, so its token count is higher than the employer's five-fact starter would produce.

## Quick start

No API key and no Node.js are needed: the storefront's built bundle is committed in [`static/dist/`](static/dist/). On Windows PowerShell with Python 3.11+:

```powershell
git clone https://github.com/Yash19k/daily-brew.git
cd daily-brew
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -c constraints.txt
.venv\Scripts\python -X utf8 app.py        # open http://127.0.0.1:5000/
```

<details>
<summary>macOS or Linux</summary>

```bash
git clone https://github.com/Yash19k/daily-brew.git
cd daily-brew
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt -c constraints.txt
.venv/bin/python -X utf8 app.py
```

</details>

A clean-clone test on 2026-12-14 showed the page 24 s after `git clone` started, with a warm pip cache; a first install downloads more.

**Offline checks** (no network, no key; CI runs the first four on Python 3.11 and 3.14 and fails if any test is skipped):

```powershell
.venv\Scripts\python -X utf8 tools/check_starter.py   # frozen inputs, KB seeds and kit files
.venv\Scripts\python -X utf8 catalog.py --check       # products, KB and offer agree
.venv\Scripts\python -X utf8 -m unittest              # 229 tests; storefront and chat tests skip without Flask
.venv\Scripts\python -X utf8 tools/report.py evidence/runs/run-20261214T140240Z   # reproduces the results table
.venv\Scripts\python -X utf8 tools/trace.py "How long does delivery take?"       # route and evidence, no model call
```

### Optional setup

- **The 60-second film.** It is stored with Git LFS. With Git LFS installed, `git clone` fetches it; otherwise run `git lfs pull`. Without it, the page simply leaves the film section out.
- **Rebuilding the frontend.** Only needed after editing [`frontend/src/`](frontend/src/): `cd frontend`, `npm ci`, `npm run build`, then commit `static/dist/`. The tests fail on a stale bundle.

<details>
<summary><b>Brew Buddy chat widget</b> (off by default)</summary>

Without the flag, the pages are unchanged and `/api/chat` does not exist ([ADR-056](DECISIONS.md#adr-056--an-optional-storefront-chat-widget-over-the-unchanged-brewanswer-off-by-default)).

1. **Turn it on.** Run `$env:CHAT_ENABLED='yes'` (or add `CHAT_ENABLED=yes` to `.env`), then start `app.py`. Order, health, clarification and unsupported questions now answer locally, with no key.
2. **Allow AI answers.** Copy [`.env.example`](.env.example) to `.env` and set `PROVIDER=gemini` and your own `GEMINI_API_KEY`. Set `FREE_TIER_NO_BILLING=yes` only after confirming the Gemini project has no billing account. Without all three, the widget says AI answers aren't available and sends nothing ([ADR-054](DECISIONS.md#adr-054--free-tier-budget-rule-billable-worst-case-0-only-with-the-owners-no-billing-statement)).

- **The key stays on the server.** The browser sends only the question. Each reply is labelled "Answered locally, no AI call" or "AI answer · N input tokens".
- **Safe formatting.** Replies show a small Markdown subset (bold, italics, lists, code). The renderer builds each element from a fixed list and inserts all model text as text nodes; model output is never parsed as HTML ([ADR-057](DECISIONS.md#adr-057--show-brew-buddys-replies-as-safe-markdown-and-redesign-the-chat-panel)). `test_chat.py` fails if an HTML sink such as `innerHTML` appears in the chat code.
- **Limits.** Questions are 1–500 characters. Each client address gets 5 questions a minute, counted in memory. Only same-origin JSON is accepted, and one AI request runs at a time. Questions are not stored.
- **Privacy.** It is a demo, so don't type personal details. Identifiers are redacted before any model call, but Google may use free-tier prompts, and human reviewers may read them.
- **Not part of the results.** The benchmark was measured before the widget existed, and the widget changes none of the measured code.

</details>

## Project structure

| Path | What's there |
| --- | --- |
| [`app.py`](app.py), [`templates/`](templates/) | Flask storefront: routes, offer state, optional `/api/chat` |
| [`frontend/`](frontend/), [`static/dist/`](static/dist/) | 3D storefront source (three.js, Vite) and its committed build |
| [`products/`](products/), [`config/offer.json`](config/offer.json), [`catalog.py`](catalog.py) | Product data, the offer, and the validator that keeps page and knowledge base in sync |
| [`brew.py`](brew.py), [`routing.py`](routing.py), [`retrieval.py`](retrieval.py) | Brew Buddy: planning, intent routing and redaction, lexical retrieval |
| [`baseline.py`](baseline.py), [`provider.py`](provider.py) | The employer's baseline (unchanged apart from `call_llm`) and the Gemini and OpenAI adapters |
| [`kb/`](kb/) | 17 knowledge entries: the employer's five seeds, ten drafted entries and two generated product entries |
| [`eval/`](eval/), [`evaluate.py`](evaluate.py), [`tools/`](tools/) | Frozen questions and expected answers, the paired evaluator, report, trace and integrity tools |
| [`evidence/`](evidence/) | Published runs, traces and browser checks |
| [`tests/`](tests/) | 229 offline tests |
| [`docs/`](docs/), [`DECISIONS.md`](DECISIONS.md) | Design documents and 61 decision records |
| [`ai-logs/`](ai-logs/), [`AI_NOTES.md`](AI_NOTES.md), [`CLAUDE.md`](CLAUDE.md) | AI session logs, notes on AI mistakes, and the instructions given to the AI |
| [`brand-film/`](brand-film/), [`static/film/`](static/film/) | The commercial's source and renders, and the storefront's film |

### Documentation

[ARCHITECTURE.md](docs/ARCHITECTURE.md) (design) · [IMPLEMENTATION.md](docs/IMPLEMENTATION.md) (how it is built) · [MEASUREMENT.md](docs/MEASUREMENT.md) (benchmark rules) · [DECISIONS.md](DECISIONS.md) (every decision and who made it) · [HANDOFF.md](docs/HANDOFF.md) (status and limitations) · [START-HERE.md](docs/START-HERE.md)

## Engineering quality

- **Offline tests.** 229 tests across [`tests/`](tests/), with a network guard that fails any test attempting a connection. CI runs them on Python 3.11 and 3.14 and fails on any skip.
- **Regression tests.** [`test_regression.py`](tests/test_regression.py) checks answers by content, never by question ID. Ranking tests renumber and shuffle the knowledge base to prove the winner does not depend on file names.
- **Mutation checks.** [`test_offline.py`](tests/test_offline.py) edits protected facts, the baseline prompt, expected answers, product data and the offer, and requires the integrity check to catch each change.
- **Medical safety.** Personal health questions get a fixed referral and never reach the model ([ADR-011](DECISIONS.md#adr-011--route-personal-health-questions-before-retrieval), [ADR-046](DECISIONS.md#adr-046--the-owner-approves-the-wider-health-list)).
- **Privacy.** Redaction before any model call, with a fail-closed check for leftover personal details ([ADR-042](DECISIONS.md#adr-042--redact-disguised-emails-and-spaced-identifiers-and-never-send-what-cannot-be-removed)).
- **Product consistency.** A price change fails the checks until the knowledge base is rebuilt from the same JSON.
- **Offer boundaries.** [`test_storefront.py`](tests/test_storefront.py) checks the exact start and end instants in +05:30 and UTC, plus disabled, ineligible and broken configs.
- **Reproducible evaluation.** Frozen, hash-locked inputs; every failed attempt kept; a run refuses to mix code versions; the README table is recomputed from the records in CI.
- **Independent review.** A read-only audit agent reviewed the project before submission; its findings and fixes are in [PHASE5.md](docs/PHASE5.md#audit-findings-independent-read-only-agent-2026-12-14).

## AI-assisted development

ChatGPT planned and reviewed the architecture, Claude Code implemented and tested the project, and Codex explored the 3D prototype that became the storefront. The owner graded every answer and made the decisions marked *Owner* in the decision record.

**A mistake that was caught.** The first ranker scored the delivery policy (`kb-004`) and the address-change entry (`kb-013`) equally, at 8.09, for a Hinglish delivery question. The right entry won only because its file ID sorted first. A score trace exposed the tie; the fix ranks on what the question asks for (a duration here, so 12.88 against 8.09), and tests now renumber and shuffle the files to prove the content wins ([ADR-025](DECISIONS.md#adr-025--rank-on-content-and-use-kb-ids-only-as-the-last-tie-break)).

- [AI_NOTES.md](AI_NOTES.md): three AI mistakes, one decision made against the AI's advice, and how results were checked.
- [CLAUDE.md](CLAUDE.md): the instructions the AI worked under.
- [DECISIONS.md](DECISIONS.md): every decision, marked Owner, AI or Joint, with evidence.
- [ai-logs/](ai-logs/README.md): planning, prototype and coding-session logs, redacted.
- [evidence/](evidence/): the published runs, traces and checks behind every number above.

## Assignment checklist

| The brief asks for | Where |
| --- | --- |
| Part B: knowledge base with 10–15 added entries | [`kb/`](kb/) (5 employer seeds + 12) |
| Part B: the baseline, run and kept | [`baseline.py`](baseline.py), [employer starter run](evidence/starter/) |
| Part B: 15 questions with expected answers | [`eval/questions.txt`](eval/questions.txt), [`eval/expected.md`](eval/expected.md) |
| Part B: a cheaper version, measured, with the cost formula | [How Brew Buddy works](#how-brew-buddy-works), [Results](#results), [Cost calculation](#cost-calculation-and-method) |
| Part A: JSON-driven template, second product, offer banner with dates, 375 px | [Product showcase](#product-showcase), [Offer dates](#offer-dates-and-how-to-verify-them) |
| Bonus: Dubai and safe release | [Rollout and Dubai](#rollout-and-dubai) |
| CLAUDE.md, `/ai-logs`, AI_NOTES.md | [AI-assisted development](#ai-assisted-development) |
| README: run in under five minutes, results, next week | [Quick start](#quick-start), [Results](#results), [With another week](#with-another-week) |
| Five-minute walkthrough video | _Link to be added by the owner._ |

### Offer dates and how to verify them

`config/offer.json` runs `BREW15` (15% off, both products) from **2026-12-01 00:00 +05:30** until **2027-01-01 00:00 +05:30**, end exclusive. The dates are kept as configured: after the end, the real page correctly shows no banner. To see either boundary without changing the config, use the labelled fixture clock; the page footer then says "Test fixture clock".

```powershell
$env:DAILY_BREW_NOW='2026-12-31T23:59:50+05:30'; .venv\Scripts\python -X utf8 app.py   # banner shown, removed about 10 s after the page loads
$env:DAILY_BREW_NOW='2026-11-30T23:59:50+05:30'; .venv\Scripts\python -X utf8 app.py   # banner hidden, appears about 10 s after the page loads
Remove-Item Env:DAILY_BREW_NOW
```

### Rollout and Dubai

**Safe release.** Preview a draft in staging. Check 375 px, both products and the offer transitions in local time and UTC. Monitor broken images, render failures and wrong prices. Disable the promo, or restore the previous build, on failure.

**Dubai.** Select the market first and reuse the brewing knowledge. Load UAE-specific AED prices, shipping rules, offer windows and the time zone, then choose English or Arabic and test the right-to-left layout. Never substitute India-specific facts for missing UAE data.

### With another week

1. **Fix the order-status handoff that failed question 8.** Reword the tracking reply to ask for the order number in the chat and offer the handoff, test it on several phrasings, and measure it as a new version.
2. **Expand independent evaluation.** Write a held-out question set after the code freeze, and add a second grader.
3. **Improve Hinglish and ambiguous intent handling.** Measure false refusals on the held-out set before adding vocabulary.
4. **Test mobile WebGL performance on physical devices,** including low-end Android phones.
5. **Improve the static fallback,** so the page without JavaScript or WebGL is the full page rather than a summary.
6. **Extend localization for Dubai:** AED prices, UAE shipping rules, Gulf time, Arabic and right-to-left layout.
7. **Strengthen privacy safeguards:** close the known redaction gaps, such as lower-case names and spelled-out emails.

### Known limitations

- **Lexical rules.** A missing synonym can cause a false refusal. Some off-topic questions that share one concept word, such as "How do I store my bitcoin?", still reach the model, which must decline.
- **Privacy rules.** Names are caught only after phrases such as "my name is" and only when capitalised. Unusual email disguises can pass. The fail-closed check can block a legitimate address question. The baseline, as the employer's control, sends questions unredacted.
- **Health plus facts.** A health question with a factual part gets only the referral, by the owner's choice ([ADR-047](DECISIONS.md#adr-047--the-owner-approves-referral-only-for-health-plus-a-factual-question)).
- **Storefront.** It depends on JavaScript and WebGL; the no-JS view is a summary, not the full design. It has not been checked on a physical phone, with a screen reader or with text zoom. There is no cart.
- **Chat widget.** The rate limit resets on restart. One AI request at a time means a second visitor can wait up to 30 s. The page's flavour is not passed to the assistant.

Full list: [HANDOFF.md §5](docs/HANDOFF.md#5-known-limitations-and-unresolved-issues).

### Time spent

About 10–12 hours, the owner's estimate. The timestamped AI coding sessions in [ai-logs/](ai-logs/README.md) show about 7.4 hours of active work on the assignment, plus about 1.9 hours on the optional brand film. Planning, the Codex prototype, hand grading and writing are not timestamped.
