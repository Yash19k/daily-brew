# Content contract and editorial brief

The two product drafts are fictional. The Classic name, quantity, sale price and MRP are fixed. All other sample details should be checked for internal consistency. Use simple local original SVG bottle-and-pack illustrations. Maintain a consistent silhouette, separate flavour labels, no external hotlinks and no imported brand marks. Keep alt text consistent with the artwork.

## Review the ten drafted entries

Keep one JSON object per file in kb/. Use the supplied three keys and match the ID to the filename. Do not add a readme to kb/. Review every new fact with the owner. The following briefs informed the draft entries. They are planning assumptions, not verified statements about a real company.

| ID | Topic | Proposed fictional content boundary |
| --- | --- | --- |
| kb-006 | brewing | Explain filtering with a clean paper or cloth filter after steeping. |
| kb-007 | brewing | Explain basic instant cup preparation with hot water and stirring. |
| kb-008 | storage | Dry airtight storage for instant coffee and a dry spoon. |
| kb-009 | storage | How to reseal a bag of whole beans between brews. Keep kb-001 authoritative on duration. |
| kb-010 | caffeine | Explain that dilution alone does not remove the caffeine from the original serving. No personal intake advice. |
| kb-011 | products | Describe what whole beans require compared with instant coffee. |
| kb-012 | orders | Explain how to find the order reference in the confirmation message. |
| kb-013 | orders | Address changes go to support with order ID. Never promise a change after dispatch. |
| kb-014 | offers | How to enter a valid discount code before payment on the fictional store. The prototype has no checkout. |
| kb-015 | offers | A current coupon, if any, is displayed in the product-page offer banner. Do not guess a code or dates. |

## Generate two entries

Build kb-016 from Classic and kb-017 from Hazelnut. Both use topic products. Serialize a short factual sentence naming flavour, pack count, unit size, price, MRP and ingredients. Output deterministically with UTF-8 and a trailing newline. Do not import reviews or temporary promotions. Keep health, caffeine and storage values in their supplied KB entries. Assert FAQ values agree with kb-001 and kb-005 when editing products.

## Offer test oracle

For the supplied window, use a fixed offset of +05:30. At 2026-11-30T23:59:59+05:30 hide. At 2026-12-01T00:00:00+05:30 show. At 2026-12-31T23:59:59+05:30 show. At 2027-01-01T00:00:00+05:30 hide. Also test an equivalent UTC instant, eligible and ineligible products, disabled flag, missing dates, invalid order and a tab that becomes visible after expiry. Never extend a campaign automatically to make a demo look active. Use a clearly labelled test fixture if outside the live window.

## Retrieval debugging

Keep storage, caffeine, product identity, delivery policy and tracking separate. Use lexical normalisation for Hinglish and standard plurals. When a user refers to a specific flavour, rank the matching product above ambiguous siblings. If the query spans topics, reserve evidence for each before filling the top three. Avoid a fixed answer for every factual question. Test a query outside the benchmark to see whether the logic generalises.
