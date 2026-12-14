# Phase 3 storefront screenshots

Captured on 2026-12-14 with headless Microsoft Edge against `python -X utf8 app.py` (Flask, port 5000), using the live offer config (`BREW15`, inside its window).

| File | How it was captured | What it shows |
| --- | --- | --- |
| `*-1440x900-first-screen.png` | Direct 1440 × 900 window | Desktop hero with the 3D bottle, offer banner, flavour switch and price |
| `*-375x812-first-screen.png` | DevTools-protocol mobile emulation, 375 × 812 at 2× with touch | Phone hero with the 3D bottle; flavour, pack size and price above the fold |
| `hazelnut-375-no-javascript.png` | The same emulation with scripts disabled | The `<noscript>` product summary |

Checks made in the browser, observed rather than assumed:
- **Overflow.** At 375 px both products have document `scrollWidth` 375, so there is no sideways scroll. At 320 px the scroll width also equals the viewport.
- **Console.** No errors or warnings on either product at 375 or 1440 px.
- **Offer.** With the labelled fixture clock (`DAILY_BREW_NOW`), the banner goes from hidden to shown at 2026-12-01 00:00 +05:30, and is removed at 2027-01-01 00:00 +05:30.
- **Flavour switch.** Clicking Hazelnut changes the URL to `/products/hazelnut`, the title, the price to ₹594 and the saving to ₹66.
- **Keyboard.** Sixteen real Tab presses visit the skip link, wordmark, four nav links, the music button, View 6-pack, both flavour buttons, Scroll to explore, the rotate handle, the pack's flavour buttons, the quantity stepper and Explore ingredients, in that order. Each has a visible 3 px outline. The buttons are at least 44 px tall.
- **Music.** After a tap the audio context is `running` and notes are scheduled (24 oscillators in 2.5 s). Tapping a flavour adds notes, and tapping again suspends the context. Nobody has listened to the sound itself.

Not checked: a physical phone, screen readers, and text zoom.
