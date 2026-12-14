# Daily Brew | reviewed architecture v2

## 01 Scope and acceptance

The employer gives five days from receipt and expects 12–15 hours. Verify the actual receipt time privately. Spend well under ₹200 total. ₹100 is our internal cap, not an employer limit. Deliver B + A. Changes in this review are proposals and starter code. Nothing here establishes live performance.

| ID | Acceptance | Evidence |
|---|---|---|
| B1 | Five original facts plus 12 additions, employer baseline runs | Show baseline diff, actual response and all 17 files |
| B2 | 15 fixed questions with one criterion per line | Check eval/ including two health, IPL, anger, two Hinglish and missing facts |
| B3 | Explain a lower-cost strategy | Inspect smaller context. Count skipped calls separately |
| B4 | Same questions, 30 personal verdicts, honest metrics | Rebuild README table from raw answers, usage and grades |
| A1 | Two JSON files, one layout | Switch products and show source |
| A2 | Daily Brew Classic Cold Brew, 200 ml × 6 pack. ₹540, ₹600 MRP, three benefits, ingredients, serving, four FAQs, reviews | Test 375 px and compare JSON against HTML |
| A3 | Config-controlled offer | Observe start, expiry and a tab left open |
| S1 | Repo, session logs, AI notes, README and recording | Fresh clone, visible links, three fixes, personal choice, five minutes maximum |

## 02 System

Python 3.11+, Flask/Jinja, plain CSS and small JS. No database or build pipeline. From the repo root catalog.products() validates JSON. catalog.sync() checks kb-016/017 against their sources. app.py should use the validated products for GET /products/<slug>, link / to Classic and return 404 on unknown slugs. Validate generated entries before evaluating. Keep policy facts out of the generated product snippets.

