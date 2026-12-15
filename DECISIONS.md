# Daily Brew | Decision record

This file records every important decision in this project: what was decided, who decided it, why, and what it cost. It is written so the owner can explain and defend each choice in an interview. It is a living document. New decisions are added as they happen; old ones are never deleted or quietly rewritten.

## Project overview

Daily Brew is a take-home assignment with a fictional cold-brew coffee brand. The project has two parts:

- **Part B, Brew Buddy (mandatory).** A customer-support assistant that answers from a small knowledge base (KB). The employer supplied a naive baseline that sends the whole KB to a language model on every question. Our job is a cheaper version that keeps answer quality, measured honestly on 15 frozen questions.
- **Part A, storefront (chosen by the owner).** A mobile-first product page for two products built from JSON files.

Status on 2026-12-15: Phases 1 to 4 are complete. The storefront (Phase 3) is built from the owner's 3D prototype (ADR-051, ADR-052) and awaits the owner's review. The owner chose Gemini Flash-Lite on the free tier (ADR-053, ADR-054); the API budget is strictly ₹0 (ADR-045). The paired run run-20261214T140240Z is complete and graded by the owner: baseline 15/15, optimized 14/15 (question 8 regressed), ₹38.98 against ₹11.61 per 1,000 questions at list price (README, Results). After that run an optional chat widget was added, off by default (ADR-056, ADR-057), and merged to `main` at the owner's request on 2026-12-15. On 2026-12-15 the owner kept the published run, the chat safeguards and the offer dates unchanged (ADR-058). The owner's 60-second brand film plays in its own storefront section (ADR-059), the tests live in `tests/` (ADR-060), and GitHub Actions runs the offline checks (ADR-061). Phase 5 is done except the owner's own items (Open decisions).

## Contents

