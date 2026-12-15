# Session handoff — Daily Brew, updated 2026-12-15

First written at the end of the Phase 2 closeout session, and updated at each checkpoint since, so that a fresh Claude Code session can continue without the earlier conversation. Last updated after adding CI on 2026-12-15 (ADR-061). Facts here were checked against the repository on that date. When this file and the code disagree, trust the code and the tests, then fix this file.

## 0. Read this first, in this order

1. [CLAUDE.md](../CLAUDE.md): the binding project rules, including Git and the decision record.
2. This file.
3. [DECISIONS.md](../DECISIONS.md): the index, "Open decisions needing the owner", and every entry from ADR-038 on.
4. [docs/ARCHITECTURE.md](ARCHITECTURE.md) §01 (acceptance table), §03 (mobile shopping) and §04 (data and time).
5. [docs/PHASE5.md](PHASE5.md) (evidence status and what is left for the owner) and [docs/IMPLEMENTATION.md](IMPLEMENTATION.md) (implementation details).
6. Run the checks in §9 before changing anything.

## 1. Where the project stands

| Phase | State | Owner checkpoint |
| --- | --- | --- |
| 1. Provider and baseline | Built and tested offline. `baseline.call_llm` → [provider.py](../provider.py): OpenAI Responses API, or Gemini `generateContent` when `PROVIDER=gemini` (ADR-053). | Approved |
| 2. Brew Buddy (Part B) | Built offline, then the closeout corrections below. Measured in Phase 4. | Approved for offline implementation. The closeout corrections were done in this session and have not been reviewed by the owner yet. |
| 3. Storefront (Part A) | **Built offline (2026-12-14).** Flask + one Jinja template serving the owner's 3D prototype design (ADR-052), driven by the validated JSON and offer config. | Pending: the owner's Phase 3 review. |
| 4. Freeze and measure | **Done (2026-12-14).** Gemini Flash-Lite on the free tier (ADR-053, ADR-054). Starter and paired runs complete; run-20261214T140240Z graded by the owner and published in `evidence/`. | Graded by the owner. The owner kept the run unchanged, with Q8 as a documented regression (ADR-058). |
| 5. Evidence and video | **Done except the owner's items (2026-12-15).** Published evidence, README table and method, traces, audit, video outline, AI_NOTES.md (written by the owner) and the final documentation pass (ADR-058). | Open: session logs, video, time spent, reviews, held-out set ([PHASE5.md](PHASE5.md)). |
| Optional chat widget | **Built offline (2026-12-14, ADR-056, ADR-057) and merged to `main` at the owner's request (2026-12-15).** Off unless `CHAT_ENABLED=yes`; `POST /api/chat` calls the unchanged `brew.answer`. Replies show safe Markdown, and the panel was redesigned at the owner's request. The AI sent no live request. | Settled: the owner kept the widget and its free-tier safeguards, and the renderer was checked against the owner's "safe DOM construction and text nodes" wording (ADR-058). |
| Brand film section | **Built offline (2026-12-15, ADR-059)** at the owner's request ("yes add the watch the film section"). `<section id="film">` between pour and reviews, play-on-press, playing the 60-second cut the owner moved to `static/film/` (137 MB, stored with Git LFS). `brand-film/` and the session logs were pushed at the owner's request. | Owner approved the section, chose the 60-second cut and asked for everything to be pushed. |

On 2026-12-14 the AI sent one free-tier smoke request at the owner's explicit request ("run the smoke test", after the owner set FREE_TIER_NO_BILLING=yes; ADR-055). It completed: model gemini-3.5-flash-lite, 1,089 input and 46 output tokens, 0 thinking tokens. The raw file stays in the ignored results/ folder. Live runs on 2026-12-14, sent by the AI at the owner's request, with unchanged settings:
- **Starter baseline.** Three attempts failed on 30 s read timeouts; their traces are in the ignored `results/starter-failed-attempt{1,2,3}-calls.txt`. The fourth completed all 15 requests and is archived in `results/starter-20261214T140916Z/`.
- **Paired run.** The paired run `run-20261214T140240Z` is **complete: 15/15 pairs accepted, inputs unchanged, no truncated answers**.
  - Five pairs failed before acceptance and are kept: question 2 four times, with HTTP 503 or a timeout while Gemini was slow, and question 12 once, with HTTP 429 (rate limit). The owner then supplied a new key and the run was resumed.
  - Two extra diagnostic requests and one probe pair were sent outside the run; they are not scored.