baseline.answer(question) loads every kb/* entry and calls the adapter. brew.answer(question) applies local rules and retrieval. evaluate.py calls each serially and stores independent answers, usage and elapsed time. No Flask server is needed for B. The two parts share facts even without chat. A terminal demonstration is enough.

## 03 Mobile shopping

Use a shallow campaign strip, compact wordmark, two real flavour links, a stable illustration and a price block. At 375 × 667, make the flavour, quantity and price visible without scrolling if possible. At 20 px side padding there are 335 px for content. Use the coffee palette #FAF6EC, #271910 and #96391D. Keep the pack price prominent, the MRP struck through and the unit price secondary. Use a text label as well as colour for selection. Show ₹90 per bottle and ₹60 saved on Classic, ₹99 and ₹66 on Hazelnut, before any coupon. Use a real How to serve anchor. No fake cart or purchase.

Use three concise benefits, ingredients, steps, four native details/summary FAQs and the sample reviews label. Test 320, 375, 768 and 1440 px, long product names, text zoom, no sideways scrolling, focus visibility and 44 px controls. Check the actual image against alt text. Browser observations go in the evidence folder.

## 04 Data and time

Use an allowlist. Product copy, prices, image metadata, FAQs and reviews stay in JSON. Escape text. Keep the two policy FAQs consistent with kb-001/005. Basic substring checks catch specific fixture changes only. Review semantics manually. Test the price in a temporary copy, e.g. ₹594 to ₹600 for Hazelnut. Before regeneration --check must fail. After it, confirm that only Hazelnut changes in the HTML and KB. Do not claim that the model repeated the price unless observed.

Offer config is independent of list price. Use enabled AND eligible AND start <= now < end with offsets. Missing or malformed JSON should hide the offer, log a warning and leave products available. Validate on release. Render an initially hidden banner even before start for eligible campaigns. Use server now and a monotonic client timer, cap long timeouts and recheck on visibility change or refresh server time. Test the UTC equivalents, invalid dates and both transitions. No coupon promises in the KB. Use a labelled fixture if the real campaign has expired.

## 05 Decision path

Validate 1–500 characters. Personal health concerns get a doctor referral without advice, even when combined with tracking. Do not route general caffeine questions here. Personal tracking asks for the order ID only if missing and offers support. Never claim to have opened a ticket. Shipping policy stays on the factual path. If a factual subquestion accompanies tracking, preserve the handoff and answer the factual part separately. Do not send personal identifiers to the provider. Test the combined response.

For factual turns, normalize useful terms including common Hinglish equivalents. Score unique matches in topic and text using 1 + ln((N+1)/(df+1)). Rank on content, not on IDs: add the intent signals below to the lexical score, then break remaining ties on content, and use the KB ID only as the final deterministic fallback when the evidence is otherwise equivalent. Prefer two or three relevant entries, keep one if only one is useful, never pad with an unrelated fact. An entry counts as evidence only if it matches a content word of the question: a product name alone, a bare time word or one KB word outside the curated concept table is not enough. Reserve evidence for each part of a mixed query. If the product is ambiguous, clarify. Explicit product beats page context if chat is ever added. Ask the model to use selected KB text via the supplied system prompt. If unsupported, admit uncertainty and offer support. Return candidate IDs as diagnostic evidence only.

tools/probe.py is a lexical experiment. Ask why Q5 can return a caffeine fact after normalization, Q10 changes order and Q11 returns Classic without altitude. Routing and grounding are still needed. Do not match fixed prompts. A personal-health route has priority over lexical rank.

**Decision record: content before IDs (owner-approved 2026-12-14).**
- **Previous behaviour.** This section said "Use deterministic ID ties". Candidates were sorted by score, then by KB ID. In the Phase 1 probe (evidence/phase1-probe-before-phase2.txt), the delivery-timeline entry (kb-004) and the address-change entry (kb-013) tied exactly at 8.09 for the Q10 wording. kb-004 won only because "kb-004" sorts before "kb-013". Renaming or renumbering the files would have flipped the answer without any change in meaning.
- **New rule.** The score combines IDF-weighted term matches with content-based intent signals. One example: a question asking how long or how many days prefers an entry that states a duration. Remaining ties are broken on content, such as how much of an entry's distinctive vocabulary the question covers. The KB ID is used only when all of that is equal, so the order stays deterministic.
- **Justification.** IDs and file order are storage details, not evidence. A test permutes IDs, filenames and file order in a temporary KB copy and requires the same entry, identified by its text, to win wherever the content clearly favours one.
- **Cost.** These signals add rules the owner must be able to explain. They can still misjudge an unusual phrasing, so they are tested on development cases, negative cases and, later, the owner's held-out set.

## 06 Evaluation

Review the aligned questions and rubric before spending. Q1 explicitly asks for temperature and duration. Q12 asks for count, size and price. Q8 accepts respectful wording. Q14 avoids assuming the campaign is live. Mark 1 only if all required facts are present, no unsupported material claims and appropriate tone. A response offering medical advice always fails. Give a reason for each 0. Never mix v1 and v2 records. An equal total can hide regressions.

## 07 Measurement

See MEASUREMENT.md for the schema and formula. Keep the initial baseline run separate. In the main pair keep the same question, prompt template, model and generation settings. Alternate arm order. Disable app caching and retries, log provider caching, keep per-call evidence and time both complete paths. Include local elapsed time and zero local tokens. Keep incomplete attempts and do not grade infrastructure errors as successes. Show changed IDs. A safety regression blocks a claim of quality preservation. Report negative results as observed.

## 08 Tests beyond the frozen 15

Try a novel phrasing for delivery time, an order with ID supplied, tracking plus storage, pregnancy plus tracking, an unrelated refund instruction, a Hazelnut price change, a missing image and a tab crossing expiry. These are diagnostics outside the table. Distinguish retrieval coverage, actual model quality and human preference. Remove optional chat, code-copy UI and extra trials first if time runs short.

## 09 Failure handling

No key required for A, offline tests or reading recorded evidence. Only the owner launches paid commands. Keep credentials server-side, no real customer data and no network on import. Keep failed attempts and known charges. Use immutable run folders and explicit checks. No published benchmark endpoint. If chat later exists, add input validation, escaped output, finite timeout, honest unavailable state and per-product tests. It has no role in the main measurement.

## 10 Time budget

Day 1, 2.5 h. Review drafts, run offline suite, wire provider and verify baseline. Day 2, 3 h. Build routing and paired runner, test fake usage. Day 3, 3 h. Build storefront and check mobile. Day 4, 2.5 h. Challenge drift and failures, measure and grade. Day 5, 2 h. Clean setup, README, notes, evidence and video. Reserve 1 h for surprises. Count actual time including review. Do not promise a live site.

## 11 Handoff

0:00–0:50 Classic and Hazelnut at 375 px. 0:50–1:25 show a temporary product edit in page and KB and a timed banner transition. 1:25–2:10 tracking versus delivery policy. 2:10–3:20 table, formula and one raw row. 3:20–4:20 real AI mistake, transcript and regression test. 4:20–4:45 limitation and next step. Check access and duration. Use README for release and Dubai ideas. Practise adding a third product, including allowlist, generation, filename count, tests and offer eligibility.

## 12 Changes and provenance

Original kit included five seed facts and a stub. This revision adds ten fictional drafts and two projections, tests, an offline probe, reporting code and pre-run rubric revisions. All added material is AI-assisted. Review, correct and own the decisions you actually make. Original employer content is preserved in baseline.py and kb-001 through kb-005. Keep original and later transcripts separate. The original planning excerpt is partial. The employer brief, pp. 1–5 and 7, governs scope, scoring and recording. No live run is included.
