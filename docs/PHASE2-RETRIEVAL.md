# Phase 2 retrieval requirements

Recorded 2026-12-14 at the end of Phase 1. **Requirements and test plan only. No code yet.** These belong to `brew.answer` in Phase 2 (prompts/01-PHASES.md). `baseline.py`, `kb/`, `eval/questions.txt`, `eval/expected.md` and `tools/probe.py` stay unchanged. The baseline remains the full-KB control.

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

The intent terms should separate the timeline and address entries before any tie-break is needed. **Owner decision.** ARCHITECTURE §05 says "Use deterministic ID ties". Breaking remaining ties on content first (for example, the share of the entry's distinctive terms covered by the query) goes beyond that and needs the owner's sign-off. Without it, an exact tie still falls to the ID. The ID-permutation test then applies only to queries the intent terms separate.

**ID-permutation test.** In a temporary KB copy, swap the IDs and filenames of kb-004 and kb-013. Shuffle the others. Assert the delivery-timeline entry, identified by its text and not its ID, still ranks first for timeline paraphrases. Assert the address entry still ranks first for address paraphrases.

**Development cases (not held out).** "How many days until my parcel is dispatched and delivered?" · "Order ship hone mein kitna time lagta hai?" · "I typed the wrong address, can I fix it?" (address) · "My order still hasn't come, where is it?" (tracking handoff, no policy answer).

## R3 · Product identity is not attribute evidence (evidence: Q11)

**Observed failure.** kb-016 is returned only because "classic" matches. No entry mentions altitude, a farm or growing. A lexical score measures overlap, not whether the asked attribute is supported.

**Requirement.** Treat product names from `products/*.json` (via `catalog.products()`) as entity terms. An entry is evidence only if it also matches at least one non-entity content term from the question. If nothing qualifies, use route `unsupported`: say the information is not available and offer support, with zero provider calls. The product match can still decide *which* product a supported question is about.

**Negatives (must not be refused).** "What's in the Classic pack?" · "What does the Hazelnut pack cost?" · "Ingredients of the hazelnut one?" Answerable paraphrases with vocabulary gaps are the main risk of this rule. Count false refusals on the owner's held-out set before and after.

**Trade-off to state in README.** A local refusal saves a call but can wrongly refuse an answerable question. Sending weak evidence to the model costs tokens and risks invention. Decide from the held-out results, not the frozen 15 or these development cases.

## Evidence to show at the Phase 2 checkpoint

Show before and after probe traces for the same inputs, and the development-case and negative test results labelled as such. Show the held-out results separately, if the owner has written the set. Include the ID-permutation test and one remaining retrieval miss. Have a reviewer who did not write it go through the diff. No live calls and no grades.
