# Chat widget screenshots (ADR-056)

Captured on 2026-12-14 with headless Microsoft Edge over the DevTools protocol, against the storefront on `feature/chat-widget` with `CHAT_ENABLED=yes`. This set shows the redesigned panel and the safe Markdown rendering added at the owner's request (see ADR-056, "Update (owner request)"). **No live provider request was sent.** The launcher (kept outside the repo) did four things before starting Flask:
- pointed `provider.ENV_PATH` at a missing file, so the real `.env` was never read;
- removed every `PROVIDER`, `GEMINI_*`, `OPENAI_*` and `FREE_TIER_NO_BILLING` variable;
- refused every outbound connection except loopback;
- passed `load_dotenv=False` to Flask.

The server logs show no refused connection and no question text.

Two server modes were used:
- **No key** (what a reviewer without a `.env` sees). Local routes answer. A question that would need the model gets the fixed "AI answers aren't available" message, with no request.
- **Fake transport.** A synthetic key, and `provider.gemini_post` replaced by a fake that never opens a socket, as in `test_gemini.py`. The fake's reply says it is SYNTHETIC. It is written in the Markdown shape Gemini uses (a numbered list with bold names, bullets, italics and inline code) so the rendering can be checked. It reports 256 input tokens. A question containing "injection" gets a hostile reply instead: `SYNTHETIC **bold** then <script>…</script> <img src=x onerror=…>`.

| File | Viewport | Mode | What it shows |
| --- | --- | --- | --- |
| `chat-375-closed.png` | 375 × 812, 2×, touch | No key | The 56 px round chat button, clear of "Scroll to explore" and the flavour buttons |
| `chat-375-welcome.png` | 375 × 812, 2×, touch | No key | The opened panel: Brew Buddy header, welcome message, four suggested questions, the question box and the demo note |
| `chat-375-open.png` | 375 × 812, 2×, touch | No key | Local tracking answer with the "Answered locally, no AI call" label, then the no-key message ("Not answered by AI this time") for a storage question |
| `chat-375-typing.png` | 375 × 812, 2×, touch | Fake transport | The three-dot "typing…" state after a suggestion was sent (1.5 s of emulated latency), with Send disabled and the suggestions gone |
| `chat-375-markdown.png` | 375 × 812, 2×, touch | Fake transport | The SYNTHETIC Markdown reply rendered: bold names, a numbered list, bullets, *7 days* in italics and `BREW15` as code. No raw `**` is left. The asked question sits at the top of the list |
| `chat-1440-closed.png` | 1440 × 900 | No key | The "Ask Brew Buddy" button at the bottom right |
| `chat-1440-open.png` | 1440 × 900 | No key | The same two answers on desktop |
| `chat-1440-hazelnut-welcome.png` | 1440 × 900 | Fake transport | The welcome state on Hazelnut: the widget takes the flavour's accent and ink |
| `chat-1440-hazelnut-open.png` | 1440 × 900 | Fake transport | The Markdown reply on desktop with the "AI answer · 256 input tokens" label |
| `chat-320-rate-limit.png` | 320 × 640, 2×, touch, reduced motion | No key | A local health answer, then the sixth question in a minute, refused with the friendly limit message |

`checks-nokey.json` and `checks-fake.json` are the raw outputs of the checks below.

Checks made in the browser, observed rather than assumed:
- **Keyboard.** Real Tab presses from the top of the page reach the chat button last, after the 32 page stops (listed in `checks-nokey.json`).
  - The button shows the page's 3 px focus outline (`:focus-visible`).
  - Enter opens the panel and puts focus in the question box. Tab then reaches Send.
  - Esc closes the panel and returns focus to the chat button. Reopening keeps the conversation.
  - The panel is non-modal: Tab past Send leaves it. Esc with focus outside it closes it and leaves focus where it was.
  - A suggested question can be sent with the keyboard (Enter on the focused suggestion).
- **Markdown.** The rendered reply holds 3 `strong` elements, 2 list items in an `ol`, 2 in a `ul`, 1 `em` and 1 `code`. No `**` is left in the text.
- **Injection stays text.** The hostile reply shows its `<script>` and `<img onerror>` as visible characters. Only the real `**bold**` became bold. There are no `script` or `img` elements in the conversation, and `window.__pwned` stays unset.
- **Waiting state.** During a request the list shows three dots and "Brew Buddy: typing…", Send is disabled and the form has `aria-busy="true"`. Afterwards Send is enabled again and focus is back in the question box.
- **Scroll.** After a long reply the list scrolls so the asked question sits 12 px below the top, and the reply reads from its start.
- **Sizes.** Chat button 192 × 52 px on desktop and 56 × 56 px on phones. Close 44 × 44, suggestions 44 px tall, question box 48 px tall, Send 48 × 48.
- **Overflow.** At 320, 375 and 1440 px the document's `scrollWidth` equals the viewport width: with the panel closed, open on the welcome state, open with answers and with the Markdown reply. The open panel spans 8–367 px at 375 and 8–312 px at 320.
- **Reduced motion.** With `prefers-reduced-motion: reduce` the panel's animation is `none`; otherwise it is `bc-rise`.
- **Console.** No errors or warnings in either mode.
- **Unchanged page when off.** With the flag unset, `no`, `1` or `true`, the rendered Classic, Hazelnut and fixture-clock pages are byte-identical to `main` (`01f2ca6`), and `POST /api/chat` returns the same 404. The rebuilt `static/dist/app.js`, `app.css` and every lazy chunk are byte-identical to `main`. Only `build-stamp.json` changed, and `chat.js` and `chat.css` were added.

Not checked: a live Gemini answer (the owner tries that), a physical phone, screen readers, text zoom, and Firefox or Safari.

Chromium refuses some local ports outright (5060 and 5061 are SIP ports and give `net::ERR_UNSAFE_PORT`), so the check servers ran on 5066 and 5067.
