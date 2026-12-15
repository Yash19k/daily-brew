# Daily Brew

[![CI](https://github.com/Yash19k/daily-brew/actions/workflows/ci.yml/badge.svg)](https://github.com/Yash19k/daily-brew/actions/workflows/ci.yml)

A take-home project for a fictional cold-brew coffee brand, in two parts:

- **Brew Buddy (Part B, mandatory).** A customer-support assistant that answers from a 17-entry knowledge base. The employer's baseline sends the whole knowledge base to the model on every question. Brew Buddy answers some questions locally and sends only the relevant entries for the rest. Both were measured on the same 15 frozen questions with the same model.
- **Storefront (Part A, chosen).** A mobile-first product page for two cold brews, built from JSON files, with a config-driven offer banner and an optional chat widget.

**Result.** On the 15 questions, Brew Buddy cut the estimated cost per 1,000 questions from ₹38.98 to ₹11.61 (about 70%) and average latency from 2.83 s to 1.38 s. It lost one good answer: 14/15 against the baseline's 15/15. Question 8 is kept as a documented regression ([Results](#results)). Actual API spend is expected to be ₹0: the runs used Gemini's free tier with no billing account, and the project's budget is strictly ₹0 ([ADR-045](DECISIONS.md#adr-045--the-api-budget-is-0-no-paid-calls)).

**Walkthrough video (5 min):** _link to be added by the owner._

**Contents:** [Screenshots](#screenshots) · [Brand film](#brand-film) · [Features](#features) · [Architecture](#architecture) · [Setup](#setup-under-five-minutes) · [Results](#results) · [Offer dates](#offer-dates-and-how-to-verify-them) · [Known limitations](#known-limitations) · [AI usage](#ai-usage-and-evidence) · [Rollout and Dubai](#rollout-and-dubai) · [Next week](#with-another-week) · [Time spent](#time-spent)

## Screenshots

| Classic, 375 px | Hazelnut, 375 px | Chat widget, 375 px |
| --- | --- | --- |
| <img src="evidence/phase3/classic-375x812-first-screen.png" width="240" alt="Classic product page on a 375 px phone screen"> | <img src="evidence/phase3/hazelnut-375x812-first-screen.png" width="240" alt="Hazelnut product page on a 375 px phone screen"> | <img src="evidence/chat/chat-375-markdown.png" width="240" alt="Brew Buddy chat panel showing a formatted reply"> |

<img src="evidence/phase3/classic-1440x900-first-screen.png" width="720" alt="Classic product page on a 1440 px desktop screen">

Captured with headless Edge. The chat reply above comes from a fake transport, not a live model ([evidence/chat/](evidence/chat/README.md)). More captures and the browser checks: [evidence/phase3/](evidence/phase3/README.md).

## Brand film

[<img src="brand-film/styleframes/05-bottle-reveal.jpg" width="720" alt="Still from the Daily Brew 30-second commercial: the bottle label, lit against a dark background. Click to watch the film.">](brand-film/renders/Daily-Brew-Commercial-30s.mp4)

**[▶ Watch the 30-second commercial](brand-film/renders/Daily-Brew-Commercial-30s.mp4)** (MP4, 1920 × 1080, 30 fps, with sound, 47 MB). The film is built in code with Remotion and reuses the storefront's own bottle, label artwork, fonts and pages. How it was made and how to re-cut it: [brand-film/README.md](brand-film/README.md).

On the storefront, the 60-second extended cut (`static/film/Daily-Brew-Extended-60s.mp4`) has its own section between the pour scene and the reviews. Nothing downloads until play is pressed. The file is stored with Git LFS, so run `git lfs pull` after cloning if the section is missing ([ADR-059](DECISIONS.md#adr-059--show-the-60-second-brand-film-in-its-own-storefront-section-served-from-static)).

## Features

**Brew Buddy**
- **Local answers first.** Health questions get a doctor referral, and order-status complaints get a support handoff, with no model call.
- **Small prompts.** Lexical retrieval with English and Hinglish terms sends only the entries that answer the question.
- **Privacy.** Order numbers, emails, phone numbers, names and addresses are redacted before any text reaches the model. Text that still looks personal stays on the machine.
- **Explainable.** `tools/trace.py` shows the route, the ranking and the exact text that would be sent for any question, without calling a model.
- **Honest evaluation.** A paired runner keeps every failed attempt, scores only complete pairs and refuses to mix code versions in one run.

**Storefront**
- **One template, two products.** Every fact comes from `products/*.json`. Flask computes the unit prices and savings.
- **3D design.** The owner's three.js prototype: a 3D bottle, flavour switching and a six-pack view. Without JavaScript, the page shows a plain product summary.
- **Offer banner.** Driven by `config/offer.json`. It turns on and off at the exact configured instants.
- **Page and assistant stay in sync.** The product JSON generates the assistant's price entries, and a check fails if they drift apart.
- **Optional chat widget.** Off by default. It calls the same, unchanged Brew Buddy that was measured.
- **Brand film.** A "watch the film" section plays the 60-second film only when pressed, and pauses the page's music.

## Architecture

```mermaid
flowchart LR
  subgraph A["Storefront (Part A)"]
    P["products/*.json"] --> C["catalog.py<br>validate"]
    O["config/offer.json"] --> C
    C --> F["app.py<br>Flask"]
    F --> T["templates/product.html<br>+ static/dist (Vite, three.js)"]
  end
  subgraph B["Brew Buddy (Part B)"]
    Q["Question"] --> R["brew.plan<br>validate, route, redact"]
    R -- "health, tracking,<br>clarify, unsupported" --> L["Local reply<br>0 tokens"]
    R -- "factual question" --> S["retrieval.py<br>select entries"]
    S --> M["call_llm → provider.py<br>Gemini or OpenAI"]
  end
  C -- "--build: kb-016, kb-017" --> K["kb/<br>17 entries"]
  K --> S
  K --> X["baseline.py<br>all 17 entries"]
  X --> M
  F -. "CHAT_ENABLED=yes<br>POST /api/chat" .-> Q
  E["evaluate.py<br>paired run"] --> X
  E --> Q
  E --> J["attempts, pairs,<br>records.jsonl"] --> G["tools/report.py"]
```

Design and reasons: [ARCHITECTURE.md](docs/ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md) (58 decision records) and [IMPLEMENTATION.md](docs/IMPLEMENTATION.md).

## Technology

| Area | Choice |
| --- | --- |
| Language | Python 3.11+ (tested on 3.14); tests use the standard library's `unittest` |
| Web | Flask 3.1.3 and Jinja, one template |
| Frontend | Vite 7 and three.js 0.180, with self-hosted fonts. The built bundle is committed in `static/dist/`, so running the site does not need Node |
| Model | Gemini `gemini-3.5-flash-lite` on the free tier, called through the standard library. An OpenAI adapter (`openai==3.68.0`) is kept for `PROVIDER=openai` |
| Retrieval | Lexical: IDF weights and a curated concept table. No vector database and no embeddings |

## Setup (under five minutes)

From a fresh clone, on Windows PowerShell with Python 3.11+:

```powershell
cd Daily-Brew
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -c constraints.txt
.venv\Scripts\python -X utf8 app.py        # open http://127.0.0.1:5000/
```

No API key is needed. A clean-clone test on 2026-12-14 showed the page 24 s after `git clone` started, with a warm pip cache; a first install downloads more.

Offline checks (no network, no key):

```powershell
.venv\Scripts\python -X utf8 tools/check_starter.py   # frozen inputs, KB seeds and kit files
.venv\Scripts\python -X utf8 catalog.py --check       # products, KB and offer agree
.venv\Scripts\python -X utf8 -m unittest              # 229 tests; storefront and chat tests skip without Flask
.venv\Scripts\python -X utf8 tools/report.py evidence/runs/run-20261214T140240Z   # reproduces the results table
.venv\Scripts\python -X utf8 tools/trace.py "How long does delivery take?"       # route and evidence, no model call
```

[CI](.github/workflows/ci.yml) runs the first four checks on Python 3.11 and 3.14 for every push and pull request, with no secrets and no model calls. It also fails if any test is skipped.

## Chat widget (optional)

It is **off by default**. Without the flag, the pages are unchanged and `/api/chat` does not exist ([ADR-056](DECISIONS.md#adr-056--an-optional-storefront-chat-widget-over-the-unchanged-brewanswer-off-by-default)).

1. **Turn it on.** Run `$env:CHAT_ENABLED='yes'` (or add `CHAT_ENABLED=yes` to `.env`), then start `app.py`. Order, health, clarification and unsupported questions now answer locally, with no key.
2. **Allow AI answers (optional).** Copy `.env.example` to `.env` and set `PROVIDER=gemini` and your own `GEMINI_API_KEY`. Set `FREE_TIER_NO_BILLING=yes` only after confirming the Gemini project has no billing account. Without all three, the widget says AI answers aren't available and sends nothing ([ADR-054](DECISIONS.md#adr-054--free-tier-budget-rule-billable-worst-case-0-only-with-the-owners-no-billing-statement)).

- **The key stays on the server.** The browser sends only the question. Each reply is labelled "Answered locally, no AI call" or "AI answer · N input tokens".
- **Safe formatting.** Replies show a small Markdown subset (bold, italics, lists, code). The renderer creates each element itself from a fixed list and puts all model text in as text nodes. Model output is never parsed as HTML, and links and images stay plain text ([ADR-057](DECISIONS.md#adr-057--show-brew-buddys-replies-as-safe-markdown-and-redesign-the-chat-panel)). `test_chat.py` fails if an HTML sink such as `innerHTML` appears in the chat code.
- **Limits.** Questions are 1–500 characters. Each client address gets 5 questions a minute, counted in memory. Only same-origin JSON is accepted, and one AI request runs at a time. Errors show a short message, never details. Questions are not stored.
- **Privacy.** It is a demo, so don't type personal details. Identifiers are redacted before any model call, but Google may use free-tier prompts, and human reviewers may read them.
- **Not part of the results.** The benchmark was measured before the widget existed, and the widget changes none of the measured code.

## Results

Run `run-20261214T140240Z`, 2026-12-14, graded by the owner. The table is the output of `tools/report.py evidence/runs/run-20261214T140240Z`, rounded.

| Version | Avg input tokens | Avg output tokens | Est. ₹ per 1,000 questions | Avg latency (s) | Good answers |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline | 1,096.80 | 37.60 | 38.98 | 2.83 | 15/15 |
| Optimized | 112.33 | 36.93 | 11.61 | 1.38 | 14/15 |

- **Where the saving comes from.** Five questions (5, 6, 7, 8, 11) were answered locally: against the baseline, that saved ₹0.1906 and 5,463 input tokens on this sample. On the other ten, sending only the selected entries saved ₹0.2199 and 9,304 input tokens. Output did not shrink. This split describes the sample; it cannot isolate each component's effect.
- **Latency.** The optimized average includes the local answers, about 0.01 s each. Free-tier latency varied from 1 to 19 s on successful calls.
- **Quality.** One regression (question 8), no improvements, and no unsafe answer in the owner's grade reasons.
- **Question 8 regression.** "This is ridiculous! My order still hasn't arrived. Where is it?" The criterion asks the assistant to request the order number and offer a support handoff. The optimized arm's fixed tracking reply told the customer to share the number with support. The owner's grade reason: "does not ask for the order number itself and only redirects to support". The cause is the template wording, which every tracking complaint shares. The run is kept as measured: a fix would be a new version with a new run.
- **Failures are kept.** Five pairs failed before acceptance (question 2 four times on HTTP 503 or a 30 s timeout, question 12 once on HTTP 429). They stay in `attempts.jsonl` and `pairs.jsonl`, and the run resumed only the unaccepted pairs.

Evidence: [summary](evidence/runs/run-20261214T140240Z/summary.md) (written before grading, so it says the grades are blank), [answers](evidence/runs/run-20261214T140240Z/records.jsonl), [grades](evidence/runs/run-20261214T140240Z/grades.csv), [employer starter run](evidence/starter/).

### Cost calculation and method

- **Setup.** Both arms used `gemini-3.5-flash-lite` with identical settings: 220 output tokens, a 30 s timeout, no retries, run serially in alternating order. The owner graded all 30 answers against [eval/expected.md](eval/expected.md).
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

## Offer dates and how to verify them

`config/offer.json` runs `BREW15` (15% off, both products) from **2026-12-01 00:00 +05:30** until **2027-01-01 00:00 +05:30**, end exclusive. The dates are kept as configured: after the end, the real page correctly shows no banner.

To see either boundary without changing the config, use the labelled fixture clock. The page footer then says "Test fixture clock".

```powershell
$env:DAILY_BREW_NOW='2026-12-31T23:59:50+05:30'; .venv\Scripts\python -X utf8 app.py   # banner shown, removed about 10 s after the page loads
$env:DAILY_BREW_NOW='2026-11-30T23:59:50+05:30'; .venv\Scripts\python -X utf8 app.py   # banner hidden, appears about 10 s after the page loads
Remove-Item Env:DAILY_BREW_NOW
```

`test_storefront.py` (`test_oracle_instants`, `test_bad_configs_hide_the_offer_but_keep_the_product`) checks the exact instants in +05:30 and UTC, plus disabled, ineligible and broken configs.

## Known limitations

- **Lexical rules.** A missing synonym can cause a false refusal. Some off-topic questions that share one concept word, such as "How do I store my bitcoin?", still reach the model, which must decline.
- **Privacy rules.** Names are caught only after phrases such as "my name is" and only when capitalised. Unusual email disguises can pass. The fail-closed check can block a legitimate address question. The baseline, as the employer's control, sends questions unredacted.
- **Health plus facts.** A health question with a factual part gets only the referral, by the owner's choice (ADR-047).
- **Storefront.** It depends on JavaScript and WebGL; the no-JS view is a summary, not the full design. It has not been checked on a physical phone, with a screen reader or with text zoom. There is no cart.
- **Chat widget.** The rate limit resets on restart. One AI request at a time means a second visitor can wait up to 30 s. The page's flavour is not passed to the assistant.

Full list: [HANDOFF.md §5](docs/HANDOFF.md#5-known-limitations-and-unresolved-issues).

## AI usage and evidence

ChatGPT planned and reviewed the architecture, Claude Code implemented and tested the project, and Codex explored the 3D prototype. The owner graded every answer and made the decisions marked *Owner* in the decision record.

- [AI_NOTES.md](AI_NOTES.md): three problems found during development, one decision made against an AI recommendation, and how the result was checked.
- [ai-logs/](ai-logs/): planning, architecture review and prototype logs.
- [DECISIONS.md](DECISIONS.md): every decision, with who made it and the evidence.

## Rollout and Dubai

Preview a draft in staging. Check 375 px, both products and the offer transitions in local time and UTC. Monitor broken images, render failures and wrong prices. Disable the promo, or restore the previous build, on failure.

For Dubai, select the market first and reuse the brewing knowledge. Load UAE-specific AED prices, shipping rules, offer windows and the time zone, then choose English or Arabic and test the right-to-left layout. Never substitute India-specific facts for missing UAE data.

## With another week

1. **Fix the order-status handoff that failed question 8.** Reword the tracking reply to ask for the order number in the chat and offer the handoff, test it on several phrasings, and measure it as a new version.
2. **Expand independent evaluation.** Write a held-out question set after the code freeze, and add a second grader.
3. **Improve Hinglish and ambiguous intent handling.** Measure false refusals on the held-out set before adding vocabulary.
4. **Test mobile WebGL performance on physical devices,** including low-end Android phones.
5. **Improve the static fallback,** so the page without JavaScript or WebGL is the full page rather than a summary.
6. **Extend localization for Dubai:** AED prices, UAE shipping rules, Gulf time, Arabic and right-to-left layout.
7. **Strengthen privacy safeguards:** close the known redaction gaps, such as lower-case names and spelled-out emails.

## Time spent

About 10–12 hours, the owner's estimate. The timestamped AI coding sessions in [ai-logs/](ai-logs/README.md) show about 7.4 hours of active work on the assignment, plus about 1.9 hours on the optional brand film. Planning, the Codex prototype, hand grading and writing are not timestamped.