**Graded by the owner.** Baseline 15/15, optimized 14/15. Question 8 regressed: the local tracking template does not ask for the order number itself. At list price that is ₹38.98 against ₹11.61 per 1,000 questions. The run and the starter are published in `evidence/`, and the README table is filled from `tools/report.py`. The Phase 5 status is in docs/PHASE5.md. The owner's held-out question set does not exist yet: the owner writes it after the code freeze, and an agent must never write it.

### Chat widget (ADR-056, ADR-057)

The owner asked for a storefront chat widget over `brew.answer(question)`, unchanged, on a new branch, with no merge until the owner approves. After trying it live, the owner asked for Markdown replies (raw `**` showed instead of bold) and a better panel: that is ADR-057.
- **What changed.** `app.py`, `templates/product.html`, `frontend/src/chat.js`, `chat-markdown.js` (the safe Markdown renderer) and `chat.css`, `frontend/vite.config.js` (a second entry) and the rebuilt `static/dist/`, which adds `chat.js` and `chat.css` and a new `build-stamp.json`. Also `test_chat.py`, `evidence/chat/` and the docs.
- **What did not change.** The measured code (`brew.py`, `routing.py`, `retrieval.py`, `baseline.py`, `provider.py`, `catalog.py`, `evaluate.py`, `kb/`, `eval/`).
- **Flag off.** The pages, `app.js`, `app.css` and every lazy chunk are byte-identical to `main`, and `/api/chat` is a 404.
- **Model routes.** They run only under the ADR-054 free-tier rule (`PROVIDER=gemini` plus the owner's `FREE_TIER_NO_BILLING=yes`). The AI added this check for ADR-045; the owner kept it on 2026-12-15 (ADR-058).
- **Markdown and the "textContent" rule.** The owner's rule was "Render all replies with textContent, never innerHTML". The renderer never uses `innerHTML` and puts all text in as text nodes, but it does create `strong`, `ul` and similar elements. On 2026-12-15 the owner stated the rule as "safe DOM construction and text nodes for untrusted content", and the AI checked the renderer against it (ADR-058).
- **Verification.** Tested offline with the network guard and the fake Gemini transport. Browser checks used a launcher that never read `.env` and blocked every non-loopback connection.
- **Commits.** Built on `feature/chat-widget` (77e1be5, 2fbb1f1). The owner had it fast-forwarded into `main` and pushed on 2026-12-15 ("push it to main").

### Phase 2 closeout (this session)

Owner decisions, recorded in DECISIONS.md:
- the wider health list is approved (ADR-046);
- health plus a factual question gets the referral only, with the trade-off documented (ADR-047);
- kb-013 is no longer sent with ordinary delivery-time questions; a delivery-time question gets it only when an address change is asked (ADR-038);
- the budget is ₹0 (ADR-045).

Corrections, each with regression tests that fail on the pre-closeout code:
- coupon expiry and validity questions now read as "is the offer current" (ADR-039);
- unclear strength comparisons ask "caffeine or flavour?" (ADR-040);
- freezing questions get the uncertainty reply (ADR-041);
- redaction now covers disguised emails (including "at the rate"), spaced identifiers, capitalised names in introductions and sign-offs, and addresses followed by a question. A fail-closed check keeps text with leftover personal details (handles, an @ sign that is not a price, spelled-out digits, street addresses) on this machine (ADR-042);
- the evaluator's ledgers now separate successful requests from accepted pairs (ADR-044).

Closeout commits on `main`, all pushed: `4b9712c` (routing, retrieval and redaction; ADR-038–043), `fe5ee87` (evaluator ledgers; ADR-044), `69716b8` (₹0 budget and owner decisions; ADR-045–047), `d63b94b` (free-provider research; ADR-048), and the commit that adds this file (ADR-049).

Two independent subagents reviewed the corrections, one for privacy and one for correctness. Every important finding they reported was reproduced and either fixed with a regression test or listed in §5. Before and after traces, including 16 probes from those reviews, are in [evidence/phase2-closeout-trace.txt](../evidence/phase2-closeout-trace.txt). Free-provider research for Phase 4 is in [docs/PHASE4-PROVIDER.md](PHASE4-PROVIDER.md).

## 2. Rules a new session must not break

- **₹0 API budget** (ADR-045). Make no paid API call. Activate no billing, buy no credits, and add no automatic paid fallback. `.env.example` sets `BUDGET_INR=0`, so `tools/smoke.py --live` and `evaluate.py --live` refuse. `baseline.py` has no guard of its own: never run it with a paid key. Agents never run live commands at all; only the owner does.
- **Frozen evaluation.** Never edit `eval/questions.txt`, `eval/expected.md`, `eval/grades.csv`, `kb/kb-001`–`kb-005`, or `baseline.py` beyond `call_llm`. `tools/check_starter.py` enforces this. Production code never reads `eval/` and never matches evaluation wording, IDs or expected answers.
- **No fabrication.** No invented results, grades, prices, logs, transcripts, reviews presented as real, or owner reasoning. Fill no grades. Generate no held-out set. Label development cases as development cases.
- **Scope.** Parts B and A only. No Part C, checkout, cart, authentication, dashboards, vector database, LLM judge, agent framework or deployment. No chat on the storefront by default (ARCHITECTURE §02, §09): the optional widget (ADR-056, ADR-057) stays off unless `CHAT_ENABLED=yes`, and must never change the measured code.
- **Privacy.** Do not read `.env`, `private-logs/`, `results/` or `raw-runs/`. Personal identifiers never reach a provider.
- **Decision record.** Add or update a DECISIONS.md entry in the same commit as any decision-making change (CLAUDE.md, "Decision record"). IDs are permanent. Supersede, never rewrite. Attribute honestly: Owner, AI, Joint or Unconfirmed. The next free ID is **ADR-059**.
- **No line-count refactors** and **no growing the vocabulary table** to chase misses (ADR-043).

## 3. Requirements: completed and pending

From ARCHITECTURE §01. "Offline" means verified by tests without any model call.

| ID | Requirement | State | Evidence or gap |
| --- | --- | --- | --- |
| B1 | Five original facts plus 12 additions; the employer baseline runs | Done | `check_starter.py` locks the seeds. Starter run published: `evidence/starter/starter-20261214T140916Z/`. |
| B2 | 15 frozen questions, one criterion each | Done | `eval/` is intact and hash-locked. |
| B3 | A lower-cost strategy | Done | `brew.py`: local routes plus selected evidence. Measured: ₹38.98 → ₹11.61 per 1,000 questions at list price, 15/15 → 14/15 good answers. |
| B4 | Same questions, 30 personal verdicts, honest metrics | Done | `evaluate.py`, `tools/report.py`. Done: run-20261214T140240Z, 30 owner grades, the README table. |
| A1 | Two JSON files, one layout | Done offline | `products/*.json` → `catalog.products()` → `app.py` → `templates/product.html` → `frontend/src/` (built to `static/dist/`). |
| A2 | Classic: 200 ml × 6, ₹540, MRP ₹600, three benefits, ingredients, serving, four FAQs, reviews | Done offline | `catalog.py` and `test_storefront.py`; screenshots in `evidence/phase3/`. |
| A3 | Config-controlled offer with automatic start and expiry | Done offline | Server state plus a clamped client timer (ADR-051); both transitions checked in headless Edge with the fixture clock. |
| S1 | Repo, session logs, AI notes, README, recording | Partly done | The repo is public. The README is final except the owner's time spent. `AI_NOTES.md` is written by the owner. `ai-logs/` has only planning, review and prototype logs: the Claude Code session export is the owner's. The recording is not made. |

## 4. Architecture in one page

- **Baseline (control)**: `baseline.answer` sends all 17 KB entries and the question through `call_llm` → `provider.complete`. It must stay unchanged (ADR-005).
- **Optimized arm**: `brew.answer` = `brew.plan` (offline) + at most one model call through the same `call_llm`. `plan`'s order:
  1. Validate 1–500 characters.
  2. Health (referral only; ADR-011, ADR-046, ADR-047).
  3. Order tracking (a local handoff; factual clauses still go on).
  4. Redaction (ADR-028, ADR-042).
  5. Lexical retrieval (IDF plus answer-type signals plus evidence rules; ADR-009, ADR-025, ADR-026, ADR-038, ADR-039).
  6. Clarifications for product, strength (ADR-040) and leftover personal details (ADR-042).
  7. Send the selected raw entries with the baseline prompt.

  Local routes: `health`, `tracking`, `health_tracking`, `clarify`, `unsupported`.
- **Evaluator**: `evaluate.py` runs the arms serially, alternates their order, and warms up first. It writes three ledgers (ADR-044): `attempts.jsonl` holds every request; `pairs.jsonl` holds pair outcomes; `records.jsonl` holds only accepted pairs, which feed `tools/report.py`. Resume refuses changed code or inputs. `tools/publish_run.py` copies only reviewed, graded runs into `evidence/`.
- **Storefront (built, Phase 3)**: Flask/Jinja, one template, the owner's 3D prototype built by Vite into `static/dist/` (ADR-052), data from `catalog.products()`, offer from `config/offer.json` (ADR-003, ADR-007, ADR-008).
- **CI**: `.github/workflows/ci.yml` runs the checks of §9 and the benchmark check on Python 3.11 and 3.14, without media or secrets (ADR-061).
- **Tests**: `tests/` (ADR-060). Run `python -X utf8 -m unittest` from the root; one file with `-m unittest tests.test_x`.
- **Tracing**: `python -X utf8 tools/trace.py "question"` shows the route, evidence, ranking and the exact `sent=` text. No model is called.

## 5. Known limitations and unresolved issues

Retrieval and routing. All of these are development cases; none is held-out evidence.
- "Can you deliver to Dubai?" and "Do you deliver on Sundays?" still go to the model with kb-004 and kb-013, neither of which answers them. The model must decline. kb-013 is excluded only on delivery-time questions (ADR-038).
- An off-topic question sharing one concept word can still reach the model, for example "How do I store my bitcoin?".
- "When does the cold brew discount expire?" reads as freshness (kb-001 only), because naming a product type turns the offer rule off (ADR-039). "Is the coupon still valid if my cold brew is stale?" sends only the coupon entry.
- "Which is cheaper, Classic or Hazelnut?" is `unsupported`. This was already the case before the closeout.
- "Is your cold brew strong?" (no comparison) is not clarified (ADR-040).
- Health plus a factual question leaves the factual part unanswered, by design (ADR-047).
- The concept table is the evidence vocabulary, so a missing synonym can cause a false refusal. Count those on the owner's held-out set.

Privacy (ADR-042):
- Names are caught only after "my name is", "I'm", "this is", "myself" or "main", or in a closing "thanks, Name", and only when capitalised. Lower-case names and other phrasings pass.
- Unusual email disguises without a domain ending or webmail name can pass.
- Spaced phone fragments are tagged `[order number]`.
- The fail-closed check can block a legitimate question, for example "Deliver to Flat 302" or "Can you deliver to 42 Park Street, Kolkata?". The owner chose that side: "If personal information cannot be confidently removed, avoid sending it externally."
- Addresses without a number, a street word or "I live in" pass. City names are kept on purpose.
- The baseline arm sends questions unredacted. It is the employer's control.

Measurement:
- One run, 15 known questions, one grader (README, "Limits of this sample"). No held-out set exists yet; the owner writes it.
- Question 8 regressed and is kept as measured (ADR-058). A fix is a new version with a new run (docs/PHASE5.md).
- The OpenAI model default `gpt-5.4-nano` is deprecated and shuts down on 2027-04-01 (docs/SOURCES.md).

Owner-only items (DECISIONS.md "Open decisions needing the owner"):
- a review of the AI-drafted KB entries kb-006–kb-015;
- the held-out set;
- the 4:45 video;
- the Phase 2 closeout and Phase 3 reviews;
- the submission (docs/SUBMISSION.md).

Environment: Flask 3.1.3 is installed in `.venv` (`requirements.txt`, `constraints.txt`). Node is installed. `frontend/node_modules` is local and ignored. Edge and Chrome are installed, so headless screenshots work, and DevTools-protocol mobile emulation renders the 3D bottle at 375 px (see `evidence/phase3/README.md`).

Storefront limitations (ADR-052): without JavaScript the page shows a styled `<noscript>` product summary instead of the 3D design; nothing has been checked on a physical phone or with a screen reader; the quantity stepper totals packs but there is no cart. Changing `frontend/` needs `npm run build` and a commit of `static/dist/`; `test_storefront.py` fails on a stale bundle (build fingerprint in `static/dist/build-stamp.json`). Browser checks are listed in `evidence/phase3/README.md`.

Chat widget limitations (ADR-056, ADR-057):
- **Rate limit.** Kept in memory per process and reset on restart. Many client addresses could still use up the free daily quota.
- **One at a time.** One AI request runs at a time, so a second visitor waits up to the 30 s timeout.
- **No page context.** The page's flavour is not passed, because `brew.answer` is unchanged; "How much is it?" asks which product.
- **Privacy.** Free-tier prompts may be read by Google's reviewers, so it is a labelled demo.
- **`.env` read at start-up.** `create_app` reads `.env` for `CHAT_ENABLED`, so the unchanged `test_storefront.py` reads that one setting.
- **Markdown subset.** Only paragraphs, lists, `#` headings (as bold lines), bold, italics and inline code are rendered. Tables, nested lists, links and images stay as plain text. The renderer has no unit test of its own, because the project has no JavaScript test runner. It is checked in the browser and by the source scan in `test_chat.py`.
- **Not observed by the AI.** A live Gemini answer through the widget (the owner tried one, which led to ADR-057), a physical phone, screen readers, and Firefox or Safari.

Checks and screenshots are in `evidence/chat/README.md`.

Brand film limitations (ADR-059): the page streams the 137 MB master render, because no ffmpeg was available to make a smaller web copy, and that file is over GitHub's 100 MB per-file limit, so it is stored with Git LFS (a copy without LFS objects hides the section); the section needs `static/film/Daily-Brew-Extended-60s.mp4`, and `brand-film/scripts/finish.sh` re-renders it into `renders/`; checked only in headless Edge, not on a physical phone, Firefox or Safari.

## 6. Installed skills and how to use them

| Skill | Where | Use |
| --- | --- | --- |
| `/brew-plan`, `/brew-eval`, `/brew-ui`, `/brew-audit` | `.claude/skills/brew-*/` (tracked) | Review checklists. `disable-model-invocation: true`, so only the owner runs them as commands. Agents read the SKILL.md text and use it as a reviewer brief. Each now also checks DECISIONS.md. |
| karpathy-guidelines | `.claude/skills/karpathy-guidelines/` (local, untracked) | Small, verifiable changes; state assumptions; turn requirements into checks. It shaped Phases 1–2 and the closeout. |
| frontend-design | `.claude/skills/frontend-design/` (local, untracked) | Phase 3: one distinctive art direction before the first layout pass. Not used yet. |
| ui-ux-pro-max | `.claude/skills/ui-ux-pro-max/` (local, untracked, 4 MB) | Phase 3 lookups, e.g. `python -I -X utf8 .claude/skills/ui-ux-pro-max/scripts/search.py "touch target size mobile" --domain ux`. Not used yet. |

**Never stage** the three third-party folders. Publishing them is the owner's call, and the repository is public with no history rewrites (ADR-024; [docs/SKILLS.md](SKILLS.md)).

## 7. Git workflow and commit preferences

- Remote `origin` is https://github.com/Yash19k/daily-brew.git, branch `main`, **public**. Never force-push, amend, rebase published history or backdate.
- The author is the owner's local git identity. Never change any git config, global or local.
- **No AI attribution anywhere**: no `Co-Authored-By`, no "Generated with", no session links in commits or PRs. `.claude/settings.json` turns attribution off. Check every message before committing.
- Use Conventional Commits (`feat`, `fix`, `test`, `docs`, `chore`, `refactor`) for small, reviewable milestones, with the DECISIONS.md entry in the same commit. Stage files **by path**, never `git add -A` or `commit -a`, because other sessions may share the tree. Check `git status` and the staged diff, and scan for secrets and personal data, before every commit.
- Push after each commit. Without a credential-manager prompt, use the gh helper for that command only: `GIT_TERMINAL_PROMPT=0 git -c credential.helper= -c 'credential.helper=!gh auth git-credential' push origin main`.
- `.gitattributes` pins LF; Git for Windows has `core.autocrlf=true`. Only the lead agent commits. Subagents never run git write commands.
- Another local Claude session may be working in the same checkout. Check `git status` for files you did not touch, and coordinate before staging.

## 8. The ₹0 requirement in practice

- Paid execution stays disabled. An agent never sets keys, rates or budget, and never runs `--live`, `baseline.py`, `tools/smoke.py --live` or `evaluate.py --live`.
- Phase 4 uses Gemini's free tier ([docs/PHASE4-PROVIDER.md](PHASE4-PROVIDER.md), ADR-053), with the adapter beside the unchanged OpenAI one. Both arms use the same provider, model and settings.
- `BUDGET_INR` stays 0. Only `PROVIDER=gemini` plus the owner's own `FREE_TIER_NO_BILLING=yes`, set after checking Cloud Billing on the day, makes the billable worst case 0 (ADR-054). An agent never sets it.
- Report two numbers, never combined: **actual expenditure** (expected ₹0, confirmed from the provider's usage and billing pages) and the **theoretical published-price cost** (measured tokens × list price × a dated FX rate).
- Free-tier data may be used by the provider. Send only the fictional KB and questions, never real customer data.

## 9. Verification commands and expected results

From `Daily-Brew/` with Python 3.11+. No dependencies are needed.

```powershell
python -X utf8 tools/check_starter.py   # PASS: protected baseline functions and prompt, 5 seeds, 17 KB files, ...
python -X utf8 catalog.py --check       # OK: 2 products, 17 KB files, valid offer configuration. ...
python -X utf8 -m unittest              # 229 tests, OK with Flask (.venv); 31 storefront and chat tests skip without it
python -X utf8 tools/trace.py           # frozen 15: only Q10 differs from evidence/phase2-trace-after.txt (kb-013 excluded)
python -X utf8 evaluate.py              # preflight only: hashes, KB, provider, billable worst case; sends and writes nothing
```

## 10. Phase 3 instructions (completed; kept for the record)

The owner approved Phase 3 in the closeout message. Proceed without another routine confirmation, and **stop at the Phase 3 checkpoint, before Phase 4**.

### The owner's Phase 3 instructions, as given

> Use all installed relevant skills: Karpathy-inspired engineering guidelines, Anthropic Frontend Design, UI/UX Pro Max, brew-plan, brew-ui, brew-eval, brew-audit. Use as many specialized development subagents as beneficial, including independent design and accessibility reviewers.
>
> Build a distinctive, premium, mobile-first coffee storefront with an original visual identity. Design direction: premium contemporary specialty coffee brand; editorial typography and deliberate whitespace; strong product photography or original artwork; distinct flavour-specific visual identities; professional responsive layouts; subtle, purposeful micro-interactions; excellent mobile usability; avoid generic AI-generated website aesthetics, excessive gradients and unnecessary cards.
>
> Mandatory functional requirements: one reusable product template; two independent JSON-driven products; correct Classic product details and pricing; three benefits, ingredients, serving instructions, four FAQs and reviews; config-driven promotional banner; automatic activation and expiry; accurate unit pricing and savings; accessible keyboard navigation; correct rendering at 375 px; product-to-KB consistency verification. Do not add fake checkout, authentication, Part C, unnecessary dashboards or unrequested functionality.
>
> Visual verification: actually launch the website locally and inspect it in a browser. Capture screenshots of both products at 375px mobile, 768px tablet, 1440px desktop. Review the screenshots independently, identify visual weaknesses, improve them and recheck. Verify functionality, responsiveness, accessibility, image quality, overflow and offer behaviour. Continue incremental commits and pushes according to our established Git workflow.
>
> At the Phase 3 checkpoint, provide the local URL, screenshots, design decisions, tests, review findings, remaining limitations and Git history. Stop before Phase 4 for my review.

### Constraints from the repository

- **ARCHITECTURE §03.** Palette `#FAF6EC`, `#271910`, `#96391D`. Shallow campaign strip, compact wordmark, two real flavour links, a stable illustration and a price block. At 375 × 667, flavour, quantity and price should be visible without scrolling if possible (335 px of content at 20 px padding). The pack price is prominent, the MRP struck through, the unit price secondary. Classic shows ₹90 per bottle and ₹60 saved; Hazelnut ₹99 and ₹66 saved, before any coupon. Use a real "How to serve" anchor and native `details`/`summary` FAQs. Label the sample reviews as such (`reviews_label`). Controls are at least 44 px with visible focus and no sideways scroll. Test at 320, 375, 768 and 1440 px and with text zoom.
- **ARCHITECTURE §02, §04.** `GET /products/<slug>` from validated `catalog.products()`, `/` → Classic, 404 on unknown slugs. Escape all text: Jinja autoescape, no `|safe` on data. Offer rule: `enabled AND eligible AND start <= now < end`. Missing or malformed config hides the offer, logs a warning and leaves the products available. Render an initially hidden banner for an eligible campaign before its start. Use the server's time plus a monotonic client timer, cap long timeouts, and recheck on `visibilitychange`. Never change live dates to stage a demo; use a labelled fixture.
- **CONTENT.md.** Original local SVG bottle-and-pack artwork: a consistent silhouette, separate flavour labels, no hotlinks or brand marks. Alt text must match the artwork. `products/*.json` already point at `/static/classic.svg` and `/static/hazelnut.svg`. Follow the offer test oracle exactly: the hide and show instants at +05:30, a UTC equivalent, ineligible and disabled cases, missing dates, an invalid order, and a tab crossing expiry.
- **01-PHASES "Phase 3 | A".** Include the temporary price-mutation test covering the rendered page and kb-017 (e.g. Hazelnut ₹594 → ₹600 in a temporary copy: `--check` must fail before `--build`; after it, only Hazelnut changes in HTML and KB). Mark anything unobserved.

### Suggested order

Each step is small and tested; commit and push after each one, with its ADR from ADR-050 on.

1. **Plan.** Read `.claude/skills/brew-plan/SKILL.md` and apply it as a checklist: requirement IDs A1–A3, the most likely failure, the test. Invoke the karpathy-guidelines and frontend-design skills. Query ui-ux-pro-max for mobile commerce, typography and touch targets. Record the art direction as an ADR (Frontend and UI/UX category) before building.
2. **Dependency.** Add Flask, pinned, to `requirements.txt` and its exact resolution to `constraints.txt`. Create `.venv` (`python -m venv .venv`) and install with `-r requirements.txt -c constraints.txt`. Keep the offline suite runnable without Flask: storefront tests skip when Flask is missing, the way the OpenAI SDK is optional. Record the dependency as an ADR.
3. **App.** `app.py` holds only the routes above, the server-side price arithmetic (unit price = price ÷ pack count; saving = MRP − price, per pack and per bottle) and offer state from `catalog.active`. Templates: one `templates/product.html`, plus a base layout only if it is truly shared. Static files: `static/site.css`, `static/offer.js`, `static/classic.svg`, `static/hazelnut.svg`.
4. **Tests first** (`test_storefront.py`, offline, Flask test client):
   - both slugs render from their JSON; 404 on unknown slugs; `/` goes to Classic;
   - Classic shows ₹540, ₹600, ₹90 and ₹60; Hazelnut shows ₹594, ₹660, ₹99 and ₹66;
   - three benefits, the ingredients, the serving steps, four FAQs as `details`, and the reviews with their label;
   - escaping;
   - the offer at every oracle instant, plus disabled, ineligible and malformed config;
   - product-to-KB consistency: the rendered name, price, MRP and ingredients equal kb-016/kb-017, and the FAQs agree with kb-001/kb-005;
   - the price-mutation test in a temporary copy.
5. **Artwork and CSS.** Distinct flavour identities within the given palette, editorial type (system or self-hosted only: no external font hotlinks), mobile-first layout, purposeful motion that honours `prefers-reduced-motion`.
6. **Browser verification.** Run `python -X utf8 app.py` (or `flask --app app run`). Take headless screenshots of both products at 375, 768 and 1440 px, for example: `& "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --disable-gpu --hide-scrollbars --window-size=375,812 --screenshot="<abs path>.png" http://127.0.0.1:5000/products/classic`. A full-page capture needs a taller window or a script. Save reviewed screenshots under `evidence/phase3/`. Check keyboard order, focus visibility, overflow and image quality in a real browser. Leave a tab open across an offer transition using a labelled fixture.
7. **Independent review.** Brief fresh design and accessibility reviewer agents with `.claude/skills/brew-ui/SKILL.md` and the screenshots, not your conclusions. Fix the issues they confirm, then re-screenshot and recheck.
8. **Docs.** Update the README run instructions (storefront section), DECISIONS.md, and this file's status.
9. **Checkpoint report** (stop here):
   - the local URL and screenshots;
   - design decisions, with ADR IDs added, updated or superseded;
   - tests run and their results;
   - review findings and fixes;
   - remaining limitations, open owner decisions, and the Git history (hashes, messages, push status).

## 11. After Phase 3

Phase 4 (the measured run) and Phase 5 (evidence, README, audit, video outline) are done; see §1 and [docs/PHASE5.md](PHASE5.md). The owner kept the published run unchanged (ADR-058). What remains is the owner's own work, listed in §5 and in DECISIONS.md "Open decisions needing the owner". An agent never runs a live command without the owner's explicit request, never suggests grades, and never edits the published run. Any change to the measured code is a new version: record why, archive the old run and measure on the owner's held-out set. The next free ADR is ADR-059.