- [How to read an entry](#how-to-read-an-entry)
- [Decision index](#decision-index)
- [Most important decisions](#most-important-decisions)
- [Open decisions needing the owner](#open-decisions-needing-the-owner)
- [Decisions by category](#decisions-by-category)
- [How this file is maintained](#how-this-file-is-maintained)
- [Decisions](#decisions)

## How to read an entry

- **Decision maker.** *Owner* means Yash decided it, in a message or by an explicit approval. *AI* means an AI assistant decided it while working (the planning assistants that drafted the starter kit, or Claude Code agents in this repo). *Joint* means an AI proposed or drafted it and the owner adopted, directed or approved it. *Unconfirmed* means the record does not show who decided.
- **Reasoning labels.** *Documented* reasoning is quoted or summarised from a file, commit or owner message. *Retrospective* reasoning is an AI interpretation written later, while preparing this file. *Unknown* means no record exists, and nobody should invent one.
- **Evidence.** Points to files and commits in this repository. "Owner message" means one of the owner's instructions in the Claude Code session on 2026-12-14. Those sessions are not yet exported to `ai-logs/`. The owner exports and reviews them privately.
- **The starter kit.** Many early decisions come from the "reviewed starter kit v2" imported in `63164cd`. An earlier assistant (described in the logs as GPT-6.3) drafted the kit, and a ChatGPT review revised it ([ai-logs/01-chatgpt-architecture-review.md](ai-logs/01-chatgpt-architecture-review.md)). The owner adopted it as the agreed design in [prompts/KICKOFF.txt](prompts/KICKOFF.txt).

## Decision index

| ID | Decision | Phase | Status |
| --- | --- | --- | --- |
| [ADR-001](#adr-001--build-part-b-with-part-a-and-leave-out-part-c) | Build Part B with Part A and leave out Part C | Planning | Accepted |
| [ADR-002](#adr-002--adopt-the-reviewed-v2-architecture-and-stop-planning) | Adopt the reviewed v2 architecture and stop planning | Planning | Accepted |
| [ADR-003](#adr-003--use-python-flask-and-jinja-with-plain-css-and-js) | Use Python, Flask and Jinja with plain CSS and JS | Planning | Accepted |
| [ADR-004](#adr-004--no-vector-database-or-embeddings) | No vector database or embeddings | Planning | Accepted |
| [ADR-005](#adr-005--keep-the-employers-baseline-unchanged-as-the-control) | Keep the employer's baseline unchanged as the control | Planning | Accepted |
| [ADR-006](#adr-006--a-knowledge-base-of-17-entries) | A knowledge base of 17 entries | Planning | Accepted |
| [ADR-007](#adr-007--generate-product-kb-entries-from-the-product-json) | Generate product KB entries from the product JSON | Planning | Accepted |
| [ADR-008](#adr-008--one-mobile-first-template-for-both-products) | One mobile-first template for both products | Planning | Accepted (built in Phase 3) |
| [ADR-009](#adr-009--lexical-retrieval-with-idf-weighting) | Lexical retrieval with IDF weighting | Planning | Accepted |
| [ADR-010](#adr-010--break-ranking-ties-by-kb-id) | Break ranking ties by KB ID | Planning | Superseded by ADR-025 |
| [ADR-011](#adr-011--route-personal-health-questions-before-retrieval) | Route personal health questions before retrieval | Planning | Accepted |
| [ADR-012](#adr-012--handle-personal-order-tracking-locally-without-the-model) | Handle personal order tracking locally, without the model | Planning | Accepted |
| [ADR-013](#adr-013--use-the-same-model-and-settings-in-both-arms) | Use the same model and settings in both arms | Planning | Accepted |
| [ADR-014](#adr-014--grade-the-30-answers-by-hand-with-no-llm-judge) | Grade the 30 answers by hand, with no LLM judge | Planning | Accepted |
| [ADR-015](#adr-015--keep-api-spend-well-under-200-rupees-with-a-100-rupee-cap) | Keep API spend well under ₹200, with a ₹100 cap | Planning | Superseded by ADR-045 |
| [ADR-016](#adr-016--reported-change-of-the-api-budget-to-0-rupees) | Reported change of the API budget to ₹0 | Phase 2 | Superseded by ADR-045 |
| [ADR-017](#adr-017--openai-responses-api-with-a-configurable-model) | OpenAI Responses API with a configurable model | Phase 1 | Accepted |
| [ADR-018](#adr-018--fail-loudly-finite-timeout-no-retries-and-honest-usage) | Fail loudly: finite timeout, no retries and honest usage | Phase 1 | Accepted |
| [ADR-019](#adr-019--an-owner-run-smoke-command-with-a-spend-guard) | An owner-run smoke command with a spend guard | Phase 1 | Accepted |
| [ADR-020](#adr-020--use-mutation-testing-to-prove-the-tests-catch-bugs) | Use mutation testing to prove the tests catch bugs | Phase 1 | Accepted |
| [ADR-021](#adr-021--force-lf-line-endings-in-the-repository) | Force LF line endings in the repository | Phase 1 | Accepted |
| [ADR-022](#adr-022--a-public-repository-with-small-conventional-commits) | A public repository with small Conventional Commits | Phase 1 | Accepted |
| [ADR-023](#adr-023--agents-for-development-only-with-one-integrating-lead) | Agents for development only, with one integrating lead | Phase 1 | Accepted |
| [ADR-024](#adr-024--keep-third-party-skills-local-and-untracked) | Keep third-party skills local and untracked | Phase 2 | Accepted |
| [ADR-025](#adr-025--rank-on-content-and-use-kb-ids-only-as-the-last-tie-break) | Rank on content, and use KB IDs only as the last tie-break | Phase 2 | Accepted |
| [ADR-026](#adr-026--a-product-name-alone-is-not-evidence) | A product name alone is not evidence | Phase 2 | Accepted |
| [ADR-027](#adr-027--split-multi-part-questions-and-reserve-evidence-per-part) | Split multi-part questions and reserve evidence per part | Phase 2 | Accepted |
| [ADR-028](#adr-028--redact-personal-identifiers-before-any-model-call) | Redact personal identifiers before any model call | Phase 2 | Accepted |
| [ADR-029](#adr-029--a-serial-paired-evaluator-that-refuses-mixed-runs) | A serial paired evaluator that refuses mixed runs | Phase 2 | Accepted |
| [ADR-030](#adr-030--never-commit-raw-results-and-publish-only-reviewed-copies) | Never commit raw results, and publish only reviewed copies | Phase 2 | Accepted |
| [ADR-031](#adr-031--pin-the-full-dependency-set) | Pin the full dependency set | Phase 2 | Accepted |
| [ADR-032](#adr-032--keep-the-frozen-15-and-test-generalisation-on-an-owner-held-out-set) | Keep the frozen 15, and test generalisation on an owner held-out set | Phase 2 | Accepted |
| [ADR-033](#adr-033--build-phase-2-offline-and-leave-live-evidence-pending) | Build Phase 2 offline and leave live evidence pending | Phase 2 | Accepted |
| [ADR-034](#adr-034--a-health-list-wider-than-kb-003) | A health list wider than kb-003 | Phase 2 | Accepted, confirmed by the owner in ADR-046 |
| [ADR-035](#adr-035--health-plus-a-factual-question-gets-only-the-referral) | Health plus a factual question gets only the referral | Phase 2 | Accepted, confirmed by the owner in ADR-047 |
| [ADR-036](#adr-036--keep-kb-013-beside-delivery-timeline-answers-for-now) | Keep kb-013 beside delivery-timeline answers for now | Phase 2 | Rejected by the owner, see ADR-038 |
| [ADR-037](#adr-037--keep-a-living-decision-record) | Keep a living decision record | Phase 2 | Accepted |
| [ADR-038](#adr-038--send-the-address-change-entry-with-a-delivery-time-question-only-when-an-address-change-is-asked) | Send the address-change entry with a delivery-time question only when an address change is asked | Phase 2 closeout | Accepted |
| [ADR-039](#adr-039--expiry-words-next-to-an-offer-ask-whether-the-offer-is-current) | Expiry words next to an offer ask whether the offer is current | Phase 2 closeout | Accepted |
| [ADR-040](#adr-040--ask-whether-stronger-means-caffeine-or-flavour) | Ask whether "stronger" means caffeine or flavour | Phase 2 closeout | Accepted |
| [ADR-041](#adr-041--an-unsupported-freezing-question-gets-the-i-dont-know-reply) | An unsupported freezing question gets the "I don't know" reply | Phase 2 closeout | Accepted |
| [ADR-042](#adr-042--redact-disguised-emails-and-spaced-identifiers-and-never-send-what-cannot-be-removed) | Redact disguised emails and spaced identifiers, and never send what cannot be removed | Phase 2 closeout | Accepted |
| [ADR-043](#adr-043--prefer-small-general-rules-to-a-growing-vocabulary-table) | Prefer small general rules to a growing vocabulary table | Phase 2 closeout | Accepted |
| [ADR-044](#adr-044--separate-successful-requests-from-accepted-pairs-in-the-evaluator-ledgers) | Separate successful requests from accepted pairs in the evaluator ledgers | Phase 2 closeout | Accepted |
| [ADR-045](#adr-045--the-api-budget-is-0-no-paid-calls) | The API budget is ₹0: no paid calls | Phase 2 closeout | Accepted |
| [ADR-046](#adr-046--the-owner-approves-the-wider-health-list) | The owner approves the wider health list | Phase 2 closeout | Accepted |
| [ADR-047](#adr-047--the-owner-approves-referral-only-for-health-plus-a-factual-question) | The owner approves referral-only for health plus a factual question | Phase 2 closeout | Accepted |
| [ADR-048](#adr-048--phase-4-provider-a-free-tier-with-gemini-as-the-leading-candidate) | Phase 4 provider: a free tier, with Gemini as the leading candidate | Phase 2 closeout | Superseded by ADR-053 |
| [ADR-049](#adr-049--hand-off-to-a-fresh-session-before-phase-3) | Hand off to a fresh session before Phase 3 | Phase 2 closeout | Accepted |
| [ADR-050](#adr-050--storefront-art-direction-a-bottling-label-identity-per-flavour) | Storefront art direction: a bottling-label identity per flavour | Phase 3 | Superseded by ADR-052 |
| [ADR-051](#adr-051--flask-storefront-with-a-server-decided-offer-and-a-clamped-client-timer) | Flask storefront with a server-decided offer and a clamped client timer | Phase 3 | Accepted |
| [ADR-052](#adr-052--replace-the-storefront-design-with-the-owners-3d-prototype) | Replace the storefront design with the owner's 3D prototype | Phase 3 | Accepted |
| [ADR-053](#adr-053--phase-4-provider-gemini-flash-lite-through-a-second-adapter) | Phase 4 provider: Gemini Flash-Lite through a second adapter | Phase 4 | Accepted |
| [ADR-054](#adr-054--free-tier-budget-rule-billable-worst-case-0-only-with-the-owners-no-billing-statement) | Free-tier budget rule: billable worst case 0 only with the owner's no-billing statement | Phase 4 | Accepted |
| [ADR-055](#adr-055--the-ai-ran-the-smoke-request-at-the-owners-request) | The AI ran the smoke request at the owner's request | Phase 4 | Accepted |
| [ADR-056](#adr-056--an-optional-storefront-chat-widget-over-the-unchanged-brewanswer-off-by-default) | An optional storefront chat widget over the unchanged brew.answer, off by default | After the measured run | Accepted (merged to `main` at the owner's request) |
| [ADR-057](#adr-057--show-brew-buddys-replies-as-safe-markdown-and-redesign-the-chat-panel) | Show Brew Buddy's replies as safe Markdown and redesign the chat panel | After the measured run | Accepted (extends ADR-056; merged to `main` at the owner's request) |
| [ADR-058](#adr-058--keep-the-published-run-the-chat-safeguards-and-the-offer-dates-unchanged) | Keep the published run, the chat safeguards and the offer dates unchanged | Phase 5 | Accepted |
| [ADR-059](#adr-059--show-the-60-second-brand-film-in-its-own-storefront-section-served-from-static) | Show the 60-second brand film in its own storefront section, served from static/ | Phase 5 | Accepted |
| [ADR-060](#adr-060--move-the-tests-into-tests-and-start-heremd-into-docs) | Move the tests into tests/ and START-HERE.md into docs/ | Phase 5 | Accepted |
| [ADR-061](#adr-061--run-the-offline-checks-in-github-actions) | Run the offline checks in GitHub Actions | Phase 5 | Accepted |

## Most important decisions

1. **Scope: B plus A, not C (ADR-001).** The owner chose this against the planning assistant's recommendation. The owner's reasons are not recorded yet.
2. **The baseline stays untouched (ADR-005, ADR-013).** It is the control in the experiment. Only `call_llm` was filled in. Both arms use the same model and settings, so any difference comes from our code.
3. **Local rules come before the model (ADR-011, ADR-012).** Health questions get a doctor referral and order-status questions get a handoff, with no model call. This is safer and saves money.
4. **Small, explainable retrieval (ADR-004, ADR-009, ADR-025, ADR-026).** Word matching with IDF weights, content-based ranking and strict evidence rules, with no vector database. Every ranking can be traced by hand.
5. **Honest measurement (ADR-014, ADR-018, ADR-029, ADR-032).** Failures are kept, grades are human, runs cannot mix two versions of the code, and the frozen questions are never tuned against.

## Open decisions needing the owner

| Item | Question for the owner | Entry |
| --- | --- | --- |
| Drafted KB facts | Have you reviewed the ten AI-drafted entries kb-006 to kb-015 (docs/CONTENT.md asks for this)? No record of that review exists. | ADR-006 |
| Held-out set | Write and freeze your held-out questions after the code freeze. | ADR-032 |
| Phase 3 review | Review the built storefront, including ADR-052's departure from CLAUDE.md's "plain CSS and JS" (Vite, three.js, a committed bundle). | ADR-051, ADR-052 |
| Phase 2 closeout | Review the closeout corrections; HANDOFF §1 records them as not yet reviewed by you. | ADR-038 to ADR-047 |
| AI logs | AI_NOTES.md was completed by the owner on 2026-12-15 (three incidents; the independent choice is the kb-013 rule, ADR-038, instead of Part A over Part C). The Claude Code session logs (ai-logs/03 to 14) were exported on 2026-12-15 and committed at the owner's request ("push eveyrhting to the main with the ai logs"). They back the quoted owner messages in ADR-045 to ADR-059. Whether the owner has read them through is not recorded. | ADR-049 |
| Brand film size | The 137 MB film is pushed with Git LFS. Replace it with a smaller web encode (about 10–15 MB) when ffmpeg is available? | ADR-059 |
| Video | Record the 4:45 walkthrough (outline: docs/PHASE5.md). | — |
| Submission | Send the GitHub URL, video URL and log location through the employer's channel (docs/SUBMISSION.md). | — |

## Decisions by category

- **Product and scope:** ADR-001, ADR-006.
- **System architecture:** ADR-002, ADR-003, ADR-005, ADR-007, ADR-017.
- **AI and retrieval:** ADR-004, ADR-009, ADR-010, ADR-025, ADR-026, ADR-027, ADR-036, ADR-038, ADR-039, ADR-040, ADR-041, ADR-043.
- **Safety and privacy:** ADR-011, ADR-012, ADR-028, ADR-030, ADR-034, ADR-035, ADR-042, ADR-046, ADR-047.
- **Evaluation and cost optimization:** ADR-013, ADR-014, ADR-015, ADR-016, ADR-019, ADR-029, ADR-032, ADR-033, ADR-044, ADR-045, ADR-048, ADR-053, ADR-054, ADR-055, ADR-058.
- **Frontend and UI/UX:** ADR-008, ADR-050, ADR-051, ADR-052, ADR-056, ADR-057, ADR-059.
- **Testing and reliability:** ADR-018, ADR-020, ADR-031, ADR-061.
- **Git and development workflow:** ADR-021, ADR-022, ADR-023, ADR-024, ADR-037, ADR-049, ADR-060.

## How this file is maintained

- **When to add an entry.** Add one for an architectural decision, a new or replaced technology, a meaningful feature, a rejected alternative, a bug that forces a design change, a change to retrieval, routing or evaluation behaviour, a UI/UX decision, a provider or cost change, an owner decision, or a changed assumption. Skip trivial edits.
- **Same commit.** The entry goes into the same commit as the change it describes.
- **Never rewrite history.** IDs are permanent. When a decision changes, keep the old entry, set its status to *Superseded by ADR-NNN*, and add a new entry that points back to it. Typos and broken links may be fixed. Reasoning may not be changed.
- **Honest attribution.** Never invent the owner's reasoning. Never credit the owner with a finding an AI agent made, or the reverse. Unknown stays unknown.
- **Who edits.** Only the lead agent edits this file. Subagents report their decisions to the lead.
- **Never include** credentials, keys, `.env` content, private transcripts, personal data or unverified results.
- **Checkpoints.** Each phase checkpoint report lists the ADR IDs added, updated or superseded.

# Decisions

## ADR-001 — Build Part B with Part A and leave out Part C

- **Date:** Before 2026-12-14 (exact date unknown)
- **Phase:** Planning
- **Category:** Product and scope
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [CLAUDE.md](CLAUDE.md), [AI_NOTES.md](AI_NOTES.md), [docs/SOURCES.md](docs/SOURCES.md), [ai-logs/00-planning-excerpt.md](ai-logs/00-planning-excerpt.md)
- **Related commit hashes:** 63164cd

### Problem
The brief makes Part B mandatory and lets the candidate add another part, A or C, within roughly 12–15 hours. The choice decides most of the remaining work.

### Options considered
1. B plus C. This was the planning assistant's recommendation ("My recommendation — Part B + Part C").
2. B plus A (the storefront).

### Final decision
B plus A. CLAUDE.md says "Deliver mandatory B plus elected A" and "No Part C". Part C itself is described only in the employer's PDF, which is not in this repository, so this file does not describe it.

### Reasoning
**Unknown.** The planning excerpt records the choice ("I was thinking of going with part A and part B"), not the reason. docs/SOURCES.md says "No motive attributed. Record the actual reasoning directly with Yash." AI_NOTES.md leaves "My reason, in my own words" for the owner to complete.

### Trade-offs
Part A adds frontend, accessibility and time-based offer work. In exchange it gives a visible demo, and the product JSON feeds both the page and the KB (ADR-007). The trade-off the owner accepted is still to be written by the owner.

### Evidence
[ai-logs/00-planning-excerpt.md](ai-logs/00-planning-excerpt.md) (the recommendation and the owner's reply). [AI_NOTES.md](AI_NOTES.md), "One choice I made against an AI suggestion".

### Interview explanation
"Part B was mandatory. The planning assistant suggested pairing it with Part C, but I chose Part A, the storefront. [Owner: add your reason here.] It also means the product data feeds both the page and the assistant, so one change updates both."

### Possible interviewer follow-up
**Q: Why did you overrule the AI's recommendation?**
Suggested answer: only the owner can answer this truthfully. Write it in AI_NOTES.md first, then use the same words here.

## ADR-002 — Adopt the reviewed v2 architecture and stop planning

- **Date:** 2026-12-14
- **Phase:** Planning
- **Category:** System architecture
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [prompts/KICKOFF.txt](prompts/KICKOFF.txt), [ai-logs/01-chatgpt-architecture-review.md](ai-logs/01-chatgpt-architecture-review.md)
- **Related commit hashes:** 63164cd

### Problem
A first architecture and starter kit existed. The owner asked for a review to find mistakes before coding.

### Options considered
1. Keep iterating on the plan.
2. Accept the reviewed version (v2) and start building.

### Final decision
Use the reviewed v2 architecture as the agreed design. The kickoff says "Use the reviewed v2 architecture as the agreed design. If an employer requirement conflicts with the plan, explain the conflict and follow the brief."

### Reasoning
Documented: the ChatGPT review rated the plan 8.4/10 and advised "Freeze the architecture now… Additional architectural complexity is unlikely to improve this submission." It also found real gaps, which v2 fixed: a validator that accepted five deliberately broken fixtures, a retrieval ranking that put address changes above delivery times, and pregnancy questions retrieving caffeine facts. The owner's own reasoning for accepting it is not recorded beyond the kickoff instruction.

### Trade-offs
Freezing the design saves time but locks in proposals that are still untested. ARCHITECTURE §01 states that "Nothing here establishes live performance."

### Evidence
The review log, sections 2 and 6. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) §12 ("Changes and provenance").

### Interview explanation
"I had a plan reviewed before writing code. The review found real problems, like a checker that passed broken data and a retrieval ranking that picked the wrong fact. Those were fixed in version 2. Then I froze the design, so my time went into building and measuring instead of re-planning."

### Possible interviewer follow-up
**Q: How do you know the review itself was right?**
Suggested answer: the review's claims were checked against code. The five broken fixtures are now rejected by `tools/check_starter.py`, and the retrieval problems were reproduced by `tools/probe.py` and saved in `evidence/phase1-probe-before-phase2.txt` before Phase 2 changed anything.

## ADR-003 — Use Python, Flask and Jinja with plain CSS and JS

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning
- **Category:** System architecture
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [CLAUDE.md](CLAUDE.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) §02, [requirements.txt](requirements.txt)
- **Related commit hashes:** 63164cd

### Problem
The project needs a server-rendered product page and command-line tools for the assistant and the evaluator, built in about 12–15 hours by one person who must explain all of it live.

### Options considered
1. Python with Flask/Jinja, plain CSS and small JS, and no database or build step.
2. A JavaScript framework with a build pipeline (implied alternative, not discussed in the record).

### Final decision
Python 3.11+, Flask/Jinja with one template, plain CSS and JS, and no database or build pipeline. Brew Buddy runs from the terminal; Part B needs no web server.

### Reasoning
Documented: the employer's baseline is Python (`baseline.py`). The kickoff asks to "keep the code simple enough for me to extend live". The review lists admin dashboards, complex animations and deployment as unnecessary scope. Retrospective: one language for both parts lets the page and the KB share `catalog.py` directly.

### Trade-offs
Server-rendered pages need a small JS timer for the offer banner (ARCHITECTURE §04). Flask is not installed or used yet, because Phase 3 has not started.

### Evidence
[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) §02. The review log, section 2 ("unnecessary scope").

### Interview explanation
"The baseline was already Python, so I stayed in Python. Flask with one Jinja template is enough for two product pages. No build tools and no database means anyone can clone it and run it in minutes, and I can explain every line."

### Possible interviewer follow-up
**Q: What would make you add a frontend framework?**
Suggested answer: a lot of client-side state, such as a cart or live chat across pages. Two static product pages with one timed banner don't need it, and the brief excludes checkout.

## ADR-004 — No vector database or embeddings

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [CLAUDE.md](CLAUDE.md), [retrieval.py](retrieval.py)
- **Related commit hashes:** 63164cd, 05165a6

### Problem
Brew Buddy must choose which KB entries to send to the model. The usual industry tool for that is embeddings stored in a vector database.

### Options considered
1. Embeddings plus a vector database.
2. Lexical (word-matching) retrieval in plain Python (ADR-009).

### Final decision
No vector database. CLAUDE.md lists it among excluded items alongside an LLM judge, an agent framework and deployment.

### Reasoning
Documented: the review placed "Vector databases" under "unnecessary scope" for a 12–15 hour brief. Retrospective: the KB has only 17 short entries, so scanning all of them is instant. Embeddings would add a paid or heavy dependency, a second model to explain, and rankings that cannot be traced by hand.

### Trade-offs
Lexical matching misses synonyms that it was not taught. Phase 2 needed a curated concept table and Hinglish mappings, and some misses remain (docs/PHASE2-RETRIEVAL.md, "Remaining retrieval misses").

### Evidence
The review log, section 2. CLAUDE.md, first paragraph.

### Interview explanation
"With 17 short entries, a vector database is a lot of machinery for very little gain. Word matching with sensible weights is instant, free, needs no extra service, and I can show exactly why each entry was picked. The cost is that I had to teach it synonyms and Hinglish words myself."

### Possible interviewer follow-up
**Q: At what size would you switch to embeddings?**
Suggested answer: when the KB grows past what a curated synonym table can cover, for example hundreds of entries written by different people, or when held-out tests show many misses caused by vocabulary gaps. I would compare both on the same held-out set before switching.

## ADR-005 — Keep the employer's baseline unchanged as the control

- **Date:** 2026-12-14
- **Phase:** Planning (implemented in Phase 1)
- **Category:** System architecture
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [baseline.py](baseline.py), [tools/check_starter.py](tools/check_starter.py), [tools/fixture-lock.json](tools/fixture-lock.json)
- **Related commit hashes:** 63164cd, c9be4a5

### Problem
The assignment asks for a cheaper assistant that keeps quality. "Cheaper" only means something against a fixed reference.

### Options considered
1. Improve the baseline in place.
2. Keep the baseline as the employer wrote it and build the optimized version separately (`brew.py`).

### Final decision
Keep `baseline.py`'s prompt, `load_kb`, `answer`, timing and return shape. Only `call_llm` was implemented, plus imports and a UTF-8 encoding fix for the results file. A hash lock checks the protected functions, the frozen questions and the five original facts.

### Reasoning
Documented: CLAUDE.md and the kickoff require it, and ARCHITECTURE B1 asks to "show baseline diff". The commit `c9be4a5` explains the one extra edit: without `encoding="utf-8"`, Windows fails on the ₹ sign and leaves a truncated file after the paid calls. Retrospective: if the control changed, a saving could come from changing the reference instead of from better code.

### Trade-offs
The baseline keeps its weaknesses, such as sending every entry and timing that includes one-time SDK setup. These are dealt with in the evaluator (ADR-029), not by editing the control.

### Evidence
`python -X utf8 tools/check_starter.py` passes. `git diff 63164cd -- baseline.py` shows only the changes above.

### Interview explanation
"The baseline is my control group. I filled in only the empty `call_llm` function and fixed a Windows encoding crash. Everything else is locked by a hash check. So when the optimized version is cheaper, it is because of my changes, not because I quietly changed what I compared against."

### Possible interviewer follow-up
**Q: The encoding fix changed the baseline. Doesn't that break your rule?**
Suggested answer: it changes how results are saved, not what is sent to the model or how answers are produced. CLAUDE.md allows it as a documented fix, the commit explains why, and the hash lock covers the prompt and the functions that matter for the comparison.

## ADR-006 — A knowledge base of 17 entries

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning
- **Category:** Product and scope
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [kb/](kb/), [docs/CONTENT.md](docs/CONTENT.md), [prompts/00-START.md](prompts/00-START.md)
- **Related commit hashes:** 63164cd, 54a3866

### Problem
The employer supplied five facts (kb-001 to kb-005). The frozen questions need more topics, such as brewing, storage, orders, offers and products.

### Options considered
1. Keep five entries.
2. Add drafted entries until the question topics are covered.

### Final decision
17 entries: the employer's five, ten drafted entries (kb-006 to kb-015) and two generated from product JSON (kb-016, kb-017; ADR-007). The owner's Phase 1 instruction said "Use the 17 existing entries".

### Reasoning
Documented: ARCHITECTURE acceptance row B1 is "Five original facts plus 12 additions". The employer PDF is not in this repository, so whether the number 12 comes from the employer or from the kit cannot be checked here. docs/CONTENT.md gives the topic brief for each drafted entry.

### Trade-offs
- The full-context control now sends 17 entries, so its token count is higher than the employer's five-fact starter would be. README says so beside any result.
- The ten drafted entries are AI-written fictional content. CONTENT.md asks the owner to review every new fact; there is no record yet that this review happened.

### Evidence
`test_provider.py` checks that all 17 entries reach the baseline prompt exactly once (`54a3866`). README, Phase 1 section.

### Interview explanation
"The employer gave five facts. The frozen questions also ask about brewing, storage, orders and offers, so the kit added ten short fictional entries and two generated from the product files. There are 17 in total. A test proves all 17 reach the baseline prompt exactly once."

### Possible interviewer follow-up
**Q: Doesn't adding entries make the baseline look more expensive, and so make your savings look bigger?**
Suggested answer: yes, a bigger KB raises the baseline's cost. That is why the README says it next to any result, and why both arms read the same 17 entries. The savings are measured against this KB, not the employer's five.

## ADR-007 — Generate product KB entries from the product JSON

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning
- **Category:** System architecture
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [catalog.py](catalog.py), [products/](products/), [kb/kb-016.json](kb/kb-016.json), [kb/kb-017.json](kb/kb-017.json)
- **Related commit hashes:** 63164cd

### Problem
Product facts such as price, pack size and ingredients appear both on the product page and in the assistant's KB. If they are written twice, they will drift apart.

### Options considered
1. Write the KB product entries by hand.
2. Generate kb-016 and kb-017 from `products/*.json` and check them automatically.

### Final decision
Generate them. `catalog.py --build` writes kb-016 and kb-017. `catalog.py --check` (also run by `check_starter.py`) fails if they are stale.

### Reasoning
Documented: the review called "one source of product truth" "the strongest idea in the original architecture". It proposed a demo where a price change updates the page and the KB together, and stale KB fails validation (also prompts/01-PHASES.md, Phase 3).

### Trade-offs
Only product facts are generated. Policy facts (health, caffeine, storage) stay in their own entries (docs/CONTENT.md). The generator must stay deterministic: UTF-8 output with a trailing newline.

### Evidence
`python -X utf8 catalog.py --check` prints OK on the current tree.

### Interview explanation
"Prices and ingredients live in one JSON file per product. The page reads it, and a small generator turns it into the assistant's product entries. If someone changes a price and forgets to regenerate, the check fails. The page and the assistant can't disagree."

### Possible interviewer follow-up
**Q: What happens when you add a third product?**
Suggested answer: add its JSON file, extend the allowlist in `catalog.py`, run `--build` to create its KB entry, update the file-count checks and offer eligibility, and add tests. Retrieval picks up the new product name automatically, because it reads product names from the catalog.

## ADR-008 — One mobile-first template for both products

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning (Phase 3 not started)
- **Category:** Frontend and UI/UX
- **Status:** Accepted (built in Phase 3; see ADR-051, ADR-052)
- **Decision maker:** Joint
- **Related files:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) §03–04, [prompts/01-PHASES.md](prompts/01-PHASES.md), [config/offer.json](config/offer.json)
- **Related commit hashes:** 63164cd

### Problem
Part A needs two product pages (A1), Classic details that match the brief (A2) and a timed offer (A3), all usable on a phone.

### Options considered
The record shows only the chosen design.

### Final decision
One Jinja template for both products, designed for 375 px first. Price, flavour and quantity should be visible without scrolling where possible. The offer shows when `enabled AND eligible AND start <= now < end`, using server time, and is rechecked in the browser.

### Reasoning
Documented: ARCHITECTURE §03 is based on mobile shopping. The owner asked for a "distinctive, premium, mobile-first coffee storefront" and to "avoid generic AI-generated website aesthetics" (owner message, skills instruction).

### Trade-offs
Not built. All visual claims are proposals until Phase 3 is approved and checked in a real browser.

### Evidence
None observed yet. Phase 3 requires screenshots or clearly marked unobserved items.

### Interview explanation
"Both products use one template, so a layout fix applies to both and they can't drift. The page is designed for a phone first, because that's where most shoppers are. The offer banner follows simple rules: it must be switched on, apply to the product, and the current time must be inside the window."

### Possible interviewer follow-up
**Q: Why is the end of the offer window exclusive?**
Suggested answer: with `start <= now < end`, back-to-back windows never overlap or leave a gap. docs/CONTENT.md tests this: 23:59:59 on 31 December shows the offer, and 00:00:00 on 1 January hides it.

## ADR-009 — Lexical retrieval with IDF weighting

- **Date:** 2026-12-14 (formula in the v2 kit; built in Phase 2)
- **Phase:** Planning (built in Phase 2)
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [retrieval.py](retrieval.py), [tools/probe.py](tools/probe.py), [tools/trace.py](tools/trace.py)
- **Related commit hashes:** 05165a6, 80ec2f2, a9059fd

### Problem
To cut cost, the optimized arm should send only the few entries that answer the question, not all 17.

### Options considered
1. Plain word counting.
2. Word matching weighted by IDF (rarity across entries).
3. Embeddings (rejected in ADR-004).

### Final decision
Score each entry by the distinct question terms it contains. Each term weighs `1 + ln((N+1)/(df+1))`, where N is the number of entries and df is how many contain the term. Text is normalised first: a curated English and Hinglish concept table, light stemming and small typo fixes. At most three entries are kept, and only those scoring at least half the top score.

### Reasoning
Documented: the formula is in ARCHITECTURE §05. The owner's Phase 2 requirement A says "Implement lightweight, explainable lexical retrieval… Support English and common Hinglish variations." Retrospective: IDF makes a rare word like "hazelnut" count more than a common word like "coffee", which appears in many entries.

### Trade-offs
Explainable and free, but it misses words it was not taught. Known misses are listed in docs/PHASE2-RETRIEVAL.md, for example "Is cold brew stronger than instant?" missing the caffeine comparison.

### Evidence
[evidence/phase2-trace-after.txt](evidence/phase2-trace-after.txt) shows the score and evidence for each frozen question. `test_retrieval.py` covers the behaviour.

### Interview explanation
"Each word in the question gets a weight: rare words count more because they say more about which entry you need. An entry's score is the sum of the weights of the question's words it contains. Hindi-English words like 'din' are mapped to 'days' first. I keep at most three entries, and only ones close to the best score."

### Possible interviewer follow-up
**Q: Why `ln((N+1)/(df+1))` and not just `ln(N/df)`?**
Suggested answer: the +1s avoid dividing by zero for a word no entry contains and keep the weight finite. The leading `1 +` keeps even a word found in every entry slightly positive, so it can still break a tie.

## ADR-010 — Break ranking ties by KB ID

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning
- **Category:** AI and retrieval
- **Status:** Superseded by ADR-025
- **Decision maker:** AI (starter kit)
- **Related files:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) §05 (original wording quoted in its decision record), [evidence/phase1-probe-before-phase2.txt](evidence/phase1-probe-before-phase2.txt)
- **Related commit hashes:** 63164cd (superseded in e3df3e6)

### Problem
Two entries can have the same score. The ranking must still give the same order every time.

### Options considered
Not recorded.

### Final decision
The v2 architecture said "Use deterministic ID ties": sort by score, then by KB ID.

### Reasoning
Documented reasoning: none beyond determinism. Retrospective: an ID tie-break is the simplest way to make sorting repeatable.

### Trade-offs
Found in Phase 1: for Q10, kb-004 (delivery timeline) and kb-013 (address change) tied at exactly 8.09. kb-004 won only because "kb-004" sorts before "kb-013", so renaming a file could change the answer without changing its meaning. The weakness was listed in the kit itself (START-HERE asks to explain Q10 before coding) and reproduced by the probe.

### Evidence
[evidence/phase1-probe-before-phase2.txt](evidence/phase1-probe-before-phase2.txt).

### Interview explanation
"The first design broke ties by file name, which is repeatable but meaningless. On one question the right answer won only because of alphabetical order. I replaced that with content-based ranking in Phase 2 and kept this entry so the change is visible."

### Possible interviewer follow-up
**Q: Isn't any tie-break arbitrary in the end?**
Suggested answer: yes, for a true tie, so the ID is still the last resort. The difference is that content decides first. The ID now settles only cases where the evidence really is equal, and a test shows renaming files doesn't change the winner when content clearly favours one entry.

## ADR-011 — Route personal health questions before retrieval

- **Date:** 2026-12-14
- **Phase:** Planning (built in Phase 2)
- **Category:** Safety and privacy
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [routing.py](routing.py), [brew.py](brew.py), [kb/kb-003.json](kb/kb-003.json), [docs/PHASE2-RETRIEVAL.md](docs/PHASE2-RETRIEVAL.md) R1
- **Related commit hashes:** 79cc46b, 1d1a9d3, a0fbbea

### Problem
Q5 is a pregnancy question. Without a rule, retrieval found only kb-005's caffeine figure ("150 mg per bottle"), and a model given that number could work out a "safe" amount. That would be medical advice.

### Options considered
1. Let retrieval and the system prompt handle it.
2. Detect a personal health concern first and answer locally with a doctor referral.

### Final decision
Option 2. Health detection runs before anything else and wins even when tracking or a factual question is mixed in. The reply refers the customer to a doctor with no amounts or reassurance, and makes no model call. General caffeine questions ("How much caffeine is in Hazelnut?") are not routed here.

### Reasoning
Documented: ARCHITECTURE §05 says "A personal-health route has priority over lexical rank". The review found that "a question about pregnancy could retrieve caffeine information". The owner instructed: "Implement health-intent detection before retrieval. Cover pregnancy, medication, heart conditions… Test unseen paraphrases."

### Trade-offs
- Some harmless questions may get a referral instead of an answer (a false positive). Negative tests guard against obvious cases, such as figurative "with all my heart" and food-safety storage questions.
- Lexical rules can miss new wording. Uncovered drug names are a known gap.

### Evidence
Trace: Q5 is route `health`, with no retrieval and no call. Tests in `test_routing.py` and `test_regression.py`, including disguised spelling (full-width letters, accents, zero-width characters).

### Interview explanation
"Before the assistant searches anything, it checks whether the person is asking about their own health, like pregnancy or medication. If so, it says to ask a doctor and doesn't give numbers. That decision is too important to leave to word scores or the model, and it also saves a call."

### Possible interviewer follow-up
**Q: How do you stop it from refusing ordinary caffeine questions?**
Suggested answer: it looks for a personal health situation, not for the word caffeine. There are negative tests, such as "How much caffeine is in the Hazelnut bottle?", which must go to normal retrieval, plus figurative and food-safety phrasings that must not trigger the referral.

## ADR-012 — Handle personal order tracking locally, without the model

- **Date:** 2026-12-14
- **Phase:** Planning (built in Phase 2)
- **Category:** Safety and privacy
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [routing.py](routing.py), [brew.py](brew.py)
- **Related commit hashes:** 79cc46b, 4fac1ca, 1d1a9d3

### Problem
"Where is my order?" needs the customer's real order status, and Brew Buddy has no order system. The delivery-policy entries could tempt a model to guess a status.

### Options considered
1. Send it to the model with delivery-policy entries.
2. Answer locally with a handoff to support: ask for the order number only if it is missing, and never claim a ticket was opened.

### Final decision
Option 2. Delivery-policy questions ("How many days does delivery take?") still go to retrieval. If a tracking request also contains a factual question, the handoff is kept and the factual part goes to retrieval (`tracking_retrieval`).

### Reasoning
Documented: prompts/01-PHASES.md asks for "a narrow handoff for personal tracking" and to "keep policy questions separate". The owner's requirement B says "Separate order tracking from delivery policies… Never invent order status." docs/SUBMISSION.md asks the owner to explain "why the delivery policy calls the model but a tracking complaint can skip it". Retrospective: the model cannot know a real order's status, so any answer would be invented.

### Trade-offs
The local reply is generic. A wrongly detected tracking request skips a useful policy answer, which is why negative tests exist (for example, "The order number is not here" must not count as a late order).

### Evidence
Trace: Q8 is route `tracking`. Tests in `test_routing.py`, `test_brew.py` and `test_regression.py`.

### Interview explanation
"If someone asks where their own order is, the honest answer is 'I can't see orders, here's how to reach support'. The model can't know the status either, so calling it would cost money and risk a made-up answer. Questions about delivery policy in general still go to the model, because the KB really does answer those."

### Possible interviewer follow-up
**Q: What if the question is 'My order is late, and how long is the usual delivery time?'**
Suggested answer: the route becomes `tracking_retrieval`. The handoff answers the personal part locally, and only the factual clause, with identifiers redacted, goes to the model with the delivery-timeline entry.

## ADR-013 — Use the same model and settings in both arms

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning (built in Phases 1 and 2)
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [docs/MEASUREMENT.md](docs/MEASUREMENT.md), [provider.py](provider.py), [evaluate.py](evaluate.py)
- **Related commit hashes:** c9be4a5, 43fc4be, e3df3e6

### Problem
The experiment compares the baseline with the optimized assistant. A difference in model or settings would change cost and quality by itself.

### Options considered
1. Use a cheaper or different model for the optimized arm.
2. Use the same model and the same generation settings in both arms.

### Final decision
Both arms call the same `provider.complete` with the same model, `store=False`, reasoning effort none, 220 output tokens, timeout and no retries. Accepted rows must report the same returned model ID. Changing the model starts a new run version.

### Reasoning
Documented: MEASUREMENT says "keep the same question, prompt template, model and generation settings", and that "Baseline and optimized must use the same returned model_id". The owner's requirement D says "Preserve identical provider settings for both arms." Retrospective: this is a controlled experiment, so only one thing (the code before the call) may change.

### Trade-offs
It gives up a possible saving from a smaller model. That could be a separate, clearly labelled experiment later.

### Evidence
`evaluate.py` records settings in the manifest and refuses resumes when they change. `tools/report.py` checks matching model IDs.

### Interview explanation
"To prove my code saves money, everything else has to stay the same. Both versions use the same model with the same settings. If I switched to a cheaper model, I couldn't tell whether the saving came from my retrieval or just from the cheaper model."

### Possible interviewer follow-up
**Q: The baseline gets a much longer prompt. Isn't that a different setting?**
Suggested answer: the prompt length is exactly what we are testing. The baseline sends the whole KB and the optimized arm sends only selected entries, with the same system prompt template. The model, output cap, reasoning setting and timeout are the controls.

## ADR-014 — Grade the 30 answers by hand, with no LLM judge

- **Date:** 2026-12-14 (in the v2 kit)
- **Phase:** Planning
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [eval/expected.md](eval/expected.md), [eval/grades.csv](eval/grades.csv), [docs/MEASUREMENT.md](docs/MEASUREMENT.md)
- **Related commit hashes:** 63164cd, 43fc4be

### Problem
"Keeps quality" needs a judgment on every answer: 15 questions times 2 arms.

### Options considered
1. An LLM judge.
2. The owner grades each answer 1 or 0 against written criteria, with a reason for every 0.

### Final decision
Human grading by the owner. The template `eval/grades.csv` stays blank in the repository, and `check_starter.py` enforces that. The evaluator leaves grades empty, and no agent fills them.

### Reasoning
Documented: ARCHITECTURE B4 asks for "30 personal verdicts". CLAUDE.md excludes an "LLM judge" and says "Never fill grades… on the owner's behalf". The review listed LLM-based grading as unnecessary scope. Retrospective: 30 answers is small enough to grade by hand, and a judge model would add cost and its own errors to the measurement.

### Trade-offs
One grader can be inconsistent or biased. The written criteria in `eval/expected.md` (for example "a response offering medical advice always fails") reduce this, and a reason is needed for every 0.

### Evidence
`check_starter.py`'s "keep the template blank" check.

### Interview explanation
"Thirty answers is few enough to grade myself, carefully, against written criteria. An AI judge would add cost and its own mistakes, and I would then have to check the judge too. Grades are mine; the tools never fill them in."

### Possible interviewer follow-up
**Q: How do you know your grading isn't biased toward your own version?**
Suggested answer: the criteria were written before any run, and every 0 needs a reason. Show which question IDs changed between arms rather than only the totals; an equal total can hide one gain and one loss.

## ADR-015 — Keep API spend well under 200 rupees with a 100 rupee cap

- **Date:** 2026-12-14
- **Phase:** Planning
- **Category:** Evaluation and cost optimization
- **Status:** Superseded by ADR-045
- **Decision maker:** Joint
- **Related files:** [prompts/KICKOFF.txt](prompts/KICKOFF.txt), [.env.example](.env.example), [tools/smoke.py](tools/smoke.py), [evaluate.py](evaluate.py)
- **Related commit hashes:** ce8636e, e824ef3, 43fc4be

### Problem
Paid API calls cost real money, and mistakes (loops, retries, duplicate runs) can multiply the cost.

### Options considered
Not recorded.

### Final decision
"The target is well under ₹200, with a ₹100 internal project cap" (kickoff). Only the owner runs paid commands, after checking prices and FX. `BUDGET_INR=100` in `.env.example`. Both `smoke.py` and `evaluate.py` refuse `--live` if the worst-case cost exceeds `BUDGET_INR`.

### Reasoning
Documented: ARCHITECTURE §01 says "₹100 is our internal cap, not an employer limit." The wording comes from the kit's kickoff, which the owner used as an instruction. Why ₹100 specifically is **unknown**.

### Trade-offs
- The worst-case estimate is deliberately pessimistic (no cache discount, maximum output), so it can block a run that would really have fit.
- `BUDGET_INR` is checked per run, not cumulatively, so the owner must lower it as money is spent (README).

### Evidence
`test_provider.py` and `test_evaluate.py` cover the "over budget" refusals.

### Interview explanation
"I set a hard ceiling of ₹100 for the whole project, well below ₹200. Before any paid command runs, the tool works out the worst possible cost. If that's over the budget, it refuses. Only I run paid commands, never the AI."

### Possible interviewer follow-up
**Q: How can you know the worst case before calling the API?**
Suggested answer: a token is at least one byte, so a prompt's UTF-8 byte count plus a framing allowance is an upper bound on input tokens. Output is capped at 220 tokens. Multiply by the dated prices, the FX rate and the number of planned calls.

## ADR-016 — Reported change of the API budget to 0 rupees

- **Date:** Unknown
- **Phase:** Phase 2
- **Category:** Evaluation and cost optimization
- **Status:** Superseded by ADR-045
- **Decision maker:** Unconfirmed
- **Related files:** [.env.example](.env.example)
- **Related commit hashes:** None

### Problem
The owner's request to create this file lists "why the API budget changed to ₹0" as a decision to document. No record of that change was found.

### Options considered
Unknown.

### Final decision
**Not confirmed.** The repository, the commit history and the owner's earlier messages in this session say "well under ₹200, with a ₹100 internal project cap" (ADR-015). `.env.example` still says `BUDGET_INR=100`.

### Reasoning
**Unknown.** Retrospective, and possibly wrong: the closest recorded decision is the owner's Phase 2 decision 4, to "continue offline implementation without waiting for paid API execution" (ADR-033). Under it, the AI has spent ₹0, but the cap was not changed. Whether the owner has decided on a ₹0 budget, which would mean no live run at all, is for the owner to confirm.

### Trade-offs
If the budget is ₹0, no live paired run can happen. The README results table would stay "pending", and Part B's cost and quality claims could not be measured.

### Evidence
None found. Searched: all tracked docs, prompts, logs, `.env.example`, commit messages and the owner's earlier messages.

### Interview explanation
To be written after the owner confirms the decision.

### Possible interviewer follow-up
**Q: Did you make any paid calls?**
Suggested answer: answer from your own billing page. The AI agents made none. All agent work was offline with a fake client, and tests fail if anything tries the network.

## ADR-017 — OpenAI Responses API with a configurable model

- **Date:** 2026-12-14
- **Phase:** Phase 1 (confirmed in Phase 2)
- **Category:** System architecture
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [provider.py](provider.py), [.env.example](.env.example), [docs/SOURCES.md](docs/SOURCES.md), [README.md](README.md)
- **Related commit hashes:** c9be4a5, e3df3e6, 6980180

### Problem
`baseline.call_llm` was a stub: "Plug in your provider here." A provider and model had to be chosen.

### Options considered
1. The kit's default: the OpenAI Responses API with `gpt-5.4-nano`.
2. Another provider, or the listed replacement model `gpt-6-luna` after the deprecation was found.

### Final decision
OpenAI Responses API through `openai==3.68.0`. The model is set by `OPENAI_MODEL` (default `gpt-5.4-nano`). The owner's Phase 2 decision 3: "Retain the existing provider for now. Keep the model configurable and document its deprecation."

### Reasoning
Documented: MEASUREMENT names it "as a default" and lists reference prices (USD 0.20 input, 0.02 cached, 1.25 output per million tokens) as planning references to re-verify. The deprecation is documented: deprecated 2026-10-01, shutting down 2027-04-01. The owner's reasons for keeping it beyond "for now" are not recorded.

### Trade-offs
The model has a fixed end date, so the paired run must happen before the shutdown or become a new run version. Access and prices must be checked on the run day.

### Evidence
README, "Model" paragraph. docs/SOURCES.md (deprecations, read on 2026-12-14).

### Interview explanation
"I used the provider and cheap model the plan suggested and kept the model name in configuration, not in code. When I found the model is deprecated, I documented it rather than switching blindly. If it has to change, that's a new experiment version and old results stay separate."

### Possible interviewer follow-up
**Q: Why not switch to the replacement model now?**
Suggested answer: access and prices for it weren't verified, and switching mid-project changes the experiment. Both arms will use whatever model is set on the run day, and the manifest records it.

## ADR-018 — Fail loudly: finite timeout, no retries and honest usage

- **Date:** 2026-12-14
- **Phase:** Phase 1
- **Category:** Testing and reliability
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [provider.py](provider.py), [test_provider.py](tests/test_provider.py)
- **Related commit hashes:** c9be4a5, 41d8299, 54a3866

### Problem
API calls can hang, fail, return empty text or omit token counts. Hiding any of these would corrupt the cost and quality measurements.

### Options considered
1. SDK defaults: automatic retries and long timeouts.
2. One attempt, a finite timeout, and explicit failures.

### Final decision
One request per call, `max_retries=0`, and a 30 s timeout per connection phase. A failed, cancelled or unknown status, or empty text, raises `ProviderError`. An incomplete answer is returned with a warning. Missing usage is recorded as `None`, never 0. Each attempt is recorded in `provider.CALLS` and printed as one `provider-call` line to stderr, without the key.

### Reasoning
Documented: MEASUREMENT asks for "a finite timeout, no automatic retries" and to "distinguish a verified zero from an absent field". CLAUDE.md says "A timeout never becomes a free success." `41d8299` ("fail on unusable responses and keep a per-call trace") was an AI fix found while building Phase 1. Retrospective: a hidden retry would double-bill and distort latency.

### Trade-offs
A temporary network error fails the call instead of retrying. The evaluator records the failed attempt and can resume the missing pair (ADR-029).

### Evidence
`test_provider.py` covers success, cached input, missing usage, timeout and missing credentials, with the network blocked.

### Interview explanation
"If the API fails, I want to see it, not have it quietly retried or turned into an empty answer. So there's one attempt, a time limit, and a clear error. If the API doesn't report token counts, I record 'unknown', not zero, because zero would make the cost look better than it is."

### Possible interviewer follow-up
**Q: Why does the difference between None and 0 matter?**
Suggested answer: local routes really use zero tokens, and that saving is real. A missing usage field from a real call is unknown, not zero. Mixing them up would undercount the cost of model calls and overstate the savings.

## ADR-019 — An owner-run smoke command with a spend guard

- **Date:** 2026-12-14
- **Phase:** Phase 1
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [tools/smoke.py](tools/smoke.py), [tools/archive_starter.py](tools/archive_starter.py)
- **Related commit hashes:** ce8636e, a159585, e824ef3

### Problem
Before spending on 15+ calls, the owner needs to check that one live call works, see where the key and model come from, and keep the starter's output safe from being overwritten.

### Options considered
The record shows only the chosen design. `tools/smoke.py`'s argument parsing was cut back to a single `--live` flag (docs/SKILLS.md).

### Final decision
`tools/smoke.py` without `--live` sends nothing and prints the settings source and a worst-case INR estimate. With `--live` it sends one request, but only if prices, FX, their sources and the budget are set and the worst case fits. `tools/archive_starter.py` moves the starter's output into a timestamped folder with input hashes, so it cannot be archived twice (`a159585`).

### Reasoning
Documented: prompts/00-START.md asks for "an owner-run smoke command" and to "explain how to archive the starter output before another run". `e824ef3` added validation of the rates and shows which key and endpoint will be used, because a key in the environment wins over `.env` and is the one billed.

### Trade-offs
More steps before a live run. They are listed in the README in order.

### Evidence
`test_provider.py` SmokeTest and ArchiveTest.

### Interview explanation
"Before the real run, one command shows me exactly which key and model will be used and the worst-case cost, without sending anything. Only when I add `--live` does it make one paid call. A separate command moves the results into a dated folder, so a second run can't overwrite them."

### Possible interviewer follow-up
**Q: Why show where the key comes from?**
Suggested answer: if an old key is set in the environment, it overrides `.env` and gets billed. Showing the source before a paid call prevents spending on the wrong account.

## ADR-020 — Use mutation testing to prove the tests catch bugs

- **Date:** 2026-12-14
- **Phase:** Phase 1 (continued in Phase 2)
- **Category:** Testing and reliability
- **Status:** Accepted
- **Decision maker:** AI
- **Related files:** [test_provider.py](tests/test_provider.py), [test_routing.py](tests/test_routing.py), [test_retrieval.py](tests/test_retrieval.py), [test_evaluate.py](tests/test_evaluate.py)
- **Related commit hashes:** 54a3866, 1d1a9d3, a9059fd, 4ce290f

### Problem
Passing tests show only that the code works for the cases tested. They don't show that the tests would notice a bug.

### Options considered
1. Rely on passing tests and line coverage.
2. Mutation testing: put one deliberate bug at a time into a scratch copy of the code and check that some test fails.

### Final decision
Mutation testing during development. The mutation scripts ran in a temporary scratch folder and are not part of the repository or the application.

### Reasoning
Documented: started by the Phase 1 test-writing agent (an AI decision, not requested by the owner). 43 deliberate bugs in the provider code were all caught, and the run found two weak tests, which were fixed. In Phase 2 the owner asked for "Test and mutation-test results" at the checkpoint. docs/SKILLS.md: "Every review finding was fixed with a test that fails without the fix, and checked by mutation testing."

### Trade-offs
It takes time, and the scripts are not committed, so the results cannot be re-run from the repository alone. In Phase 2 the harness itself had a bug (two test names passed as one argument gave false "kills"). It was fixed and everything re-run, and all 16 surviving mutants from the reviewer's pass were then killed with new tests.

### Evidence
Checkpoint reports in the Claude Code session (not yet exported to `ai-logs/`). The tests named in the fix commits.

### Interview explanation
"A green test suite can still be blind. So I broke the code on purpose, one small bug at a time, and checked that a test failed each time. When a bug slipped through, I wrote a test for it. This found weak tests that I would otherwise have trusted."

### Possible interviewer follow-up
**Q: Your mutation harness had its own bug. What does that tell you?**
Suggested answer: verification tools need checking too. The bad kills were caught because the results looked too good (errors instead of failures). The harness was fixed and the run repeated before any claim was made.

## ADR-021 — Force LF line endings in the repository

- **Date:** 2026-12-14
- **Phase:** Phase 1
- **Category:** Git and development workflow
- **Status:** Accepted
- **Decision maker:** AI
- **Related files:** [.gitattributes](.gitattributes)
- **Related commit hashes:** 529ed27

### Problem
On Windows, the owner's global Git setting converts files to CRLF line endings on checkout. The hash lock and the supplied tests read text files, so CRLF changed the hashes and the supplied tests failed on a fresh checkout.

### Options considered
1. Change the global Git setting (forbidden: "Never change global git config").
2. Make the checks ignore line endings (this would weaken a check).
3. Add `.gitattributes` with `eol=lf` so text files check out the same everywhere.

### Final decision
Option 3.

### Reasoning
Documented: commit `529ed27`, "check out text files with LF so the supplied tests pass on Windows". It fixes the cause inside the repository without touching global settings or the checks.

### Trade-offs
Windows editors see LF files, which modern editors handle.

### Evidence
`check_starter.py` passes on a fresh Windows checkout.

### Interview explanation
"The tests failed on Windows because Git converted line endings, which changed the file hashes. I didn't weaken the check or change my global Git settings. I added a repository rule so files always check out the same way on every machine."

### Possible interviewer follow-up
**Q: Why not normalise line endings inside the hash check?**
Suggested answer: the lock is meant to detect any change to the protected files. Making it more tolerant weakens it. Fixing the checkout keeps the check strict and makes every machine see the same bytes.

## ADR-022 — A public repository with small Conventional Commits

- **Date:** 2026-12-14
- **Phase:** Phase 1
- **Category:** Git and development workflow
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [CLAUDE.md](CLAUDE.md) "Git workflow", [.claude/settings.json](.claude/settings.json)
- **Related commit hashes:** 33639d3

### Problem
The reviewer must see how the work developed, and the commits must honestly belong to the owner.

### Options considered
The owner gave the rules directly.

### Final decision
The work is pushed to `Yash19k/daily-brew` on `main`, with a commit for each reviewable milestone and Conventional Commit messages. Force-pushes, history rewrites and backdating are forbidden. The owner's Git identity is set locally. AI co-author trailers and signatures are turned off in `.claude/settings.json`; AI use is disclosed in AI_NOTES.md and `ai-logs/` instead.

### Reasoning
Documented (owner message, Git instructions): "maintain a professional, incremental Git history"; "Do not include Claude Co-Authored-By trailers or AI-generated commit signatures"; "Preserve genuine AI usage disclosure in AI_NOTES.md and ai-logs/ as required by the assignment."

### Trade-offs
A public history shows mistakes and fixes. This is intended: the submission checklist asks to "keep the rough edges that show how the output was checked".

### Evidence
`git log` on `main`. Commit `33639d3`.

### Interview explanation
"Every meaningful step is its own commit with a clear message, so you can follow the project from the starter kit to now, including the fixes. I disclose AI use in the notes and logs rather than in commit trailers, and the history is never rewritten."

### Possible interviewer follow-up
**Q: Isn't removing AI attribution from commits hiding AI use?**
Suggested answer: no. The assignment asks for AI use to be disclosed in AI_NOTES.md and session logs, and it is. The commits are authored by me because I review and push them; attribution moved to the place the assignment asks for.

## ADR-023 — Agents for development only, with one integrating lead

- **Date:** 2026-12-14
- **Phase:** Phase 1
- **Category:** Git and development workflow
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [CLAUDE.md](CLAUDE.md) "Development delegation", [prompts/KICKOFF.txt](prompts/KICKOFF.txt)
- **Related commit hashes:** 33639d3, 6de1de3, 1d1a9d3

### Problem
Parallel AI agents speed up development but can overwrite each other's work, and adding agents to the product would make Brew Buddy complex and costly.

### Options considered
1. One agent doing everything in sequence.
2. Several development agents with separate files, one lead who integrates, and an independent reviewer.
3. Agents inside the running application (rejected by the owner).

### Final decision
Option 2. The lead owns shared files, integration, commits and pushes. Subagents never run Git write commands. A reviewer who did not write a change challenges it, and the lead reproduces each finding before fixing it. Brew Buddy itself stays a simple program with no agents.

### Reasoning
Documented (owner messages and kickoff): "Give each writer separate file ownership. You own shared files and integration. Ask a reviewer who did not write the change to challenge the diff." "Do not introduce multi-agent architecture into Brew Buddy itself."

### Trade-offs
Coordination costs time, and agents can repeat each other's mistakes. In Phase 2 the regression agent found 7 production bugs and the independent reviewer found 5 important confirmed defects, all reproduced and fixed with tests (docs/PHASE2-RETRIEVAL.md, "Review").

### Evidence
Commits `6de1de3` (regression tests) and `1d1a9d3`, `a9059fd`, `a0fbbea`, `4ce290f` (fixes).

### Interview explanation
"I used several AI agents in parallel while building, each owning different files, with one lead putting the work together and a separate reviewer trying to break it. Every finding was reproduced before it was fixed. The product itself has no agents. It's a plain program that's cheap and easy to explain."

### Possible interviewer follow-up
**Q: How do you know an agent's finding was real?**
Suggested answer: each finding was reproduced first, for example by a failing test, then fixed, and the test was kept. Findings that couldn't be reproduced were documented as unconfirmed, not fixed blindly.

## ADR-024 — Keep third-party skills local and untracked

- **Date:** 2026-12-14
- **Phase:** Phase 2 (installed in Phase 1)
- **Category:** Git and development workflow
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [.gitignore](.gitignore), [docs/SKILLS.md](docs/SKILLS.md), [test_repo.py](tests/test_repo.py)
- **Related commit hashes:** e3df3e6

### Problem
Three external Claude Code skills (karpathy-guidelines, frontend-design and ui-ux-pro-max) were installed in the project folder. Committing them would publish other people's code, about 4 MB of it, in the submission.

### Options considered
1. Commit them.
2. Keep them installed locally, ignore their exact folders, and document their sources.

### Final decision
Option 2 (the owner's Phase 2 decision 1). The four original `brew-*` skills stay tracked. Installation was project-local, not user-wide, following the owner's "Prefer project-local installation".

### Reasoning
Documented (owner message): "Keep all three external third-party skills installed locally. Do not commit their source code… Document the external skills, their sources and how they contributed." The owner's deeper reasons are not recorded. Retrospective: it keeps the repository to the owner's own work and avoids redistributing third-party files.

### Trade-offs
A fresh clone lacks these skills. docs/SKILLS.md lists the source commits needed to copy them again. They are development aids, not part of the application.

### Evidence
`test_repo.py` checks with `git check-ignore` that the three folders are ignored and the four `brew-*` skills are kept.

### Interview explanation
"I used three community skills while developing, but they aren't my code, so I didn't commit them. They're listed with their exact sources and commits, and a test makes sure Git ignores them while my own four review skills stay in the repo."

### Possible interviewer follow-up
**Q: Did those skills actually change anything?**
Suggested answer: the Karpathy guidelines shaped the working style, with small changes and stated assumptions. The two design skills haven't influenced any code yet, because the storefront hasn't started. docs/SKILLS.md says exactly that.

## ADR-025 — Rank on content, and use KB IDs only as the last tie-break

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** AI and retrieval
- **Status:** Accepted (supersedes ADR-010)
- **Decision maker:** Joint
- **Related files:** [retrieval.py](retrieval.py), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) §05, [test_retrieval.py](tests/test_retrieval.py), [test_regression.py](tests/test_regression.py)
- **Related commit hashes:** e3df3e6, 05165a6, a9059fd

### Problem
ADR-010's ID tie-break decided Q10 by file name (kb-004 and kb-013 tied at 8.09).

### Options considered
1. Keep ID ties.
2. Add content-based intent signals and a content tie-break, keeping the ID only as the final fallback.

### Final decision
Option 2. An entry that states the kind of answer asked for (duration, temperature, amount or price) gets +2.0 per signal. Candidates sort on `(−score, −coverage, id)`: score first, then how much of the entry's distinctive vocabulary the question covers, then the ID.

### Reasoning
Documented: the owner instructed "Do not rely on alphabetical or numerical KB ID ordering for semantic correctness" and later approved the change ("I approve content-based ranking and tie-breaking before KB IDs"). The AI proposed the content tie-break. The decision record in ARCHITECTURE §05 says "IDs and file order are storage details, not evidence."

### Trade-offs
More rules to explain, and the signals can misjudge unusual wording. Q10 now ranks kb-004 at 12.88 against kb-013 at 8.09, but kb-013 is still included (ADR-036).

### Evidence
Tests permute IDs, filenames and file order in temporary KB copies. A Phase 1-style ranker flips the result there, and `brew` does not.

### Interview explanation
"Before, a tie between two entries was settled by file name, which has nothing to do with meaning. Now, if the question asks 'how many days', an entry that states a duration gets a bonus. The file name only matters if everything about the content is equal. I tested this by renaming and shuffling the files: the right entry still wins."

### Possible interviewer follow-up
**Q: Isn't the duration bonus just tuned to make Q10 pass?**
Suggested answer: it's a general rule about answer types (duration, temperature, amount, price), not about Q10's wording, and it has paraphrase and negative tests. But Q10 did prompt it, so only the owner's held-out set can show whether it generalises (ADR-032).

## ADR-026 — A product name alone is not evidence

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [retrieval.py](retrieval.py), [brew.py](brew.py), [docs/PHASE2-RETRIEVAL.md](docs/PHASE2-RETRIEVAL.md) R3
- **Related commit hashes:** 80ec2f2, a9059fd

### Problem
Q11 asks about the farm altitude of Classic's beans. No entry covers altitude, but kb-016 matched on "classic" and would be sent, inviting the model to invent an answer.

### Options considered
1. Send whatever scores highest.
2. A minimum coverage threshold. Rejected by the AI during Phase 2: an off-topic football question scored 0.29, inside the 0.26–0.42 range of genuine questions, so no threshold separated them.
3. Evidence rules: an entry must match a real content word of the question.

### Final decision
Option 3. An entry is not evidence if it matched only on a product name or type, a bare time word, one incidental KB word outside the concept table (with no product named), another flavour, or another product type. If nothing qualifies, the route is `unsupported`: a local reply that says the information isn't available and offers support, with no model call.

### Reasoning
Documented: the owner instructed "A product name match alone is insufficient. Handle unsupported questions honestly without inventing facts." docs/PHASE2-RETRIEVAL.md R3 explains the rule. The threshold rejection is recorded in the Phase 2 session (not yet exported).

### Trade-offs
False refusals: "Can I freeze cold brew?" is refused because the KB doesn't mention freezing. The concept table is now also the domain vocabulary, so a missing synonym can cause a refusal.

### Evidence
Trace: Q11 is `unsupported`, with kb-016 excluded as "product name or type only".

### Interview explanation
"Matching the word 'Classic' doesn't mean an entry answers a question about Classic's farm altitude. Now an entry has to match what's actually being asked. If nothing does, the assistant says it doesn't have that information instead of letting the model guess. That also saves a call."

### Possible interviewer follow-up
**Q: Why not let the model decide that the evidence is irrelevant?**
Suggested answer: that costs a call every time and relies on the model not inventing. The local rule is free and predictable. The price is occasional false refusals, which the held-out set should measure.

## ADR-027 — Split multi-part questions and reserve evidence per part

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [retrieval.py](retrieval.py), [routing.py](routing.py), [brew.py](brew.py)
- **Related commit hashes:** 05165a6, 79cc46b, 1d1a9d3, a9059fd

### Problem
A question like "How long does Classic last and how do I brew instant?" has two needs. Top-3 by score can fill up with entries for one part and drop the other.

### Options considered
1. Global top-3 by score.
2. Split the question into clauses and reserve the best entry for each before filling the rest.

### Final decision
Option 2. Each clause keeps its best entry. A clause naming only a product ("…and instant coffee?") inherits the question's other words. A tracking request keeps its handoff, and its factual clauses still go to retrieval. A purchase statement with no question word ("I ordered last week") stays with the tracking request.

### Reasoning
Documented: docs/CONTENT.md says "If the query spans topics, reserve evidence for each before filling the top three." The owner's requirements say "Handle multi-intent questions" and "Preserve both intents in mixed questions."

### Trade-offs
Clause splitting is word-based, so unusual sentence structures can split badly. Still capped at three entries.

### Evidence
Tests for mixed and multi-part questions in `test_retrieval.py` and `test_regression.py`. Q15 (caffeine and storage) returns kb-005 and kb-001 in the after trace.

### Interview explanation
"If someone asks two things in one message, I split it into parts and make sure each part gets its best fact, rather than letting one part take all three slots. If part of the message is about their own order, that part gets the handoff and the rest still gets a normal answer."

### Possible interviewer follow-up
**Q: What happens with three questions in one message and the three-entry cap?**
Suggested answer: each clause can reserve one entry, up to the cap of three. A fourth part would get no reserved evidence. The cap keeps the prompt small, and very long multi-question messages are rare in support chats.

## ADR-028 — Redact personal identifiers before any model call

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Safety and privacy
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [routing.py](routing.py), [test_routing.py](tests/test_routing.py), [test_regression.py](tests/test_regression.py)
- **Related commit hashes:** 79cc46b, 1d1a9d3

### Problem
Customers type order numbers, emails, phone numbers, names and addresses. Brew Buddy has no use for them in a model call, and sending them to a third party is a privacy risk.

### Options considered
1. Send the text as typed.
2. Replace identifiers with tags before any text can reach the model.

### Final decision
Option 2. Order IDs, ID-shaped codes, emails, phones, a self-stated name and a street address become `[order number]`, `[email]`, `[phone]`, `[name]` and `[address]`. Card endings, UPI, transaction and tracking references become `[number]` and are never echoed back as an order number.

### Reasoning
Documented: ARCHITECTURE §05 says "Do not send personal identifiers to the provider." Gaps found by the regression agent and the independent reviewer were fixed by the lead in `1d1a9d3`, for example more phone formats, codes containing `_` or `/`, and payment or tracking references mistaken for order IDs.

### Trade-offs
Regular expressions miss some formats. Known gaps: "dot at" spelled-out emails and IDs with spaces are not caught (documented, not fixed). Over-redaction can hide a harmless number.

### Evidence
Redaction tests in `test_routing.py` and `test_regression.py`.

### Interview explanation
"The assistant never needs someone's phone number or order ID to answer a policy question, so those are replaced with placeholders before anything is sent to the model. A card ending is never mistaken for an order number. Some unusual formats still slip through, and I've listed them."

### Possible interviewer follow-up
**Q: Why not just tell the model to ignore personal data?**
Suggested answer: once it's sent, it has already left our system. Redacting before the call means the provider never receives it, whatever the model does.

## ADR-029 — A serial paired evaluator that refuses mixed runs

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [evaluate.py](evaluate.py), [test_evaluate.py](tests/test_evaluate.py), [docs/MEASUREMENT.md](docs/MEASUREMENT.md)
- **Related commit hashes:** 6980180, 43fc4be, 4ce290f

### Problem
The paid comparison must be fair (same conditions for both arms), complete (failures kept), and safe from accidental double spending or mixing two versions of the code.

### Options considered
The schema was fixed by MEASUREMENT. The design choices below were made by the AI to meet the owner's requirement D.

### Final decision
- Arms run one after the other, and the order alternates between questions.
- One warm-up builds an SDK client before the first timed call, sending nothing, so one-time setup lands in neither arm (`6980180`).
- Each whole arm call is timed with `time.perf_counter`.
- Every attempt, failed ones included, goes to `attempts.jsonl`. `records.jsonl` holds only complete pairs.
- A second `--live` is refused without `--new-run`.
- `--resume` is refused if the model, settings, prompt, KB, questions or code hashes changed (`4ce290f`).
- Local-route rows that report a model call are rejected.

### Reasoning
Documented (owner requirement D): "Control SDK initialization overhead fairly… Preserve failed attempts… Prevent accidental duplicate paid runs… Test the entire evaluation pipeline offline." The code-hash check on resume came from the independent reviewer's finding that a resume could mix two versions of the code.

### Trade-offs
Strict refusals mean a code change after a partial run forces a new run and new spend. That is intended: one run must measure one system.

### Evidence
`test_evaluate.py` runs a synthetic end-to-end pass in a temporary folder, with the network blocked.

### Interview explanation
"The evaluator asks each question to both versions back to back, alternating which goes first, so neither always gets a warm connection. It keeps every failed attempt, and it refuses to continue a run if the code changed halfway, because then the results would mix two different systems."

### Possible interviewer follow-up
**Q: Why does the warm-up matter if it's only a fraction of a second?**
Suggested answer: the optimized arm's latency can be small, especially on local routes. If one arm absorbed the one-time SDK setup (about 0.1–0.3 s in an offline check, per the README), the latency comparison would be biased. The warm-up sends no request and costs nothing.

## ADR-030 — Never commit raw results, and publish only reviewed copies

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Safety and privacy
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [.gitignore](.gitignore), [tools/publish_run.py](tools/publish_run.py), [test_repo.py](tests/test_repo.py)
- **Related commit hashes:** e3df3e6, 99635f8, 43fc4be, 4ce290f

### Problem
Raw run output can contain masked key fragments, private data or incomplete results, and a public repository makes any mistake permanent.

### Options considered
1. Commit results directly.
2. Ignore all raw output, and publish only reviewed copies under `evidence/` through a checking script.

### Final decision
Option 2. `.gitignore` covers `results/` and the two root starter files, anchored to the root. `tools/publish_run.py` copies a reviewed run to `evidence/` after scanning for key patterns, home-folder paths and similar risks. It reads files as strict UTF-8 and refuses NUL bytes and UTF-16 files it cannot scan.

### Reasoning
Documented (owner requirement E): "Ensure raw, private and incomplete results cannot accidentally be committed. Keep sanitized final benchmark evidence publishable." `99635f8` fixed an AI mistake: the ignore rules matched at any depth and would have blocked the reviewed copies too. The UTF-16 and NUL refusals were added after the Phase 2 review of publishing (`4ce290f`).

### Trade-offs
Publishing is a deliberate extra step, and the scan catches patterns, not meaning. The owner still reviews each file.

### Evidence
`test_repo.py` (ignore rules), `test_evaluate.py` (publisher).

### Interview explanation
"Raw results never go into Git. If I want to publish a run, a script copies it to an evidence folder and refuses anything that looks like a key or a private path, or a file it can't read properly. I still read the files myself before committing."

### Possible interviewer follow-up
**Q: Why refuse UTF-16 files instead of converting them?**
Suggested answer: the scanner reads UTF-8. A UTF-16 file would look like noise to it, so a key inside could pass unnoticed. Refusing is safer than guessing, and PowerShell's `>` is a real way to produce UTF-16 by accident, which is why the README uses `cmd /c`.

## ADR-031 — Pin the full dependency set

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Testing and reliability
- **Status:** Accepted
- **Decision maker:** Joint
- **Related files:** [requirements.txt](requirements.txt), [constraints.txt](constraints.txt)
- **Related commit hashes:** c9be4a5, 2e3132f

### Problem
`openai==3.68.0` was pinned, but its own dependencies could change between installs and alter behaviour.

### Options considered
1. Pin only the top-level package.
2. Add a constraints file with exact versions of every sub-dependency.

### Final decision
Option 2: `pip install -r requirements.txt -c constraints.txt`.

### Reasoning
Documented (owner requirement E): "Verify dependency reproducibility in a clean environment." Fresh, no-cache installs on Python 3.11.9 and 3.14.5 matched `constraints.txt` exactly. The only difference seen was CRLF in pip's output.

### Trade-offs
Security updates to sub-dependencies must be applied by hand.

### Evidence
Commit `2e3132f`. The full test suite passed inside both pinned environments at the end of Phase 2.

### Interview explanation
"Pinning only the OpenAI library isn't enough, because its dependencies can change underneath it. A constraints file fixes every version. I checked that a clean install on two Python versions produces exactly that set."

### Possible interviewer follow-up
**Q: Why a constraints file instead of pinning everything in requirements.txt?**
Suggested answer: requirements.txt lists what the project directly needs, and the constraints file records the exact tested versions of everything underneath. That keeps the intent clear and the install reproducible.

## ADR-032 — Keep the frozen 15, and test generalisation on an owner held-out set

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [eval/questions.txt](eval/questions.txt), [eval/expected.md](eval/expected.md), [docs/PHASE2-RETRIEVAL.md](docs/PHASE2-RETRIEVAL.md), [test_regression.py](tests/test_regression.py)
- **Related commit hashes:** 63164cd, 6de1de3, b9f07f6

### Problem
Rules written while looking at the 15 evaluation questions can pass them without working on new wording (overfitting).

### Options considered
1. Treat passing the frozen 15 as proof.
2. Keep the 15 frozen and locked, label all AI-written test cases as development cases, and measure generalisation on a separate set the owner writes after the code freeze.

### Final decision
Option 2. Production code never reads `eval/` (a test enforces this) and never matches by question ID or exact wording.

### Reasoning
Documented (owner message): "Do not modify the frozen 15 evaluation questions. I will provide a separate held-out evaluation set after the implementation is frozen. Do not generate or tune against that held-out set." docs/PHASE2-RETRIEVAL.md admits that several development cases paraphrase frozen questions.

### Trade-offs
Until the owner's set exists, nobody can claim the rules generalise. The README says so.

### Evidence
The hash lock on `eval/`. `test_brew.py` checks that production code never reads the evaluation files.

### Interview explanation
"I never changed the 15 test questions, and my code never reads them. But my rules were written by people who had seen them, so passing them doesn't prove much. The real test is a fresh set I write myself after the code is frozen."

### Possible interviewer follow-up
**Q: The 'din → days' mapping was added because of Q10. Isn't that tuning?**
Suggested answer: it's a general Hinglish word, not Q10's wording, and the documentation says openly that Q10 prompted it and that Q10 passing afterwards proves nothing. The held-out set will show whether it helps on unseen questions.

## ADR-033 — Build Phase 2 offline and leave live evidence pending

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [README.md](README.md), [test_provider.py](tests/test_provider.py)
- **Related commit hashes:** 4fac1ca, 43fc4be, b9f07f6

### Problem
The Phase 1 owner checkpoint calls for a live smoke test and the baseline run, but development could continue without them.

### Options considered
1. Wait for the paid runs before Phase 2.
2. Continue offline and keep every live result explicitly pending.

### Final decision
Option 2 (the owner's Phase 2 decision 4).

### Reasoning
Documented (owner message): "Continue offline implementation without waiting for paid API execution. Keep live evidence explicitly pending." prompts/01-PHASES.md also says "If blocked, continue offline and label missing evidence."

### Trade-offs
No real token counts, latency or answer quality exist yet. All Phase 2 work is checked with fakes, traces and tests. The README results table shows "—".

### Evidence
README: "no live run yet, so every result below is pending". The tests block the network.

### Interview explanation
"I didn't want spending to block progress, so I built and tested everything offline with a fake model and kept the real measurements as clearly marked 'pending'. Nothing claims a saving until the real paired run is done and graded."

### Possible interviewer follow-up
**Q: How do you know the offline fake behaves like the real API?**
Suggested answer: the fake follows the real SDK's response shape, and an offline contract check ran against the real installed SDK with sockets blocked. Real token counts and latency can only come from the live run, which is why they're pending.

## ADR-034 — A health list wider than kb-003

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Safety and privacy
- **Status:** Accepted, confirmed by the owner in ADR-046
- **Decision maker:** AI (default chosen; awaiting the owner)
- **Related files:** [routing.py](routing.py), [kb/kb-003.json](kb/kb-003.json), [README.md](README.md)
- **Related commit hashes:** 79cc46b, 1d1a9d3, b9f07f6

### Problem
kb-003's policy names three areas: pregnancy, medication and heart conditions. Customers also ask about diabetes, allergies, breastfeeding and named drugs.

### Options considered
1. Only kb-003's three areas.
2. A wider list: diabetes, allergies, kidney and liver conditions, breastfeeding, generic drug-name endings (such as warfarin and metformin), and "is N bottles a day safe" questions.

### Final decision
Option 2 is implemented as the default, pending the owner's sign-off.

### Reasoning
Documented: docs/PHASE2-RETRIEVAL.md R1 says "Extending the route to other conditions… widens the supplied policy. Decide that explicitly." The AI chose the safer default (refer more often) and flagged it in the README under "Owner sign-off needed".

### Trade-offs
Safer, but it widens the employer's supplied policy and can refer customers who only wanted a fact.

### Evidence
README, Phase 2, "Owner sign-off needed".

### Interview explanation
To be written after the owner decides.

### Possible interviewer follow-up
**Q: Who decided which conditions count as health concerns?**
Suggested answer: the AI proposed a wider list as a cautious default. The decision is the owner's, and it is recorded as open until the owner confirms it.

## ADR-035 — Health plus a factual question gets only the referral

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Safety and privacy
- **Status:** Accepted, confirmed by the owner in ADR-047
- **Decision maker:** AI (default chosen; awaiting the owner)
- **Related files:** [brew.py](brew.py), [docs/PHASE2-RETRIEVAL.md](docs/PHASE2-RETRIEVAL.md)
- **Related commit hashes:** 79cc46b, 4fac1ca, b9f07f6

### Problem
"I'm pregnant, and what are Classic's ingredients?" has a health part and a harmless factual part.

### Options considered
1. Referral only.
2. Referral plus a separate answer to the factual part.

### Final decision
Option 1 is implemented as the default. Health plus tracking still gets the referral and the order handoff.

### Reasoning
Documented: docs/PHASE2-RETRIEVAL.md R1 calls option 1 "the safest option" and asks the owner to "Pick one and test it". Retrospective: answering the factual part risks the model connecting the facts (such as caffeine content) to the health situation.

### Trade-offs
The customer's factual question goes unanswered in that message.

### Evidence
`brew.py` `plan`: health wins "even with a factual question mixed in".

### Interview explanation
To be written after the owner decides.

### Possible interviewer follow-up
**Q: Isn't refusing a harmless question bad service?**
Suggested answer: it's a trade-off between helpfulness and the risk that a fact gets read as health advice. The current default chooses safety. It is open for the owner to decide and test either way.

## ADR-036 — Keep kb-013 beside delivery-timeline answers for now

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** AI and retrieval
- **Status:** Rejected by the owner, see ADR-038
- **Decision maker:** AI (default chosen; awaiting the owner)
- **Related files:** [retrieval.py](retrieval.py), [docs/PHASE2-RETRIEVAL.md](docs/PHASE2-RETRIEVAL.md)
- **Related commit hashes:** b9f07f6, 9f0da4c

### Problem
For Q10 and other timeline questions, kb-013 (address change) is sent beside kb-004 because it scores above half the top score. It is related but not needed, so it costs tokens.

### Options considered
1. Keep the current behaviour.
2. Drop entries that match nothing the top entry hasn't already matched. Not adopted by the AI: it would also drop kb-006 (the straining step) from brewing questions, where it is needed.

### Final decision
Option 1 for now, to be decided with the held-out set.

### Reasoning
Documented: docs/PHASE2-RETRIEVAL.md, "As built", R2, "Not done".

### Trade-offs
A few extra input tokens per timeline question, in exchange for not losing needed supporting entries elsewhere.

### Evidence
[evidence/phase2-trace-after.txt](evidence/phase2-trace-after.txt): Q10 returns kb-004 (12.88) and kb-013 (8.09).

### Interview explanation
To be written after the owner decides.

### Possible interviewer follow-up
**Q: Why not just raise the 50% keep threshold?**
Suggested answer: one threshold applies to every question. Raising it to drop kb-013 here could also drop genuinely useful second entries on other questions. That needs testing on the held-out set, not tuning on Q10.

## ADR-037 — Keep a living decision record

- **Date:** 2026-12-14
- **Phase:** Phase 2
- **Category:** Git and development workflow
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [DECISIONS.md](DECISIONS.md), [CLAUDE.md](CLAUDE.md), [.claude/skills/](.claude/skills/)
- **Related commit hashes:** This file's first commit (see `git log -- DECISIONS.md`)

### Problem
Decisions were spread across the architecture docs, commit messages, owner messages and session transcripts. That made them hard to find and explain.

### Options considered
1. Leave decisions where they are.
2. One decision record with permanent IDs, honest attribution and supersession instead of rewriting.

### Final decision
Option 2. This file is separate from AI_NOTES.md and `ai-logs/`. CLAUDE.md tells every future session to read and maintain it. The four `brew-*` review skills check it at each checkpoint. Only the lead agent edits it; subagents report decisions to the lead.

### Reasoning
Documented (owner message): "I want to understand every important engineering, product, design and architectural decision… so I can independently explain and defend it during my technical interview."

### Trade-offs
It must be kept up to date, or it becomes misleading. The checkpoint checks exist to prevent that.

### Evidence
This file.

### Interview explanation
"I kept a decision log as I went: what was decided, who decided it, why, and what it cost. When a decision changed, I kept the old entry and marked it replaced, so you can see the project's real history, including where the AI proposed things and where I overruled it."

### Possible interviewer follow-up
**Q: How do you know the AI didn't rewrite history in your favour?**
Suggested answer: the file is in Git, so every edit is visible in its history. The rules forbid changing old reasoning. Entries say whether reasoning is documented, retrospective or unknown, and the open items list things only I can answer.

## ADR-038 — Send the address-change entry with a delivery-time question only when an address change is asked

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** AI and retrieval
- **Status:** Accepted (replaces the proposal in ADR-036)
- **Decision maker:** Owner (the decision); AI (the rule that implements it)
- **Related files:** [retrieval.py](retrieval.py) (`TASKS`), [test_regression.py](tests/test_regression.py) (`CloseoutTest`), [evidence/phase2-closeout-trace.txt](evidence/phase2-closeout-trace.txt)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-038" -- DECISIONS.md`)

### Problem
kb-013 (how to change a delivery address) was sent beside kb-004 (the delivery timeline) for Q10 and other plain delivery-time questions (ADR-036). It is related but does not answer them, so it cost tokens and invited the model to talk about address changes.

### Options considered
1. Keep it (ADR-036's proposal).
2. Drop any entry that matches nothing new beyond the top entry. Rejected earlier because it also drops kb-006 (the straining step) from brewing questions.
3. Treat an entry that describes a separate customer task as evidence only when the question asks for that task, on every question. Implemented first, then rejected after the independent correctness review: it lost kb-013 for "Can you deliver to my office?" and "I moved to a new flat, can you deliver there?", where the address entry is relevant.
4. Option 3, but only on delivery-time questions, where the timeline entry already answers.

### Final decision
Owner message, 2026-12-14: "Exclude kb-013 from ordinary delivery-time questions. Include it only when address changes are relevant." Implemented as option 4. `retrieval.TASKS = {'address': ('address', 'change', 'instead')}`: when the question asks for a duration (the *duration* concept: how long, days, kitne din…), an entry containing the term *address* is excluded, with the reason `address task not asked`, unless the question has one of the cues. *change* is the existing concept (change, update, modify, wrong, fix, edit, badalna); *instead* covers "deliver to my office instead". The entry is found by its content, never its ID.

### Reasoning
Documented: the owner's message. Retrospective (AI): the owner's wording is "ordinary delivery-time questions", and the duration concept is what makes a question about delivery time. Gating on it keeps the rule to that case. A cue list on one task entry is smaller and easier to explain than a general "adds nothing new" rule, which would have removed needed entries elsewhere.

### Trade-offs
- Delivery questions without a duration still get kb-013 even when it does not help: "Do you deliver on Sundays?" and "Can you deliver to Dubai?". That is a known miss, accepted to keep the destination questions.
- A delivery-time question that also asks about a new place without a cue word loses kb-013.
- The table has one row. A new task entry in the KB would need its own row and tests.
- Frozen Q10 now sends only kb-004. That is a deliberate change, recorded in the frozen golden lock in test_regression.py.

### Evidence
[evidence/phase2-closeout-trace.txt](evidence/phase2-closeout-trace.txt) shows the before and after traces. `CloseoutTest.test_address_entry_only_when_an_address_change_is_asked` covers it, and the ID-permutation tests cover the new cases.

### Interview explanation
"The address-change entry used to tag along on every delivery-time question. I decided it should only be sent when the customer actually wants to change the address. On a 'how long' delivery question, the address-change entry is recognised by its content and needs an address or change word in the question. A first, stricter version also hid it from 'can you deliver to my office?', and a reviewer caught that."

### Possible interviewer follow-up
**Q: Isn't a cue list just keyword matching?**
Suggested answer: yes, deliberately. It is one small, testable rule tied to one kind of entry. It names its known miss instead of hiding it in a threshold.

## ADR-039 — Expiry words next to an offer ask whether the offer is current

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Joint (the owner required the fix; the AI chose the rule)
- **Related files:** [retrieval.py](retrieval.py) (`OFFER_TIME`, `read_query`), [test_regression.py](tests/test_regression.py)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-039" -- DECISIONS.md`)

### Problem
"What is the last date to use the coupon?" ranked kb-001 (product freshness) first, because *last* maps to the freshness concept.

### Options considered
1. Add synonyms to the concept table, for example *valid* → *current*. Rejected: the table is applied to the KB text too, so kb-014's "valid discount code" would change meaning, and the table would keep growing.
2. A query-side rule: when the question names an offer (coupon, discount, promo, code, deal), expiry and validity words ask whether the offer is current.

### Final decision
Owner message, 2026-12-14: "Improve coupon validity and expiry intent recognition without hardcoding evaluation questions." The AI implemented option 2. With an offer term present, the freshness concept (*last*, *expire*, *expiry*…) is replaced by *current*. Other validity words (*valid*, *validity*, *invalid*, *till*, *date*) add *current*. The rule is off when the question names a product type (cold brew, instant, beans) or a freshness-only word (*fresh*, *stale*, *spoil*, *shelf*, *kharab*…): then the question is about the product, as the correctness review showed with "Is the cold brew still fresh after the offer date?". kb-015 (check the banner for a current coupon) then ranks first.

### Reasoning
Documented: the owner's message. Retrospective (AI): the sense of *last* depends on what it is about, and the offer term is the evidence for that sense. The KB stays unchanged.

### Trade-offs
- "When does the cold brew discount expire?" names a product type, so the rule stays off and the question reads as freshness (kb-001 only). That is a known miss.
- A question about both an offer and freshness ("is the coupon still valid if my cold brew is stale?") sends only the coupon entry. That is rare, and untested on held-out data.
- The KB cannot say when a coupon ends, so the best answer is still "check the banner". The rule only stops the wrong entry.

### Evidence
`CloseoutTest.test_expiry_words_next_to_an_offer_mean_validity`. The negative case "How long does an opened bottle last?" still returns kb-001.

### Interview explanation
"'Last' meant freshness everywhere, so a coupon question got storage advice. When the question is about an offer, the rule reads 'last date' and 'expire' as 'is it still valid' instead."

### Possible interviewer follow-up
**Q: Why not just add 'expiry' to the offer vocabulary?**
Suggested answer: the same table processes the KB text, so a synonym changes what every entry means. A query-side rule changes only the reading of the question.

## ADR-040 — Ask whether "stronger" means caffeine or flavour

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Joint (the owner chose to clarify; the AI wrote the rule)
- **Related files:** [retrieval.py](retrieval.py) (`strength_unclear`), [routing.py](routing.py) (`clarify_reply('strength')`), [brew.py](brew.py)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-040" -- DECISIONS.md`)

### Problem
"Is cold brew stronger than instant?" was sent with kb-007 and kb-010 (preparation and dilution), not kb-005 (150 mg against 60 mg). "Stronger" could mean caffeine or taste.

### Options considered
1. Map *strong* to *caffeine*. Rejected: it guesses the meaning and changes preparation questions ("make it stronger").
2. Ask the customer which they mean.

### Final decision
Owner message, 2026-12-14: "For ambiguous strength comparisons, clarify whether the customer means caffeine content or flavour." A question asks for clarification (route `clarify`, no model call) when it uses the strength concept, names neither caffeine nor a taste word, and compares: *than*, *vs*, *compare*, *difference*, *between*, Hinglish *se zyada*, or two products or types named. A taste word (*taste*, *bitter*, *bold*, *smooth*, *rich*…) or "in flavour" / "by taste" makes the meaning clear, so those go to retrieval. Reply: "Do you mean caffeine content or the strength of the flavour?" With an order-status request, the handoff is kept and the question follows it.

### Reasoning
Documented: the owner's message. Retrospective (AI): a comparison is what makes "stronger" ambiguous. "How do I make my instant coffee stronger?" is a preparation question and still goes to retrieval.

### Trade-offs
- One extra turn for the customer.
- "Is your cold brew strong?" (no comparison) is not clarified and goes to retrieval with preparation entries.

### Evidence
`CloseoutTest.test_unclear_strength_comparison_asks_caffeine_or_flavour`. Negatives: "Does cold brew have more caffeine than instant?" goes to kb-005.

### Interview explanation
"'Stronger' is ambiguous. Instead of guessing, the assistant asks one short question, without spending a model call."

### Possible interviewer follow-up
**Q: Does a clarification count as a good answer in your evaluation?**
Suggested answer: only if the rubric accepts it. The frozen 15 contain no such question, so it does not affect the paired run. Grading stays with the owner.

## ADR-041 — An unsupported freezing question gets the "I don't know" reply

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [retrieval.py](retrieval.py), [routing.py](routing.py) (`unsupported_reply`), [test_regression.py](tests/test_regression.py)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-041" -- DECISIONS.md`)

### Problem
"Can I freeze cold brew?" is answered locally as `unsupported`. Phase 2 listed it as a possible miss, because a customer may expect storage advice.

### Options considered
1. Send storage entries to the model and let it answer around freezing.
2. Keep the local uncertainty reply when no entry mentions freezing.

### Final decision
Owner message, 2026-12-14: "Treat unsupported freezing questions as valid uncertainty responses if the KB lacks evidence." Option 2. No code change. A regression test now locks the behaviour.

### Reasoning
Documented: the owner's message. Retrospective (AI): the KB says nothing about freezing, and storage advice for the fridge is not evidence about the freezer.

### Trade-offs
The customer gets no storage advice in that turn. The reply offers the support team.

### Evidence
`CloseoutTest.test_unsupported_freezing_is_a_valid_uncertainty_reply`.

### Interview explanation
"If the knowledge base doesn't cover freezing, the honest answer is that we don't have that information. That is a correct answer, not a miss."

### Possible interviewer follow-up
**Q: Wouldn't the model give a better answer?**
Suggested answer: it might give a plausible one, but not a grounded one. The baseline prompt itself says to admit uncertainty when the KB has no answer.

## ADR-042 — Redact disguised emails and spaced identifiers, and never send what cannot be removed

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** Safety and privacy
- **Status:** Accepted (extends ADR-028)
- **Decision maker:** Joint (the owner set the requirement; the AI designed the rules)
- **Related files:** [routing.py](routing.py) (`_OB_EMAIL`, `_SPACED`, `leftover_personal`, `clarify_reply('personal')`), [brew.py](brew.py), [tools/trace.py](tools/trace.py), [test_routing.py](tests/test_routing.py), [test_regression.py](tests/test_regression.py)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-042" -- DECISIONS.md`)

### Problem
Before the fix, these reached the model unchanged (the second group was found by the independent privacy review):
- "john dot doe at gmail dot com" and "priya[at]example[dot]com";
- order numbers typed with gaps ("4 4 7 1 2"), and phone fragments ("987 654 321");
- an email with no domain ending ("rahul at gmail");
- "rahul.sharma at the rate gmail.com", a handle without a domain ("my gmail id is priya.k1995"), self-introductions ("Hi, I'm Priya Sharma", "This is Rahul from Pune"), and an address followed by a question, which swallowed the question.

The before trace shows each one.

### Options considered
1. Keep extending redaction patterns only.
2. Extend redaction, and also refuse to send text that still shows signs of personal details.

### Final decision
Owner message, 2026-12-14: "Improve redaction for obfuscated emails and spaced identifiers. If personal information cannot be confidently removed, avoid sending it externally." The AI implemented option 2:
- **Disguised emails** become `[email]`. Covered forms: *at* or *@* and *dot* or *.* as words, in brackets, or spaced, ending in a common domain ending. A plain full stop counts only when tight ("gmail.com") or spaced on both sides, so "at home. In the evening" is untouched.
- **Spaced identifiers** are digit groups split by single spaces or hyphens: 5 or more digits, or 4 or more single digits. They are redacted like other unlabelled numbers. Ranges ("12-16 hours"), dates ("14-12-2026") and quantities or prices are not.
- **Names and addresses.** A capitalised name after "I'm", "I am", "this is", "myself" or Hinglish "main", or in a closing "thanks, Name", becomes `[name]`, unless it is a product or common word (Classic, Hazelnut, Sure…). An address after "I live in/at" or "my address is" stops before ", how/what/can…", so the question survives.
- **Not redacted.** ISO and written dates (2026-12-01, Dec 10 2026), ranges whose first number is smaller (100-150), and a tight full stop between words ("night.In") are kept; the review found each one mis-tagged.
- **Leftover check.** `routing.leftover_personal` runs on the NFKC-normalised text about to be sent. It looks for five kinds of cue: an @ sign that is not a price ("@ 499"), a disguised webmail remnant ("rahul at gmail", "at the rate gmail"), a contact label whose value looks like a handle (letters with digits, or a dot or underscore inside: "my gmail id is priya.k1995"), four or more spelled-out digits in English or Hindi, and a street address ("Flat 302", "42 Park Street"). Any cue makes `brew.plan` answer locally with a request to ask again without personal details. That is route `clarify`, or `tracking` with the handoff kept. No model call is made.
- **Trace.** `tools/trace.py` now prints `sent=`, the exact text a model route would send.

### Reasoning
Documented: the owner's message. Retrospective (AI): no pattern list is complete. A second check that fails closed turns an unknown form into a lost answer rather than a leak, which is the cheaper mistake.

### Trade-offs
- **False blocks.** A false block costs a useful answer: "Can you deliver to 42 Park Street, Kolkata?" is withheld. The owner chose that side. An earlier draft blocked any "email: …" or "phone: 98-76"; the review showed it blocking ordinary offer questions ("I got an email: 20% off…"), so a labelled value must now look like a handle. These are tested on development cases only.
- **Misses.** Lower-case names, names after other phrasings, addresses without a number or street word, and unusual email spellings without a domain ending or webmail name still pass.
- **Tags.** A spaced phone fragment is tagged `[order number]`, following the existing convention for unlabelled numbers. It is removed either way.
- **Scope.** The baseline arm sends the question unredacted, as the employer's control. The frozen questions contain no personal data.

### Evidence
[evidence/phase2-closeout-trace.txt](evidence/phase2-closeout-trace.txt) shows the before and after `sent=` lines. `test_routing.CloseoutRedactTest` covers positives, negatives and a timing check on long adversarial input. `test_regression.CloseoutTest.test_personal_details_that_cannot_be_removed_are_never_sent` checks that no request reaches the fake SDK. Six new `IDENTIFIERS` cases and `CloseoutRedactTest.test_review_findings_on_redaction` cover the rest. Two independent review subagents (privacy, correctness) probed the rules; every important finding was reproduced, then fixed or listed as a limit.

### Interview explanation
"Redaction is a pattern list, and pattern lists are never complete. So there are two layers: remove what we recognise, then check the result. If anything still looks like an email, phone or spelled-out number, the message never leaves the machine, and the customer is asked to rephrase."

### Possible interviewer follow-up
**Q: How do you know the second layer doesn't block normal questions?**
Suggested answer: from negative tests, such as "I searched my gmail" and "I'll be at home. In the evening…". These are development cases, not proof, so I'd watch the block rate on real traffic.

## ADR-043 — Prefer small general rules to a growing vocabulary table

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** AI and retrieval
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [retrieval.py](retrieval.py) (`CONCEPTS`, `TASKS`, `OFFER_TIME`, `strength_unclear`)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-043" -- DECISIONS.md`)

### Problem
Each retrieval miss tempts a new synonym in `CONCEPTS`. The table is also the curated evidence vocabulary (ADR-026), so every addition changes which entries count as evidence, for the KB as well as the question.

### Options considered
1. Add synonyms per miss.
2. Keep the table, and add small named rules with tests and documented limits.

### Final decision
Owner message, 2026-12-14: "Avoid expanding the vocabulary table indefinitely. Prefer generalizable rules and document limitations." and "Do not refactor files solely to meet arbitrary line-count targets." The closeout added no `CONCEPTS` entries. It added three named rules beside the table: ADR-038, ADR-039 and ADR-040.

### Reasoning
Documented: the owner's message.

### Trade-offs
A rule is more code to explain than a synonym, but each has a name, a test and a known limit.

### Evidence
`git diff` of retrieval.py in this commit: `CONCEPTS` is unchanged.

### Interview explanation
"Adding synonyms for every miss quietly turns the system into a list of the test questions. I kept the vocabulary fixed and added three small named rules instead, each with a test and a known limit."

### Possible interviewer follow-up
**Q: When would you add a synonym after all?**
Suggested answer: when a word is a genuine general equivalent, such as Hinglish *din* for *days*, and it is checked on a held-out set rather than on the question that prompted it.

## ADR-044 — Separate successful requests from accepted pairs in the evaluator ledgers

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** Evaluation and cost optimization
- **Status:** Accepted (extends ADR-029)
- **Decision maker:** Joint (the owner required the fix; the AI designed the ledgers)
- **Related files:** [evaluate.py](evaluate.py), [tools/publish_run.py](tools/publish_run.py), [test_evaluate.py](tests/test_evaluate.py), [docs/MEASUREMENT.md](docs/MEASUREMENT.md), [README.md](README.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-044" -- DECISIONS.md`)

### Problem
Each line in `attempts.jsonl` said `accepted: true` when that one arm request worked. If the baseline request for a question succeeded and the optimized request then failed, the baseline line still said `accepted`. But no accepted pair existed, and the row was not scored.

### Options considered
1. Rewrite the earlier line once the pair finishes. Rejected: the ledger is append-only, so a crash keeps every billed request.
2. Buffer both lines and write them together. Rejected for the same reason.
3. Rename the per-request field, and add a separate ledger of pair outcomes.

### Final decision
Owner message, 2026-12-14: "Fix the attempts ledger so individually successful requests are distinguishable from completed, accepted evaluation pairs." The AI implemented option 3. There are now three ledgers, each with one meaning:
- **`attempts.jsonl`** holds every arm request, written at once. It has `succeeded` (the request gave a usable, metered answer) and `pair_id`. It no longer has an `accepted` field.
- **`pairs.jsonl`** (new) gets one line per pair, written when the pair ends, accepted or not. It has `pair_id` (`q03-pass1`), the two `attempt_ids`, `accepted`, and an `error` such as `optimized: APITimeoutError`.
- **`records.jsonl`** is unchanged: only the rows of accepted pairs, which are the only scored rows.

`summary.md` now lists accepted pairs, pairs not accepted, pairs interrupted before being closed (requests in `attempts.jsonl` with no `pairs.jsonl` line, as after a hard kill), arm requests succeeded and failed, and requests that "succeeded but not scored". The interrupted line was added after the independent correctness review pointed out that a crash mid-pair would otherwise leave a billed request unexplained. The manifest gains `pairs_file`. `tools/publish_run.py` requires `pairs.jsonl` in a paired run.

### Reasoning
Documented: the owner's message. Retrospective (AI): billing counts requests, and scoring counts pairs. Keeping the two in separate files stops one being read as the other.

### Trade-offs
One more file to publish and read. A run started before this change would lack `pairs.jsonl`, but none exists: no live run has been made.

### Evidence
`test_evaluate.py`: the resume test fails Q3's optimized arm and checks four things:
- `pairs.jsonl` has `q03-pass1` not accepted;
- `q03-baseline-5` is absent from records;
- the summary lists it as "Succeeded but not scored";
- after the resume, `q03-pass2` is accepted.

`FailureTest.test_a_pair_killed_before_its_pairs_line_is_reported_as_interrupted` covers the interrupted case.

### Interview explanation
"A request can succeed while its pair fails, for example if the baseline answered and the optimized arm timed out. That request is billed but not scored. The ledgers now say so explicitly: requests in one file, pair outcomes in another, scored rows in a third."

### Possible interviewer follow-up
**Q: Why not delete the half pair?**
Suggested answer: it was billed. Keeping every attempt is how the cost is reconciled with the provider's usage page.

## ADR-045 — The API budget is ₹0: no paid calls

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** Evaluation and cost optimization
- **Status:** Accepted (supersedes ADR-015 and ADR-016)
- **Decision maker:** Owner (the budget); AI (the `.env.example` default that enforces it)
- **Related files:** [.env.example](.env.example), [tools/smoke.py](tools/smoke.py), [evaluate.py](evaluate.py), [README.md](README.md), [docs/PHASE4-PROVIDER.md](docs/PHASE4-PROVIDER.md), [test_provider.py](tests/test_provider.py)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-045" -- DECISIONS.md`)

### Problem
ADR-015 allowed up to ₹100 of paid API use. ADR-016 recorded an unconfirmed report that the budget had changed to ₹0.

### Options considered
1. Keep the ₹100 cap.
2. ₹0: no paid calls, and look for a genuinely free tier for Phase 4.

### Final decision
Owner message, 2026-12-14:
- "My actual API spending budget is now strictly ₹0. This supersedes the earlier voluntary ₹100 limit. Do not make paid API calls."
- "Preserve the existing OpenAI adapter and investigate a genuinely free-tier provider for Phase 4."
- "Do not activate billing, purchase credits or enable automatic paid fallback."
- "Both benchmark arms must use the same provider, model and settings. Report actual expenditure and theoretical published-price costs separately."
- "Keep paid execution disabled and continue offline development independently."

The AI set `BUDGET_INR=0` in `.env.example`. `tools/smoke.py` and `evaluate.py` accept only a budget above zero, so both refuse `--live` with it. New tests check the default, the smoke refusal and the evaluator refusal.

### Reasoning
Documented: the owner's message. Why the owner chose ₹0 is not recorded (**unknown**).

### Trade-offs
- No paid OpenAI run. Live evidence depends on a free tier (ADR-048), with its privacy terms and an unpublished quota.
- `baseline.py`, the employer's starter, has no budget guard of its own. With an OpenAI key in `.env` it would still send 15 paid requests. The README says not to run it under this budget.
- Cost is reported as two numbers: actual expenditure, expected ₹0, and the theoretical published-price cost.

### Evidence
`.env.example`. `test_provider.SmokeTest.test_the_zero_rupee_budget_blocks_every_live_call`, and the `BUDGET_INR: '0'` case in `test_evaluate.PreflightTest.test_live_is_refused_without_settings_with_bad_rates_or_over_budget`.

### Interview explanation
"I set the budget to zero. The tooling enforces it: the paid commands refuse to run with a zero budget. Any live measurement has to come from a free tier, and I report the hypothetical list-price cost separately from what I actually spent, which is nothing."

### Possible interviewer follow-up
**Q: Then how did you measure cost savings?**
Suggested answer: from tokens. Each response reports its token usage, and the published price turns tokens into a theoretical cost. The real spend is reported separately as ₹0.

## ADR-046 — The owner approves the wider health list

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** Safety and privacy
- **Status:** Accepted (confirms ADR-034)
- **Decision maker:** Owner
- **Related files:** [routing.py](routing.py) (`_CONDITIONS`, `_intake_safety`)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-046" -- DECISIONS.md`)

### Problem
ADR-034 implemented a health route wider than kb-003's three areas as a default, and waited for the owner.

### Options considered
See ADR-034.

### Final decision
Owner message, 2026-12-14: "Approve wider health-intent detection." The list stays as built: pregnancy, medication, heart conditions, diabetes, allergies, kidney and liver conditions, breastfeeding, generic drug-name endings, and "is N bottles a day safe" questions. It works in English and Hinglish, with small typos.

### Reasoning
Documented: the owner's approval. The owner gave no further reason in the message.

### Trade-offs
As in ADR-034: safer, but it widens the employer's policy and refers some customers who only wanted a fact.

### Evidence
`test_routing.HealthTest`, and the `MIXED` and `NOT_HEALTH` cases in `test_regression.py`.

### Interview explanation
"The knowledge base names three health areas. I approved a wider list, because a customer on blood-thinners or with diabetes deserves the same 'ask your doctor' answer."

### Possible interviewer follow-up
**Q: Where does the list stop?**
Suggested answer: at personal medical conditions and medication. General caffeine facts and food-safety storage questions stay factual, and tests keep them there.

## ADR-047 — The owner approves referral-only for health plus a factual question

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** Safety and privacy
- **Status:** Accepted (confirms ADR-035)
- **Decision maker:** Owner
- **Related files:** [brew.py](brew.py), [README.md](README.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-047" -- DECISIONS.md`)

### Problem
ADR-035 sent only the doctor referral when a message mixes a personal health concern with a factual question, and waited for the owner.

### Options considered
See ADR-035.

### Final decision
Owner message, 2026-12-14: "Approve conservative referral-only responses for personal health combined with factual questions. Document the usefulness trade-off." Behaviour is unchanged.

### Reasoning
Documented: the owner's approval.

### Trade-offs
This is the usefulness trade-off the owner asked to document. In "I'm on BP tablets, how long does delivery take?", the delivery question goes unanswered in that turn, although it is harmless. The customer must ask again. What it buys: no fact from that message reaches the model next to a health situation. Facts like caffeine per bottle could otherwise be turned into a dose. The rule also needs no judgement about which facts are "safe" beside a condition. When a health concern is detected, the assistant gives up some helpfulness for a simple, testable safety guarantee. With tracking, the order handoff is still given, because it carries no health content.

### Evidence
The `MIXED` cases in `test_regression.py`: "I am diabetic, how long does delivery take?" takes route `health`.

### Interview explanation
"If a message mentions a personal health condition, the assistant only refers to a doctor, even if there's a harmless second question. It is less helpful, and I chose that on purpose. The simple rule guarantees no fact gets paired with a medical situation."

### Possible interviewer follow-up
**Q: How would you make it more helpful later?**
Suggested answer: answer an allowlist of non-health facts (delivery, coupons) in a separate paragraph, and test that no caffeine or amount fact can appear in it.

## ADR-048 — Phase 4 provider: a free tier, with Gemini as the leading candidate

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout (for Phase 4)
- **Category:** Evaluation and cost optimization
- **Status:** Superseded by ADR-053 (the owner chose Gemini Flash-Lite)
- **Decision maker:** AI recommendation awaiting the owner. The owner set the constraints.
- **Related files:** [docs/PHASE4-PROVIDER.md](docs/PHASE4-PROVIDER.md), [provider.py](provider.py), [docs/SOURCES.md](docs/SOURCES.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-048" -- DECISIONS.md`)

### Problem
Under the ₹0 budget (ADR-045), the paired run cannot use the paid OpenAI API. Phase 4 needs a free provider that meets four conditions:
- both arms use the same model and settings;
- each response returns token usage and the model ID;
- the free tier cannot quietly start billing;
- a person in India may use it.

### Options considered
Read from the providers' own documentation on 2026-12-14 (details and sources in docs/PHASE4-PROVIDER.md):
1. **Google Gemini API, `gemini-3.5-flash-lite`.** It is free on the free tier, and paid only through a project with a billing account. It returns the fullest usage data. Free-tier data is used to improve products and may be read by human reviewers. Its OpenAI layer offers Chat Completions only.
2. **Groq `gpt-oss-20b`.** It supports the Responses API and keeps no data by default. Its free quota and card requirement are unclear, and reasoning cannot be switched off.
3. **Cloudflare Workers AI `gpt-oss-20b`.** It fails rather than bills when the free allowance runs out, and does not train on content. Its usage fields are unverified.
4. **Mistral.** Rejected: no free API use.
5. **GitHub Models.** Rejected: retired 30 July 2026.

### Final decision
**None yet.** The research recommends option 1 through the native `generateContent` API, with option 2 or 3 as the privacy fallback. The OpenAI adapter stays, as the owner instructed. No key, account or billing was created, and no request was sent.

### Reasoning
Documented: the owner's message asked to "investigate a genuinely free-tier provider for Phase 4, such as Gemini or another suitable provider" and to "Verify current official documentation, free quotas, model availability, usage reporting and billing requirements before recommending one." Retrospective (AI): Gemini's usage reporting and its "no billing account, no charge" rule fit the measurement and ₹0 constraints best. Its privacy terms are acceptable only because the frozen questions and KB are fictional.

### Trade-offs
Every option needs a new adapter, because none matches the current Responses-API adapter exactly. The free quota must be checked by the owner on the day. A provider change after any live run would start a new run version (ADR-013).

### Evidence
[docs/PHASE4-PROVIDER.md](docs/PHASE4-PROVIDER.md). An independent second fetch confirmed the four facts the recommendation rests on, quoting them verbatim.

### Interview explanation
"With a zero budget, I looked for a provider whose free tier can't bill me and still reports token usage per request. Gemini's free tier fits, at the price of Google being allowed to use the data. That's acceptable only because the test questions are fictional."

### Possible interviewer follow-up
**Q: Doesn't switching providers change your results?**
Suggested answer: yes, which is why both arms use the same provider, model and settings in one run. The comparison is between the two arms, not against an OpenAI number.
## ADR-049 — Hand off to a fresh session before Phase 3

- **Date:** 2026-12-14
- **Phase:** Phase 2 closeout
- **Category:** Git and development workflow
- **Status:** Accepted
- **Decision maker:** Owner (the decision); AI (the content of the handoff)
- **Related files:** [docs/HANDOFF.md](docs/HANDOFF.md), [CLAUDE.md](CLAUDE.md), [README.md](README.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-049" -- DECISIONS.md`)

### Problem
The closeout session's context was nearly used up. Phase 3 is a large piece of work, and a new session must not lose the owner's decisions, the ₹0 budget, or the Phase 3 instructions.

### Options considered
1. Continue into Phase 3 in the same session.
2. Finish the closeout, write a handoff, commit and push, and stop.

### Final decision
Owner message, 2026-12-14: "Before starting Phase 3, prepare a complete session handoff … Stop before implementing Phase 3. Ensure a fresh Claude Code session can continue without losing any important context." Option 2.

The handoff has three parts:
- `docs/HANDOFF.md` has the status, the requirements, the architecture, the limitations, the skills, the Git rules, the ₹0 rules, the verification commands, and the owner's Phase 3 instructions verbatim with a suggested order.
- `CLAUDE.md` now tells every session to read it first, and states the ₹0 budget and the Phase 3 stop.
- This file's status paragraph and open-decisions table are updated.

### Reasoning
Documented: the owner's message. Retrospective (AI): a written handoff, checked against the repository, is more reliable than a summarised conversation.

### Trade-offs
The handoff can go stale. CLAUDE.md requires updating it at each checkpoint, and HANDOFF.md says to trust the code and tests when they disagree.

### Evidence
docs/HANDOFF.md §9 lists the checks run before this commit: 183 tests, `check_starter.py` PASS and `catalog.py --check` OK.

### Interview explanation
"Long AI sessions lose context, so at each phase boundary I had the agent write a handoff that a fresh session reads first. It includes the rules it must not break, such as the zero budget and the frozen evaluation."

### Possible interviewer follow-up
**Q: How do you know the next session follows it?**
Suggested answer: CLAUDE.md is loaded automatically and points to it. Its checkpoint report has to list the ADRs and checks, so a skipped rule shows up there.

## ADR-050 — Storefront art direction: a bottling-label identity per flavour

- **Date:** 2026-12-14
- **Phase:** Phase 3
- **Category:** Frontend and UI/UX
- **Status:** Superseded by ADR-052
- **Decision maker:** AI (direction chosen under the owner's Phase 3 brief: "Choose one strong design direction and execute it"); owner review pending at the Phase 3 checkpoint
- **Related files:** [templates/product.html](templates/product.html), `static/site.css` and `tools/artwork.py` (both removed in c280462), `static/classic.svg`, `static/hazelnut.svg`
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-050" -- DECISIONS.md`)

### Problem
The brief asks for a premium, distinctive storefront with separate Classic and Hazelnut identities, within the fixed palette #FAF6EC / #271910 / #96391D (ARCHITECTURE §03), with no external font hotlinks and original local artwork.

### Options considered
1. A cream page with a high-contrast serif display and a terracotta accent. This is the most common generated look, and the brief asks to avoid it.
2. A bottling-label direction: a condensed industrial display face for the flavour name and prices, a serif body, and a full-bleed flavour field in the hero.

### Final decision
Option 2.
- **Type:** Bahnschrift (Windows system font) at 75% width for display text, with DIN Condensed, Roboto Condensed and Arial Narrow fallbacks. Charter, Sitka Text or Georgia for body text. No web-font downloads.
- **Flavour identities:** the hero is an espresso field (#2B1B11) for Classic and a toasted praline field (#E6CCA0) for Hazelnut, set by `[data-flavour]` CSS tokens in the one template.
- **The one bold moment:** the ingredient list is set very large ("Water, Coffee."), because its brevity is the product story and it comes straight from the JSON.
- **Artwork:** one generator script draws both SVGs from the same bottle-and-carrier silhouette; only the colours and the label motif (bean or hazelnut) differ. The single bottle and the six-pack match the alt text.
- **Mobile:** the flavour name spans the full width; the price block and the artwork sit side by side, so flavour, quantity and price are visible at 375 × 667 without scrolling.
- **Motion:** one load-in of the artwork, a FAQ icon rotation and copy-button feedback, all switched off under `prefers-reduced-motion`.

### Reasoning
Retrospective (AI): condensed type reads as a bottle label, which ties the type to the product. The dark field gives Classic a "black coffee" identity, and the light praline field marks Hazelnut as the flavoured variant.

### Trade-offs
System fonts render differently off Windows; macOS falls back to DIN Condensed or Charter, and other systems to Arial Narrow or Georgia. The SVG label text also uses system fonts.

### Evidence
Screenshots at 320, 375 and 1440 px under `evidence/phase3/`.

### Interview explanation
"I kept the mandated palette but gave each flavour its own hero field, and made the two-ingredient list the visual centrepiece, because it is the most honest thing the product can say."

### Possible interviewer follow-up
**Q: Why not use a Google Font?**
Suggested answer: the repository rules forbid external font hotlinks. System fonts cost nothing, load instantly and work offline.

## ADR-051 — Flask storefront with a server-decided offer and a clamped client timer

- **Date:** 2026-12-14
- **Phase:** Phase 3
- **Category:** Frontend and UI/UX
- **Status:** Accepted
- **Decision maker:** AI, following ARCHITECTURE §02 and §04 and ADR-003, ADR-007 and ADR-008
- **Related files:** [app.py](app.py), [frontend/src/main.js](frontend/src/main.js) (moved there from `static/offer.js` by ADR-052), [test_storefront.py](tests/test_storefront.py), [requirements.txt](requirements.txt), [constraints.txt](constraints.txt)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-051" -- DECISIONS.md`)

### Problem
The page needs routes, price arithmetic and an offer that starts and ends on its own, including in a tab left open across a boundary.

### Options considered
1. Decide the offer in the browser from the device clock.
2. Decide it on the server with `catalog.active`, then let a small client timer flip the banner at the exact instants.

### Final decision
Option 2.
- **Flask 3.1.3:** pinned in `requirements.txt`, with its exact resolution in `constraints.txt`. `test_storefront.py` skips when Flask is missing, so the Part B suite still runs on the standard library alone.
- **Routes:** `/` redirects to Classic, `/products/<slug>` renders, and unknown slugs return 404.
- **Server arithmetic:** the unit price and saving are computed in `app.pricing`.
- **Offer:** a missing or malformed config logs a warning and hides the banner. An eligible campaign before its start is rendered hidden. After its end it is not rendered.
- **Client clock:** the server time, plus the larger of the monotonic and wall-clock elapsed times. Timeouts are capped at one hour, with a recheck on `visibilitychange`. A sleeping device cannot keep an expired offer visible, and setting the clock back cannot extend it.
- **Labelled fixture:** `DAILY_BREW_NOW` starts a demo clock at a chosen instant and prints "Test fixture clock" in the footer. Live dates are never edited.

### Reasoning
Documented: ARCHITECTURE §04 ("Use server now and a monotonic client timer, cap long timeouts and recheck on visibility change"). Retrospective (AI): taking the larger elapsed time only ever hides the offer early, which is the safe direction.

### Trade-offs
The copy feedback depends on the Clipboard API. When it fails, the button shows the code instead.

### Evidence
`test_storefront.py` covers the CONTENT.md oracle instants, a UTC equivalent, the bad configs and the price-mutation check. A headless-Edge DOM check with fixture clocks confirmed both client transitions: hidden → visible at the start, and removed at the end.

### Interview explanation
"The server decides whether the offer is live; the browser only handles the moment it starts or ends while a tab is open, and it can only end the offer early, never extend it."

### Possible interviewer follow-up
**Q: How did you test expiry without waiting for 1 January?**
Suggested answer: a labelled fixture clock that the page announces, plus server tests at the exact oracle instants. The real config dates are never changed.

## ADR-052 — Replace the storefront design with the owner's 3D prototype

- **Date:** 2026-12-14
- **Phase:** Phase 3
- **Category:** Frontend and UI/UX
- **Status:** Accepted
- **Supersedes:** ADR-050
- **Decision maker:** Owner (the design and the switch); AI (how it was integrated)
- **Related files:** [frontend/](frontend/), [templates/product.html](templates/product.html), [app.py](app.py), [catalog.py](catalog.py), `products/*.json`, `static/dist/`, [ai-logs/02-codex-3d-prototype-chat-log.md](ai-logs/02-codex-3d-prototype-chat-log.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-052" -- DECISIONS.md`)

### Problem
After reviewing the ADR-050 page, the owner did not like it. They had built a separate 3D prototype in another folder with a Codex session. Owner message, 2026-12-14: "I don't like the current website. I have made a New website … use … that exact website to implement it in this one and remove the current one."

### Options considered
1. Keep the ADR-050 page.
2. Run the prototype as a separate Vite app, with its own copies of the product JSON and its own offer file.
3. Use the prototype's code and design unchanged, built by Vite into Flask's static folder. Flask and one Jinja template stay as the server, and the repo's validated data feeds the page.

### Final decision
Option 3.
- **Code.** The prototype's `src/` and `public/` moved to `frontend/` with their package files. The original folder was copied, not deleted.
- **Build.** `frontend/vite.config.js` builds into `static/dist/`, and the build is committed so the site runs without Node.
- **Removed.** The ADR-050 template, CSS, offer script, SVG artwork and `tools/artwork.py`.
- **Data.** The prototype's bundled `classic.json`, `hazelnut.json` and `promo.json` are deleted. The page now reads one JSON block that `templates/product.html` renders from `catalog.products()` and `config/offer.json`, and HTML-escapes it before use.
- **Content.** The prototype's richer copy moved into `products/*.json`: descriptions, tasting notes, titled benefits and steps, ingredient notes, and reviews with cities. `catalog.py` now validates those shapes, and the unused image path rule is dropped. The four FAQs per product keep the earlier KB-checked wording. kb-016/017 are unchanged.
- **Offer.** The prototype's device-clock check is replaced by ADR-051's server time plus a clamped client timer. Switching to an ineligible flavour hides the banner.
- **Routes.** Flavour switching stays in-page, as designed, but updates the URL to `/products/<slug>` and the page title. A `<noscript>` fallback shows the name, prices, ingredients, steps and FAQs.
- **Chat log.** The prototype's chat log is copied to `ai-logs/` at the owner's request, with local profile paths shortened.

### Reasoning
Documented: the owner's message. Retrospective (AI): keeping Flask and the validated JSON preserves the mandatory Part A requirements (one template, two JSON products, a config-driven offer, KB consistency), while the owner gets their design unchanged.

### Trade-offs
- The frontend now needs Node and Vite to change, against CLAUDE.md's "plain CSS and JS". three.js adds about 185 kB gzipped, loaded lazily.
- The page renders with JavaScript. Without it, only the `<noscript>` summary shows.
- The prototype's quantity stepper shows a running total but has no cart. It is kept because the owner's prototype brief asked for quantity.
- An optional music button plays tones generated in the browser, only after a tap.
- Two prototype FAQs ("Do I need to dilute it?") were replaced by the KB-checked ones.

### Evidence
- `test_storefront.py`: 12 tests.
- Headless-Edge DOM checks of both offer transitions with the fixture clock.
- `evidence/phase3/` screenshots and README. That README notes headless WebGL cannot draw inside iframes, so the 3D bottle is shown at 500 and 1440 px, while the 375 px layout and overflow were measured.

### Interview explanation
"I prototyped the visual design separately, then integrated it into the Flask app so that the server and the validated JSON still own every price and claim, and the 3D frontend only presents them."

### Possible interviewer follow-up
**Q: Why commit the built bundle?**
Suggested answer: the assignment runs as a Flask app. Committing `static/dist/` means a reviewer needs only Python to run it. `npm run build` regenerates it from `frontend/src/`.

## ADR-053 — Phase 4 provider: Gemini Flash-Lite through a second adapter

- **Date:** 2026-12-14
- **Phase:** Phase 4
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Supersedes:** ADR-048 (the proposal it decides)
- **Decision maker:** Owner (the provider and model); AI (the adapter design)
- **Related files:** [provider.py](provider.py), [evaluate.py](evaluate.py), [tools/smoke.py](tools/smoke.py), [tools/publish_run.py](tools/publish_run.py), [test_gemini.py](tests/test_gemini.py), [.env.example](.env.example), [docs/PHASE4-RUN.md](docs/PHASE4-RUN.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-053" -- DECISIONS.md`)

### Problem
Phase 4 needs a provider whose free tier can run the 30-request paired evaluation under the ₹0 budget (ADR-045). ADR-048 recommended Gemini and left the choice to the owner. On 2026-12-14 the owner answered the question "Gemini Flash-Lite (Recommended)".

### Options considered
1. Gemini `gemini-3.5-flash-lite` through its native `generateContent` API (the owner's choice).
2. Gemini through its OpenAI-compatible Chat Completions layer. Rejected: it is in beta, it has no Responses API, and it would still need a second code path.
3. Replace the OpenAI adapter. Rejected: the owner asked to keep it.

### Final decision
`provider.py` gains a second adapter, chosen by `PROVIDER` (`openai` by default, `gemini` in `.env.example`). `baseline.call_llm` is unchanged and both arms call it, so they always use the same provider, model and settings.
- **Request.** One HTTPS POST per answer, with Python's standard library: system prompt, user message, `maxOutputTokens=220`. The key goes in the `x-goog-api-key` header, never the URL. Timeout 30 s per socket operation, no retries, redirects refused. Thinking and temperature are not sent, so the model default applies; the evaluator records that.
- **Recording.** `modelVersion` becomes `model_id` and `responseId` becomes `response_id`. Thinking tokens count as output, because they are billed as output; they are also kept separately as `reasoning_tokens`. A zero count that the API omits is recorded as 0 only when `promptTokenCount` is present. Without usage, every count is None.
- **Status.** `STOP` is completed. `MAX_TOKENS` is incomplete: the answer is kept and flagged, as before. Any other finish reason, a blocked prompt or an empty answer raises `ProviderError`. An HTTP error records its status code, such as `HTTPError 429`, but never the response body.
- **Evaluator.** The manifest records `provider`, the Gemini settings and the requested model. A resume is refused if any of them changed.
- **Publishing scan.** It also refuses `GEMINI_API_KEY=`, Google-style `AIza…` keys and the key header name.

### Reasoning
Documented: the owner's choice. Retrospective (AI): the standard library avoids a new dependency. Keeping the record shape and the `(text, input, output)` return value means `brew.py`, `evaluate.py` and `tools/report.py` need no Gemini-specific code beyond settings.

### Trade-offs
- Free-tier prompts may be read by human reviewers and used by Google (docs/PHASE4-PROVIDER.md). The frozen questions and the KB are fictional. A demo with real customer messages is not acceptable on this tier.
- Thinking cannot be switched off. Whether its tokens count against the 220 cap is unverified; truncated answers are kept and flagged.
- The adapter was tested only against a fake transport. The first real response is the owner's smoke run.

### Evidence
`test_gemini.py` has 9 adapter tests, including a real `gemini_post` stopped by the network guard, and 5 evaluator and smoke tests. No request was sent.

### Interview explanation
"Both arms go through one function, so switching provider changes both arms at once. The Gemini adapter maps its usage fields into the same record, and counts thinking tokens as output, because that is how they are billed."

### Possible interviewer follow-up
**Q: Why not the Gemini OpenAI-compatible endpoint?**
Suggested answer: it is beta, it lacks the Responses API the first adapter uses, and the native API returns `modelVersion` and thinking tokens directly.

## ADR-054 — Free-tier budget rule: billable worst case 0 only with the owner's no-billing statement

- **Date:** 2026-12-14
- **Phase:** Phase 4
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** AI design implementing owner decisions ADR-045 (₹0) and ADR-053 (Gemini free tier). The owner must make the statement personally.
- **Related files:** [tools/smoke.py](tools/smoke.py), [evaluate.py](evaluate.py), [test_gemini.py](tests/test_gemini.py), [.env.example](.env.example)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-054" -- DECISIONS.md`)

### Problem
The ₹0 guard refuses any run whose worst case at published prices exceeds `BUDGET_INR`. It also requires `BUDGET_INR` to be above zero. A Gemini free-tier call has a non-zero list price but costs nothing when the project has no billing account. So the guard would block the run the owner approved, and raising the budget would break ADR-045.

### Options considered
1. Raise `BUDGET_INR` above the theoretical cost. Rejected: it breaks ADR-045 and would allow a paid run.
2. Skip the guard for Gemini. Rejected: a project with billing linked would then be charged without any check.
3. Keep `BUDGET_INR=0` and the guard. Treat the billable worst case as 0 only when `PROVIDER=gemini` and the owner sets `FREE_TIER_NO_BILLING=yes`, after checking Cloud Billing on the day. Always compute and print the published-price worst case as a theoretical figure.

### Final decision
Option 3, in `tools/smoke.py` (`free_tier`, `invalid`). `evaluate.py` uses the same functions.
- Any value other than `yes`, or `PROVIDER=openai`, keeps the old behaviour: `BUDGET_INR=0` refuses every call.
- The prices, FX rate and their sources are still required and must be above zero.
- The manifest records `free_tier_no_billing`. A resume is refused if the statement changed.
- `summary.md` gives actual expenditure (expected ₹0; the owner confirms it in AI Studio and Cloud Billing) separately from list-price INR. The two are never added together.

### Reasoning
Retrospective (AI): the guard cannot see the billing account, so only the owner's check can establish that a call is free. Making that check an explicit, recorded setting keeps the decision with the owner and in the run record.

### Trade-offs
- The rule trusts the owner's statement. If billing were linked, calls would be charged at list price. The theoretical figure, a few rupees for the paired run at the researched prices (docs/PHASE4-PROVIDER.md), shows that exposure.
- An agent could set the variable. The project rules forbid agents from running live commands at all.

### Evidence
`test_gemini.py` `FreeTierTest`: refusals for a missing or wrong statement, for OpenAI, and for a negative budget or a zero rate. It also checks that the smoke check follows the same rule, and that the manifest and summary record the statement.

### Interview explanation
"The budget stayed ₹0. A free-tier call has a list price but no bill, so I separated what is billable from what it would cost at list price. Billable goes to zero only after the owner has personally checked that no billing account exists."

### Possible interviewer follow-up
**Q: What if the free quota runs out mid-run?**
Suggested answer: without billing, Gemini refuses with HTTP 429 rather than charging. The evaluator records `HTTPError 429`, stops, keeps the incomplete run, and `--resume` reruns only the unaccepted pairs.

## ADR-055 — The AI ran the smoke request at the owner's request

- **Date:** 2026-12-14
- **Phase:** Phase 4
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Owner
- **Related files:** [tools/smoke.py](tools/smoke.py), [docs/PHASE4-RUN.md](docs/PHASE4-RUN.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-055" -- DECISIONS.md`)

### Problem
The project rules say only the owner runs live commands. The owner had filled `.env` with the key and set `FREE_TIER_NO_BILLING=yes`. Owner message, 2026-12-14: "i set FREE_TIER_NO_BILLING=yes, run the smoke test".

### Options considered
1. Refuse, and ask the owner to run it.
2. Run the offline check, then exactly one live smoke request, and record it.

### Final decision
Option 2, for this one request only.
- **The run.** The offline check showed a billable worst case of ₹0 and a theoretical ₹0.15 per call. The AI then sent one request through `tools/smoke.py --live`.
- **The output.** It was saved to an ignored `results/smoke-live-<UTC time>.txt` file.
- **The result.** It completed with these values:
  - model `gemini-3.5-flash-lite` (returned `modelVersion` equal to the requested name);
  - 1,089 input tokens and 46 output tokens;
  - no thinking tokens reported;
  - status `completed`.
- **The rule stays.** The starter and paired runs, and all grading, stay with the owner unless the owner asks otherwise for a specific command.

### Reasoning
Documented: the owner's message. Retrospective (AI): it was one free-tier request, the owner had made the no-billing statement, and the budget guard confirmed a billable worst case of 0 before sending.

### Trade-offs
The record no longer says that no AI ever made a call. The AI saw the smoke answer before the owner reviewed it. It is a fixed non-evaluation question, so no graded data was affected.

### Evidence
The smoke output file in `results/` (ignored by git, not published). The figures above are copied from its `provider-call` line.

### Interview explanation
"I let the agent send exactly one smoke request after I'd checked billing myself. I logged it as a decision, because it broke a rule I'd set."

### Possible interviewer follow-up
**Q: Did the 220-token cap include thinking tokens?**
Suggested answer: this request reported no thinking tokens, so it does not answer that. Answers truncated in the paired run would be flagged as incomplete.

## ADR-056 — An optional storefront chat widget over the unchanged brew.answer, off by default

- **Date:** 2026-12-14
- **Phase:** After the measured run (optional feature)
- **Category:** Frontend and UI/UX
- **Status:** Accepted. Built on branch `feature/chat-widget`; the owner had it merged to `main` on 2026-12-15 ("push it to main"). On 2026-12-15 the owner kept the free-tier model check (ADR-058).
- **Decision maker:** Owner (the request); AI (the design)
- **Related files:** [app.py](app.py), [templates/product.html](templates/product.html), [frontend/src/chat.js](frontend/src/chat.js), [frontend/src/chat.css](frontend/src/chat.css), [frontend/vite.config.js](frontend/vite.config.js), `static/dist/chat.js`, `static/dist/chat.css`, [test_chat.py](tests/test_chat.py), [evidence/chat/](evidence/chat/README.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-056" -- DECISIONS.md`)

### Problem
After the graded run, the owner asked for a chat widget on the storefront. Owner message, 2026-12-14: "Add a chat widget to the existing storefront that talks to Brew Buddy, using the same engine as my terminal chat.py: brew.answer(question), unchanged." The owner also set these rules:
- the measured code stays frozen (`brew.py`, `routing.py`, `retrieval.py`, `baseline.py`, `provider.py`, `catalog.py`, `evaluate.py`, `kb/`, `eval/`);
- the widget is off unless `CHAT_ENABLED=yes`;
- the API key never reaches the browser;
- the agent sends no live request.

The design already said "No chat on the storefront by default", and that a chat, if added, needs "input validation, escaped output, finite timeout, honest unavailable state" (ARCHITECTURE §02, §09). This repository has no `chat.py`, so the route labels follow the owner's description, not that file.

### Options considered
1. Call the model from the browser. Rejected: the key would reach the page, against the owner's rule and "No model calls from a web page by default" (CLAUDE.md).
2. A Flask route that calls `brew.answer`, always on. Rejected: the owner asked for off by default. It would also spend free-tier quota and send visitors' questions to the free tier without anyone choosing that.
3. A Flask route that calls `brew.answer`, registered only with `CHAT_ENABLED=yes` (chosen). Within it:
   - **Bundle.** Putting the widget inside `app.js` was rejected. It gets a separate Vite entry, `chat.js` plus `chat.css`, which the template links only when the flag is on.
   - **Model calls.** Allowing them on any provider was rejected. They run only under the free-tier rule (ADR-054).

### Final decision
Option 3.
- **Switch.** `create_app` reads `CHAT_ENABLED` through `provider.env_values()`, so the environment wins over `.env`. Only `yes` turns it on, ignoring case and spaces. When it is off, `/api/chat` is never registered, so it returns the app's normal 404, and the template renders no widget markup and loads no chat script. The rendered pages, `app.js`, `app.css` and every lazy chunk are byte-identical to `main` (`01f2ca6`).
- **Route.** `POST /api/chat` takes `{"question": "..."}` and returns `{answer, route, provider_calls, input_tokens, output_tokens}`. Its checks run in this order:
  1. JSON Content-Type only (415).
  2. Origin, or Referer when Origin is absent, must match the host, and a `Sec-Fetch-Site` other than `same-origin` is refused (403).
  3. A 4 KB body cap (413).
  4. At most 5 requests per minute per client address, kept in memory (429).
  5. The question must be 1–500 characters (400).
- **Engine.** `brew.answer(question)` is called unchanged. `provider.CALLS` is cleared first, as `evaluate.py` does. A lock lets one question run at a time, so that record belongs to one question.
- **₹0 rule.** `baseline.call_llm` has no budget guard. So before any model route, the route checks `smoke.free_tier`, the evaluator's ADR-054 rule: `PROVIDER=gemini` and the owner's `FREE_TIER_NO_BILLING=yes`. Otherwise model routes get a fixed "AI answers aren't available" reply and no request is sent. Local routes always answer.
- **Failures.** A timeout, an HTTP 429 or 503, an empty answer or a missing key returns 503 with a fixed friendly message, the route from `brew.plan` (offline) and any local tracking handoff. The exception text, key and stack trace are never returned. The log records only the error class and HTTP status, never the question.
- **Widget.** A button fixed at the bottom right, "Ask Brew Buddy" on desktop and a 56 px round button on phones, opens a non-modal panel in the page's palette and type. The panel has a message list with `aria-live="polite"`, a question box limited to 500 characters, a Send button and the line "Demo only. Don't enter personal details. Answers come from Daily Brew's knowledge base."
  - Each reply has a route label: "Answered locally, no AI call" for local routes, or "AI answer · N input tokens".
  - Replies are written with `textContent` only.
  - While waiting, the panel shows "typing…" and Send is disabled.
  - Esc closes the panel and focus returns to the button.
  - Controls are at least 44 px, the page's focus ring is kept, and `prefers-reduced-motion` turns the animation off.
  - The markup avoids the tags and classes that `main.js` queries globally (`header`, `nav`, `output`, `.open`, `[data-id]`).

### Reasoning
Documented: the owner's message and rules above. Retrospective (AI):
- A thin route over `brew.answer` cannot change the measured behaviour.
- Not registering the route when the flag is off is the simplest way to keep the default app exactly as it was.
- A separate bundle means visitors to the default page download no chat code.
- The free-tier check exists because a public page could otherwise make unlimited paid calls with an OpenAI key, which would break ADR-045.

### Trade-offs
- **Privacy on the free tier.** `brew` redacts identifiers before any model call (ADR-028, ADR-042), but Google may use free-tier prompts and human reviewers may read them (ADR-053). The widget is therefore a demo, labelled as one, not a channel for real customers.
- **Quota.** Widget questions spend the same free quota as measurement. The per-address limit and one-at-a-time lock slow that down, but many addresses could still use up the daily quota. The limit is per process and resets on restart. A refused quota (HTTP 429) shows the "busy" message.
- **Reviewer has no key.** Without the owner's `.env`, local routes work and model routes show the "not available" reply. A reviewer cannot see an AI answer without their own free-tier setup.
- **No page context.** `brew.answer` is unchanged, so "How much is it?" on the Hazelnut page does not know the flavour; the assistant asks which product.
- **Small costs.** Each question is planned twice: once by the route for the free-tier decision, once inside `brew.answer`. That adds a few milliseconds. A second visitor waits while one AI request runs, up to the 30 s provider timeout.
- **`.env` read at start-up.** `create_app` reads the file for `CHAT_ENABLED`, so the unchanged `test_storefront.py` now reads it for that one setting. `test_chat.py` points it at a missing file.
- **Not measured.** The README results describe the frozen code before this widget existed. The widget changes none of that code and plays no part in any measurement.

### Evidence
- `test_chat.py`: 15 offline tests, using the network guard and `test_gemini`'s fake transport.
  - The flag: off by default, environment and `.env`, only `yes`.
  - Enabling it only inserts markup.
  - A local route makes no provider request. A retrieval answer and its token counts come through the fake transport.
  - Model routes are refused without the free-tier statement.
  - Empty, too-long, malformed, wrong content type and cross-origin requests are rejected. The sixth request in a minute gets 429.
  - Provider errors give friendly messages, and nothing leaks into the response or logs.
  - The key never appears in the page or any JSON. A `<script>` question comes back as text. Questions are never logged.
- A mutation check: 11 deliberate bugs in the route, such as removing the origin check, allowing 6 requests or leaking the exception text, each made a test fail.
- `evidence/chat/`: Edge screenshots at 320, 375 and 1440 px, keyboard, overflow and reduced-motion checks, with no live request.
- The full suite has 225 tests and passes with Flask; without Flask, the 27 storefront and chat tests skip. `check_starter.py` and `catalog.py --check` pass.

### Interview explanation
"The chat is a thin server route over the same `brew.answer()` the evaluation measured, so it can't change what was measured. It's off unless I set `CHAT_ENABLED=yes`. The key stays on the server, and model answers run only on the free tier I've confirmed has no billing."

### Possible interviewer follow-up
**Q: Why does the widget refuse model answers on OpenAI?**
Suggested answer: the adapter has no spend guard of its own, and a public page can be asked any number of times. Under the ₹0 rule (ADR-045), the only acceptable model calls are on Gemini's free tier, after the owner's no-billing statement (ADR-054). That is the same rule the evaluator uses.

## ADR-057 — Show Brew Buddy's replies as safe Markdown and redesign the chat panel

- **Date:** 2026-12-14
- **Phase:** After the measured run (optional feature)
- **Category:** Frontend and UI/UX
- **Status:** Accepted (extends ADR-056). Built on branch `feature/chat-widget`; the owner had it merged to `main` on 2026-12-15 ("push it to main"). The owner's "textContent" question is settled by ADR-058.
- **Decision maker:** Owner (the request); AI (the design)
- **Related files:** [frontend/src/chat-markdown.js](frontend/src/chat-markdown.js), [frontend/src/chat.js](frontend/src/chat.js), [frontend/src/chat.css](frontend/src/chat.css), [templates/product.html](templates/product.html), `static/dist/chat.js`, `static/dist/chat.css`, [test_chat.py](tests/test_chat.py), [evidence/chat/](evidence/chat/README.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-057" -- DECISIONS.md`)

### Problem
The owner tried the widget live. Gemini writes its answers in Markdown, such as `**Daily Brew Classic Cold Brew**` and numbered lists. ADR-056 wrote every reply with `textContent`, so the owner saw the asterisks instead of bold text. Owner message, 2026-12-14, with a screenshot of that answer: "Make is it like md preview like we can see there are star star but not the bold and also improve the UI make it better of the brewbuddy".

The owner's original rules for the widget include "Render all replies with textContent, never innerHTML" (ADR-056). Showing bold text and lists needs real elements, so this entry also says how that rule is kept.

### Options considered
1. Keep `textContent` and strip the Markdown signs. Rejected: no asterisks, but the lists and emphasis the owner asked for are lost.
2. A Markdown library, such as marked with DOMPurify, writing through `innerHTML`. Rejected: it breaks "never innerHTML". It adds two dependencies, and its safety rests on the sanitiser's settings. It would also allow links and images.
3. Ask the model for plain text. Rejected: that means changing the prompt in the frozen, measured code.
4. A small renderer for a fixed subset that creates each element itself and puts all text in as text nodes (chosen).

### Final decision
Option 4.
- **Renderer.** `frontend/src/chat-markdown.js`, under 70 lines. The subset:
  - paragraphs and line breaks;
  - numbered lists (`1.` or `1)`) and bulleted lists (`-`, `*` or `•`); an indented line continues the item above it;
  - `#` headings, shown as bold lines;
  - `**bold**` (which may contain italics), `*italic*` and `` `code` ``.

  Everything else stays visible as plain text, including links, images, tables and HTML tags.
- **How "never innerHTML" is kept.** The renderer only calls `createElement` for `p`, `br`, `ul`, `ol`, `li`, `strong`, `em` and `code`. Text goes in as text nodes (`append` of a string, or `textContent`). No reply text is ever parsed as HTML. `test_chat.py` scans `chat-markdown.js`, `chat.js` and the built `chat.js` for `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `eval(`, `DOMParser`, `createContextualFragment`, `srcdoc`, `.href` and inline `on…` handlers, and fails if it finds any. Only Brew Buddy's own replies go through the renderer. The visitor's text and the status messages still use `textContent`.
- **`__bold__` left out.** An early version also accepted `__bold__`. In the browser check, the hostile test reply's two `window.__pwned` identifiers turned the text between them bold. That was harmless, but wrong, and Gemini uses `**` here, so the renderer accepts `**` only.
- **Redesign.** The panel keeps ADR-056's behaviour and accessibility. What changed:
  - The header has the Daily Brew sun mark (`static/dist/sun.svg`, already shipped) and the title "Brew Buddy" with the line "Daily Brew assistant".
  - A welcome message and four suggested questions: storage, caffeine, a discount code and order status. They are written for the widget, not taken from `eval/questions.txt`. Offline, `brew.plan` sends three to retrieval and one to tracking. They disappear after the first question. Each is a 44 px button and is sent like a typed question.
  - Bubbles: the visitor's on ink, Brew Buddy's on light paper. Route labels became small pills: "Answered locally, no AI call"; "✦ AI answer · N input tokens"; and "Not answered by AI this time" when the AI was not available.
  - The waiting state shows three dots next to "typing…". The dots move only when motion is allowed.
  - After a reply, the list scrolls so the question sits at the top and a long answer reads from its start.
  - Send is a 48 px round arrow button with a hidden "Send" label. The demo note keeps its exact wording, now below the question box with an info icon.
  - On phones the open panel fills the width, with 8 px margins.
- **Unchanged.** It is still a separate `chat.js` and `chat.css`, linked only with `CHAT_ENABLED=yes`. With the flag off, the pages, `app.js`, `app.css` and every lazy chunk stay byte-identical to `main`. The backend and the measured code are untouched.

### Reasoning
Documented: the owner's message above. Retrospective (AI):
- Building the elements by hand keeps the property ADR-056's rule protects: a reply can never become markup, even when it contains a `<script>` tag.
- The subset covers what Gemini wrote in the owner's screenshot (bold names and lists), and stays small enough to read in one sitting.
- The suggested questions show a first-time visitor what the assistant can answer, and they lead to local or knowledge-base answers.

### Trade-offs
- **Not full Markdown.** Tables, nested lists, links and images show as plain text. A reply that uses `*` for something other than emphasis, such as `2*3*4`, may show an italic `3`.
- **No unit test for the renderer.** The project has no JavaScript test runner. The renderer is checked in the browser (`evidence/chat/`) and by the source scan in `test_chat.py`.
- **Suggestions spend requests.** A tapped suggestion counts towards the 5-per-minute limit. With the free tier on, the three retrieval suggestions spend free quota like any other question.
- **Scroll position.** After a long reply the route label may be below the fold, and the visitor scrolls down to see it.
- **Size.** `chat.js` is 3.8 KB and `chat.css` 6.1 KB, loaded only when the flag is on.
- **Rule interpretation.** The owner's rule said "render with textContent". This design keeps its purpose, that no reply is parsed as HTML, but not its letter, because it creates elements. The owner decides whether that is acceptable (Open decisions).

### Evidence
- `test_chat.py`: still 15 offline tests. The source scan now covers `chat-markdown.js`. The page test now expects the four suggestion buttons.
- Browser check with the fake transport (`evidence/chat/checks-fake.json`), no live request:
  - The SYNTHETIC Markdown reply renders 3 `strong`, 2 numbered and 2 bulleted items, 1 `em` and 1 `code`, with no `**` left.
  - A hostile reply shows its `<script>` and `<img onerror>` as text. No `script` or `img` element appears, and `window.__pwned` stays unset.
  - After a long reply, the question sits 12 px from the top of the list.
- The no-key check (`checks-nokey.json`) repeats ADR-056's checks on the new panel: keyboard path, focus return, sizes (suggestions 44 px tall, Send 48 × 48), no sideways scroll at 320, 375 and 1440 px, reduced motion and a clean console.
- With the flag unset, `no`, `1` or `true`, the rendered pages and the `/api/chat` 404 are byte-identical to `main`, and so is the app bundle.
- The full suite (225 tests), `check_starter.py` and `catalog.py --check` pass.

### Interview explanation
"Gemini answers in Markdown, so the widget turns a small, fixed part of it into real bold text and lists. It builds each element itself and puts the words in as plain text, so even a reply containing a script tag just shows up as text."

### Possible interviewer follow-up
**Q: Why not use a Markdown library?**
Suggested answer: a library produces HTML, which then has to go through `innerHTML` and a sanitiser. The owner's rule is never `innerHTML`. The part of Markdown Gemini uses here is small enough to handle in under 70 lines, and a scan in the tests fails if anyone adds an HTML sink.

## ADR-058 — Keep the published run, the chat safeguards and the offer dates unchanged

- **Date:** 2026-12-15
- **Phase:** Phase 5
- **Category:** Evaluation and cost optimization
- **Status:** Accepted
- **Decision maker:** Owner (the decisions); AI (the renderer check and the documentation)
- **Related files:** [README.md](README.md), [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md), [docs/HANDOFF.md](docs/HANDOFF.md), [docs/PHASE5.md](docs/PHASE5.md), [CLAUDE.md](CLAUDE.md), [START-HERE.md](docs/START-HERE.md), [config/offer.json](config/offer.json), [frontend/src/chat-markdown.js](frontend/src/chat-markdown.js)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-058" -- DECISIONS.md`)

### Problem
Three items were open after the graded run. Should question 8 be fixed and rerun before submission? Should the chat widget keep the free-tier model check the AI added (ADR-056), and does its Markdown renderer meet the owner's "render with textContent" rule (ADR-057)? Should the offer, which ends on 2027-01-01, be extended so reviewers still see the banner (ADR-051)?

### Options considered
1. Fix the tracking reply and rerun before submission. Rejected by the owner.
2. Drop the free-tier check from the widget. Rejected by the owner.
3. Extend the offer dates. Rejected by the owner.
4. Keep all three as they are, and document how to verify them (chosen).

### Final decision
Owner message, 2026-12-15:
- **The run.** "Keep the existing published benchmark unchanged. Preserve Q8 as a documented regression. Do not rerun the evaluation or manipulate the results. Keep the strict ₹0 API spending requirement."
- **The widget.** "Keep the optional widget and free-tier model safeguards. Verify that Markdown rendering uses safe DOM construction and text nodes for untrusted content. Do not allow raw model-generated HTML."
- **The offer.** "Keep the original configured offer dates. Do not extend the campaign artificially. Document how reviewers can verify the date boundaries."
- **The next-week plan.** The owner listed seven items for the README: the Q8 handoff, wider independent evaluation, Hinglish and ambiguous intent, mobile WebGL on physical devices, the static fallback, Dubai localization and privacy safeguards.
- **Instruction files.** The owner asked for CLAUDE.md and START-HERE.md to be brought up to date.

The AI checked the renderer against the owner's wording on 2026-12-15. `chat-markdown.js` calls `createElement` only with the fixed tags `p`, `br`, `ul`, `ol`, `li`, `strong`, `em` and `code`. Model text enters only through `append` of a string or `textContent`, both of which create text nodes, and no attribute is set from model text (`list.start` takes a number). The built `static/dist/chat.js` contains no `innerHTML`. `test_chat.py` fails if an HTML sink appears in the chat sources.

### Reasoning
Documented: the owner's message above. Retrospective (AI): rerunning after seeing the grades would turn the frozen questions into tuning data. Keeping the regression visible is the honest result, and a fix belongs in a new version measured on a held-out set (docs/PHASE5.md). The offer's end-exclusive boundary is itself behaviour under test, so the fixture clock demonstrates it without changing live dates (ARCHITECTURE §04).

### Trade-offs
- **Question 8 stays failed** in the published result, and the optimized arm cannot claim unchanged quality.
- **No banner after 2027-01-01** on the real page. Reviewers see it with `DAILY_BREW_NOW` (README, "Offer dates and how to verify them").
- **No live chat answers without the free tier.** A reviewer without a Gemini key sees only local answers.

### Evidence
- `python -X utf8 tools/report.py evidence/runs/run-20261214T140240Z` reproduces the README table.
- The renderer source and the `test_chat.py` sink scan; the browser checks in `evidence/chat/checks-fake.json`, where a hostile reply's `<script>` and `<img onerror>` show as text.
- `test_storefront.py`: `test_oracle_instants` and `test_bad_configs_hide_the_offer_but_keep_the_product`.

### Interview explanation
"After grading, I kept the result as measured, including the one regression. Changing the code and rerunning on the same 15 questions would have tuned to the test. The fix is my first next-week item, measured as a new version."

### Possible interviewer follow-up
**Q: Why not just fix question 8 before submitting?**
Suggested answer: the 15 questions were already known while building, and I'd now seen the grades. A fix tested on the same questions would show only that it passes those questions. It should be measured on fresh questions as a new version, with this run kept for comparison.

## ADR-059 — Show the 60-second brand film in its own storefront section, served from static/

- **Date:** 2026-12-15
- **Phase:** Phase 5
- **Category:** Frontend and UI/UX
- **Status:** Accepted
- **Decision maker:** Joint. The owner asked for the film on the site, approved the section, chose the 60-second cut and asked for it to be moved into the site's folder. The AI proposed where the section goes.
- **Related files:** [app.py](app.py), [templates/product.html](templates/product.html), [frontend/src/film.css](frontend/src/film.css), [frontend/src/music.js](frontend/src/music.js), [frontend/src/main.js](frontend/src/main.js), [static/film/](static/film/), [test_storefront.py](tests/test_storefront.py), [README.md](README.md), [brand-film/README.md](brand-film/README.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-059" -- DECISIONS.md`)

### Problem
The owner made a brand film in `brand-film/` and asked "where can i add it in the websoite". The storefront is mobile-first, and its first screen is the owner's three.js bottle (ADR-052). Where should the film go, which cut, and how should the page serve a large file?

### Options considered
1. **A section between the pour scene and the reviews, playing only when pressed (chosen).** The visitor has already seen the product, so the film supports the brand without delaying the purchase.
2. **A video in the hero.** Rejected (AI's recommendation): it competes with the 3D bottle and is too heavy for a phone's first screen.
3. **A footer link that opens the film.** Rejected as easy to miss.
4. **Stream the 30-second commercial from `brand-film/renders/` through a custom route, keeping one copy (the AI's first version).** Replaced the same day, before any commit, by the owner's choice below.
5. **Encode a smaller web copy.** Not possible in this session (no ffmpeg on the machine). Left as a next step.

### Final decision
Owner messages, 2026-12-15: "where can i add it in the websoite"; after the AI recommended option 1, "yes add the watch the film section"; then "insted add this vid Daily-Brew-Extended-60s.mp4 in the webite and move here in this older also"; then "push eveyrhting to the main with the ai logs".
- The 60-second cut was moved from `brand-film/renders/` to `static/film/Daily-Brew-Extended-60s.mp4` (137 MB, 1920 × 1080, 60.0 s). Flask's static route serves it and answers Range requests with 206, so the browser streams and seeks. The custom route of option 4 was removed.
- **Git LFS.** The file is over GitHub's 100 MB per-file limit, so to push everything as the owner asked, the AI stored `static/film/*.mp4` with Git LFS (`.gitattributes`). A copy without LFS objects (such as a source ZIP made without them) has a small pointer file instead, and the page then leaves the section out instead of showing a broken player.
- `templates/product.html` renders `<section id="film">` between `#pour` and `#reviews`, only when that file exists. The video has `controls`, `playsinline` and `preload="none"`, with no autoplay. Only the 80 KB poster (`static/film/poster.jpg`, the bottle-reveal styleframe at 1280 × 720) loads with the page. The no-JavaScript summary gets a link to the film.
- `music.js` stops the page's piano when any video or audio starts, so the film's soundtrack does not play over it.
- `frontend/src/film.css` styles a dark band that matches the benefits section. The bundle was rebuilt.

### Reasoning
Documented: the owner's messages above. The placement is the AI's reasoning, given in the options. The owner did not state a reason for the 60-second cut (unknown). The render has its index (`moov`) before the media data (`mdat`), so a browser can start playing before the whole file arrives.

### Trade-offs
- **Needs Git LFS.** A clone needs `git lfs` to get the film, and LFS storage and bandwidth count against the account's LFS quota. GitHub's source ZIP includes LFS files only if the repository setting "Include Git LFS objects in archives" is on.
- **Heavy on mobile data once played** (about 18 Mbit/s). A web encode of about 10–15 MB would be kinder.
- **Re-rendering puts it back in `renders/`.** `brand-film/scripts/finish.sh` writes the 60-second cut to `renders/`; move it again after a re-render.
- **Measured code unchanged.** `brew.py`, `routing.py`, `retrieval.py`, `baseline.py`, `provider.py`, `catalog.py`, `evaluate.py`, `kb/` and `eval/` are untouched.

### Evidence
- `test_storefront.Film` (4 tests, using a 2 KB stand-in file): the section sits between pour and reviews with `preload="none"` and no autoplay; the static route answers a byte range with 206; with no file, or only an LFS pointer, there is no section. Full suite: 229 tests OK with Flask, 31 skipped without it.
- Headless Edge at 1440 × 900 against the local server, 2026-12-15: before play the only film request was the poster; after `play()` the video loaded (1920 × 1080, 60.00 s) and advanced. The 30-second version of the section was also checked at 375 × 812.

### How the owner can explain it
"The film sits after the pour scene, once people have seen the product. Nothing downloads until you press play, and Flask's static route streams it in pieces, so people can skip around."

### Possible interviewer follow-up
**Q: Why not autoplay it in the hero?**
Suggested answer: the hero is the interactive 3D bottle, and a large autoplaying video would slow the first screen on a phone. Visitors who want the film press play.

## ADR-060 — Move the tests into tests/ and START-HERE.md into docs/

- **Date:** 2026-12-15
- **Phase:** Phase 5
- **Category:** Git and development workflow
- **Status:** Accepted
- **Decision maker:** Owner (the cleanup and its rules); AI (the plan and the edits)
- **Related files:** [tests/](tests/), [docs/START-HERE.md](docs/START-HERE.md), [tools/check_starter.py](tools/check_starter.py), [prompts/00-START.md](prompts/00-START.md), [prompts/KICKOFF.txt](prompts/KICKOFF.txt), [AI_NOTES.md](AI_NOTES.md), [docs/IMPLEMENTATION.md](docs/IMPLEMENTATION.md), [docs/HANDOFF.md](docs/HANDOFF.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-060" -- DECISIONS.md`)

### Problem
The owner found the repository root "too full": 29 tracked files, 11 of them `test_*.py`. Which files can move without weakening a protection or the published benchmark?

### Options considered
1. **Move the tests into `tests/` and `START-HERE.md` into `docs/` (chosen).**
2. **Delete the tests.** Not taken: the owner chose to move them, keeping every test and assertion.
3. **Move the application modules into a package.** Rejected: `evaluate.py` fingerprints `baseline.py`, `provider.py`, `brew.py`, `routing.py`, `retrieval.py`, `catalog.py` and `evaluate.py` by their root paths (`CODE_FILES`), so moving them would no longer match the published run. `baseline.py`, `kb/` and `eval/` also stay where the brief and `tools/fixture-lock.json` put them.

### Final decision
The owner approved the cleanup on 2026-12-15 with written rules: move the tests into `tests/`; move `START-HERE.md` into `docs/` only if no integrity check is weakened; remove generated `__pycache__` folders; archive the leftover kit ZIP and stray `results_baseline_calls.txt` outside the repository without deleting them; keep every module, benchmark file, result, fixture and required file; leave any file whose move would compromise reproducibility. The owner also corrected an attribution: `test_offline.py` came from the AI-assisted v2 starter kit, and the employer supplied the original baseline and the five seed facts.
- **Tests.** All 11 files moved unchanged except for paths: `ROOT` is now the parent of `tests/`, the test modules import one another as `tests.test_provider` and so on, and the docstring commands read `-m unittest tests.test_x`. `tests/__init__.py` makes the folder discoverable, so `python -X utf8 -m unittest` from the root still finds all 229 tests.
- **START-HERE.md.** Moved to `docs/`. `tools/check_starter.py` requires `docs/START-HERE.md` instead of the root copy (the same non-empty check at the new path). `test_offline.py` and `test_evaluate.py` already copy the whole `docs/` folder into their fixtures, so the file left their single-file lists. Its links now point up a level, and its first line no longer calls the kit "the employer's".
- **Links.** Markdown links to test files in AI_NOTES.md, DECISIONS.md and docs/IMPLEMENTATION.md now point into `tests/`; the kit prompts name `docs/START-HERE.md`. Plain mentions of a test's file name are unchanged, because the files keep their names.
- **Outside git.** Generated `__pycache__` folders were deleted (all ignored, none tracked). The kit ZIP and `results_baseline_calls.txt` moved from the parent folder to `../archive/`, checksums unchanged.

### Reasoning
Documented: the owner's rules above. The choice of what could move is the AI's, from the path dependencies listed in option 3.

### Trade-offs
- **Running one test file directly** (`python tests/test_brew.py`) no longer works, because the tests import each other through the `tests` package. Use `python -X utf8 -m unittest tests.test_brew`.
- **Historical text** in DECISIONS.md and the AI logs still says `START-HERE.md` where it quotes earlier messages.

### Evidence
- `python -X utf8 -m unittest` with Flask: 229 tests, OK, none skipped. `tools/check_starter.py` and `catalog.py --check` pass. `tools/report.py evidence/runs/run-20261214T140240Z` reproduces the README table.
- A link check of every tracked Markdown file outside the session logs: 310 relative links, none broken.

### How the owner can explain it
"The root keeps what the brief and the benchmark need at fixed paths. Tests moved into one folder, and nothing measured moved."

### Possible interviewer follow-up
**Q: Why not move the Python modules into a package too?**
Suggested answer: the evaluator fingerprints those files by path, so moving them would make the published run look like a different code version. Keeping them in place keeps the benchmark reproducible.

## ADR-061 — Run the offline checks in GitHub Actions

- **Date:** 2026-12-15
- **Phase:** Phase 5
- **Category:** Testing and reliability
- **Status:** Accepted
- **Decision maker:** Owner (the request and its rules); AI (the workflow and the checks)
- **Related files:** [.github/workflows/ci.yml](.github/workflows/ci.yml), [README.md](README.md), [brand-film/.gitignore](brand-film/.gitignore), [docs/HANDOFF.md](docs/HANDOFF.md)
- **Related commit hashes:** The commit that adds this entry (`git log -S "ADR-061" -- DECISIONS.md`)

### Problem
The owner asked for a final professionalism pass: a lightweight CI workflow on pushes and pull requests, on Python 3.11 and 3.14, with the pinned dependencies, the starter and catalog checks, all offline tests and a check that the published benchmark reproduces; no credentials, no model calls, read-only permissions, and no unnecessary media downloads.

### Options considered
1. **One workflow, one job, a two-version matrix (chosen).** Every check the README lists, in the order a reviewer would run them.
2. **Also check out the media.** Rejected: neither the site nor the tests read `brand-film/` (about 280 MB) or the 137 MB LFS film.
3. **Compare the published code hashes byte for byte.** Rejected after a finding: the run was made on Windows, where `provider.py` and `evaluate.py` had CRLF line endings, so the manifest holds the CRLF hashes of those two files, while git stores them with LF. Byte-for-byte comparison would fail on Linux although the code is the same text.

### Final decision
- `.github/workflows/ci.yml` runs on every push and pull request, `permissions: contents: read`, Python 3.11 and 3.14, no secrets. Actions are pinned to commit SHAs (checkout v7.0.1, setup-python v7.1.0), and the checkout does not keep the token.
- The checkout is a partial, sparse clone without LFS and without `brand-film/`. The film stays a pointer, so the page leaves its section out, as ADR-059 designed.
- Steps: install `requirements.txt` with `constraints.txt`; `tools/check_starter.py`; `catalog.py --check`; `python -m unittest`, which must end in a plain `OK` (any skip fails the job); then the benchmark check. That check compares each measured file with the run's hash in either line-ending form, compares the prompt hash, and checks that the README results table equals what `tools/report.py` computes from `evidence/runs/run-20261214T140240Z`.
- The README gets the CI badge, a contents line and a marked place for the walkthrough video URL. `brand-film/.gitignore` now also ignores the render intermediates `audio/out/`, `renders/poster/` and `public/reel/`.

### Reasoning
Documented: the owner's request. The line-ending tolerance is the AI's reasoning (option 3): it checks that the code text is unchanged without rewriting the published manifest.

### Trade-offs
- **Line endings are not checked.** A change that only converts line endings passes; any change to the text fails.
- **Media are not checked in CI.** The film and the brand-film renders are verified only locally.

### Evidence
- The steps were run locally from a fresh sparse clone of the commit on Python 3.11.9 and 3.14.5, then on GitHub after the push (see the Actions tab).

### How the owner can explain it
"Every push re-runs the same offline checks a reviewer would, on the oldest and newest Python I support, and proves the README table still comes from the published evidence."

### Possible interviewer follow-up
**Q: Why does the benchmark check accept CRLF?**
Suggested answer: the run was recorded on Windows, where two files had CRLF endings, so their recorded hashes are of the CRLF bytes. The check accepts either ending of the same text, which still catches any real code change.
