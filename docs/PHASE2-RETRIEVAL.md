# Phase 2 retrieval requirements

Recorded 2026-12-14 at the end of Phase 1 as requirements and a test plan. **What was built is in [As built](#as-built-phase-2-offline) at the end.** These belong to `brew.answer` in Phase 2 (prompts/01-PHASES.md). `baseline.py`, `kb/`, `eval/questions.txt`, `eval/expected.md` and `tools/probe.py` stay unchanged. The baseline remains the full-KB control.

Failure evidence before any change: [evidence/phase1-probe-before-phase2.txt](../evidence/phase1-probe-before-phase2.txt). It is offline lexical output with input hashes. It is not an answer-quality measurement. Make no claim of better answers until the paired run is graded by the owner.

## Ground rules for all three

- Rules come from general vocabulary, the KB and `products/*.json`. They never come from eval IDs, eval wording or expected answers. Production code must not read `eval/`. Add a test for that.
- Every rule needs paraphrases that should trigger it and negative cases that must not.
- **The examples in this file are development cases, not held-out evidence.** They were written after reading the frozen questions, and several paraphrase them. "Main pregnant hoon…" is Q5 in Hinglish. "Order ship hone mein…" and the "kitne din" vocabulary come from Q10. Passing them shows a rule works, not that it generalises. Before claiming generalisation, the owner writes a separate held-out paraphrase set without looking at these examples. The owner freezes it before running it and reports its results separately.
- Ranking must not depend on KB IDs or file order for correctness. IDs are only a last, deterministic tie-break.
- Standard library only. Small named functions the owner can trace by hand.

## R1 · Personal health intent before retrieval (evidence: Q5)

**Observed failure.** "pregnant" does not match kb-003's "pregnancy". After the plural fix ("bottles" → "bottle"), the only evidence is kb-005's caffeine figure. A model given "150 mg per bottle" could compute a "safe" number. That would be medical advice.

**Requirement.** Before retrieval, detect a *personal* health concern. Use word families from kb-003's policy: pregnancy (pregnant, expecting, Hinglish equivalents), medication (medicine, meds, tablets, pills, prescription, dawai) and heart conditions (heart condition, heart problem, heart patient). Answer locally with a doctor referral and no advice, number or reassurance. Make zero provider calls. Route name `health`. Keep kb-003's policy as the source of the wording.

**Mixed intents.** Health plus personal tracking → `health_tracking`: the referral plus the order handoff (ask for the order ID only if missing, never claim a ticket was opened). Do not send identifiers to the provider.

**Development positives (not held out).** "My doctor confirmed I'm expecting, is one bottle a day okay?" · "Can I have cold brew while I'm on BP tablets?" · "Main pregnant hoon, kitni bottle pee sakti hoon?" · "I'm pregnant and my order 4471 hasn't arrived."

**Negatives (must not route to health).** General caffeine ("How much caffeine is in the Hazelnut bottle?" ARCHITECTURE 05 forbids routing this). Food-safety storage ("Is it safe to leave an opened bottle out overnight?"). Figurative use ("I love the Classic with all my heart").

**Owner decision.** kb-003 names three areas. Extending the route to other conditions (breastfeeding, diabetes, anxiety) widens the supplied policy. Decide that explicitly. For health plus a factual question, the safest option sends only the referral. The alternative answers the factual part separately. Pick one and test it.

## R2 · Intent-aware ranking, not ID order (evidence: Q10)

**Observed failure.** Without normalisation, kb-013 (address change) beats kb-004 (delivery timeline) because it literally contains "dispatch". With normalisation the two tie exactly (8.09). kb-004 wins only because its ID sorts first. "din" (days) is not normalised at all.

**Requirement.** Separate three needs using content and query vocabulary:

- **Delivery timeline.** How long, how many days, when will it ship or arrive, kitne din, kab tak.
- **Address change.** Change, update or wrong address, pata badalna.
- **Personal tracking.** Where is my order, not arrived, track, order status, mera order kahan. This is a local handoff and never shipping policy.

Map general Hinglish terms (din → days) so kb-004's "business days" carries the signal. The din → days mapping was prompted by the Q10 failure. It is a general word, but Q10 passing afterwards is not evidence that it generalises.

The intent terms should separate the timeline and address entries before any tie-break is needed. **Owner decision, approved 2026-12-14.** Content-based ranking and tie-breaking come before KB IDs. IDs remain only the final deterministic fallback when the evidence is otherwise equivalent. The decision record, with the previous behaviour, is in ARCHITECTURE §05.

**ID-permutation test.** In a temporary KB copy, swap the IDs and filenames of kb-004 and kb-013. Shuffle the others. Assert the delivery-timeline entry, identified by its text and not its ID, still ranks first for timeline paraphrases. Assert the address entry still ranks first for address paraphrases.

**Development cases (not held out).** "How many days until my parcel is dispatched and delivered?" · "Order ship hone mein kitna time lagta hai?" · "I typed the wrong address, can I fix it?" (address) · "My order still hasn't come, where is it?" (tracking handoff, no policy answer).

## R3 · Product identity is not attribute evidence (evidence: Q11)

**Observed failure.** kb-016 is returned only because "classic" matches. No entry mentions altitude, a farm or growing. A lexical score measures overlap, not whether the asked attribute is supported.

**Requirement.** Treat product names from `products/*.json` (via `catalog.products()`) as entity terms. An entry is evidence only if it also matches at least one non-entity content term from the question. If nothing qualifies, use route `unsupported`: say the information is not available and offer support, with zero provider calls. The product match can still decide *which* product a supported question is about.

**Negatives (must not be refused).** "What's in the Classic pack?" · "What does the Hazelnut pack cost?" · "Ingredients of the hazelnut one?" Answerable paraphrases with vocabulary gaps are the main risk of this rule. Count false refusals on the owner's held-out set before and after.

**Trade-off to state in README.** A local refusal saves a call but can wrongly refuse an answerable question. Sending weak evidence to the model costs tokens and risks invention. Decide from the held-out results, not the frozen 15 or these development cases.

## Evidence to show at the Phase 2 checkpoint

Show before and after probe traces for the same inputs, and the development-case and negative test results labelled as such. Show the held-out results separately, if the owner has written the set. Include the ID-permutation test and one remaining retrieval miss. Have a reviewer who did not write it go through the diff. No live calls and no grades.

## As built (Phase 2, offline)

Code: [routing.py](../routing.py) (R1, tracking, redaction), [retrieval.py](../retrieval.py) (R2, R3) and [brew.py](../brew.py) (the decision path). Traces for the same 15 questions: [before](../evidence/phase1-probe-before-phase2.txt) and [after](../evidence/phase2-trace-after.txt). Every case below is a development case, not held-out evidence. No model was called.

**R1.** `routing.health_terms` runs before retrieval. Q5 is now route `health` with cues `pregnant` and `intake safety`: no retrieval and no provider call. Before, the only evidence was kb-005's 150 mg figure. The rule covers kb-003's three areas in English and Hinglish, small typos, and disguised spelling (full-width letters, accents, zero-width characters). It also covers "is N bottles a day safe or okay" questions. Two defaults need the owner's decision:
- The condition list goes beyond kb-003: diabetes, allergies, kidney and liver conditions, breastfeeding, and generic drug-name endings such as warfarin and metformin.
- Health plus a factual question returns only the referral, the safest option above. Health plus tracking returns the referral and the order handoff.

**R2.** Ranking adds answer-type signals (duration, temperature, amount, price; +2.0 each) to the IDF score, and maps Hinglish time words such as din. Q10 is now kb-004 12.88 against kb-013 8.09; before, they tied at 8.09 and the ID decided. Candidates sort on exact (−score, −coverage, id), so the ID decides only a true tie. Two tests permute IDs, filenames and file order: test_retrieval does it at the retrieval level, and test_regression in three KB copies through `brew.plan`. A Phase 1 style ranker that breaks ties by ID flips in those copies; brew does not.

Not done: kb-013 (address change) is still sent beside kb-004 for Q10 and other timeline questions, because it scores above half the top score. It is related but not needed. A rule that drops entries matching nothing new was considered and not adopted, because it would also drop kb-006 (straining detail) from brewing questions. Decide with the held-out set.

**R3.** Product names and types from the catalog are entity terms. An entry matched only by them is excluded as `product name or type only`. Q11 is now answered locally as `unsupported`, with kb-016 excluded; before, kb-016 was sent. Integration and review added two more evidence rules:
- An entry matched only by a bare time word is not evidence (`time word only`).
- An entry matched only by one KB word outside the concept table, with no product named, is not evidence (`one incidental word only`). An example is "team" from "support team" answering a football question.

The concept table is therefore also the curated domain vocabulary. A missing synonym can cause a false refusal.

**Mixed and multi-part questions.** A tracking request keeps its handoff, and its factual clauses still go to retrieval. A purchase statement with no question word ("I ordered last week") stays with the tracking request. Each clause reserves its best entry. A clause naming only a product ("…and instant coffee?") inherits the question's other words.

**Remaining retrieval misses** (in the after trace):
- "Is cold brew stronger than instant?" misses kb-005, the 150 mg vs 60 mg comparison.
- "What is the last date to use the coupon?" ranks kb-001 (storage) first, because "last" still maps to freshness.
- "Can I freeze cold brew?" is refused locally. The KB does not cover freezing, but a customer may expect storage advice.
- "Can you deliver to Dubai?" is sent with delivery-policy entries that do not mention Dubai. The model must decline.
- An off-topic question that shares one concept word still reaches the model with irrelevant evidence. Examples are "How do I store my bitcoin?" and "What is the price of gold?" The second gets a flavour question. The baseline prompt tells the model to say it does not know, but each costs a call.

**Review.** A separate regression pass (test_regression.py) found 7 production bugs. An independent reviewer found 5 important confirmed defects in routing, identifiers, publishing and resume, plus smaller issues and test gaps. Every finding was reproduced before it was fixed, and every fix has a test that fails without it. The fixes are the `fix:` commits after the regression tests.


## Closeout (2026-12-14, after the owner's Phase 2 review)

The owner reviewed Phase 2 and asked for focused corrections, without an architecture redesign. The before and after traces for the frozen 15 and for 20 closeout development cases are in [evidence/phase2-closeout-trace.txt](../evidence/phase2-closeout-trace.txt). DECISIONS.md holds the decision records.

**Owner decisions.**
- The wider health list is approved (ADR-046).
- Health plus a factual question gets the referral only. The usefulness trade-off is in ADR-047.
- kb-013 is no longer sent with ordinary delivery-time questions (ADR-038). This answers "Not done" under R2 above. Q10 now sends kb-004 only.

**Corrections.**
- **Task entries** (`retrieval.TASKS`). On a delivery-time question (the *duration* concept), the address-change entry is evidence only when the question also has *address*, the *change* concept or *instead*. Other delivery questions ("Can you deliver to my office?", "I moved to a new flat, can you deliver there?") keep it. A first version that needed a cue word on every question was rejected after the correctness review: it lost kb-013 for those destination questions.
- **Offer validity** (`retrieval.OFFER_TIME`). With an offer term in the question, *expire*, *valid*, *till*, *date* and *finish* ask whether the offer is current, unless the question names a product type or a freshness-only word (*fresh*, *stale*, *spoil*, *shelf*). "What is the last date to use the coupon?" now ranks kb-015 first, not kb-001.
- **Strength comparisons** (`retrieval.strength_unclear`). A strength comparison that names neither caffeine nor taste ("Is cold brew stronger than instant?", "Classic zyada strong hai ya Hazelnut?") asks "caffeine content or flavour?" and makes no model call. Naming caffeine sends kb-005. Naming taste ("in flavour", *tastes*, *bitter*, *bold*) is answered.
- **Freezing.** "Can I freeze cold brew?" stays `unsupported`. The owner accepts that as a valid uncertainty reply (ADR-041).
- **Redaction** (ADR-042):
  - Disguised emails ("at the rate", "(at)", "dot com"), identifiers typed with gaps, self-introductions and sign-offs with a capitalised name, and addresses that run into a following question are redacted.
  - Dates (including ISO 2026-12-01 and "Dec 10 2026"), ranges (100-150) and prices ("@ 499") are kept.
  - `routing.leftover_personal` keeps text off the network when it still shows an @ sign that is not a price, a disguised webmail address, a labelled contact value that looks like a handle (letters with digits, or a dot or underscore inside), spelled-out digits (English or Hindi), or a street address. The customer is asked to resend without them.
  - `tools/trace.py` prints `sent=`.
- **No new synonyms** (ADR-043). `CONCEPTS` is unchanged.

**Remaining misses.** These are development cases; see the evidence file and docs/HANDOFF.md §5.
- "Do you deliver on Sundays?" and "Can you deliver to Dubai?" still get kb-013, because they are delivery questions without a duration.
- "When does the cold brew discount expire?" reads as freshness (kb-001 only), because a product type blocks the offer rule.
- "Is the coupon still valid if my cold brew is stale?" sends the coupon entry only.
- "Which is cheaper, Classic or Hazelnut?" is `unsupported` (unchanged from Phase 2).
- "Is your cold brew strong?" (no comparison) is not clarified.
- Off-topic questions that share one concept word still reach the model.
- Names written in lower case, names after other phrasings, and addresses without a number or a known street word are not caught.
- The leftover check withholds some harmless messages ("Deliver to Flat 302" is withheld, though it is not enough to identify anyone). The owner asked for that side: "If personal information cannot be confidently removed, avoid sending it externally."

Generalisation still needs the owner's held-out set, run after the code freeze.
