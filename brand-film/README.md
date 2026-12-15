# Daily Brew — *A World Inside Every Drop*

A 30-second cinematic commercial for Daily Brew cold brew, built entirely in code
inside this repository, with a 60-second extended cut. The film was made without
changing the storefront: it lives in `brand-film/` and reuses the site's own bottle,
label artwork, ingredient models, pour scene, fonts and live pages. Since ADR-059 the
storefront shows the 60-second cut in its own section; that file now lives in
`../static/film/` (move it there again after a re-render).

## Deliverables (`renders/`)

| File | What it is |
|---|---|
| `Daily-Brew-Commercial-30s.mp4` | **The commercial.** 30 s, 1920 × 1080, 30 fps (900 frames), H.264 High, Rec.709, AAC 48 kHz stereo, −14 LUFS / ≤ −1 dBTP |
| `Daily-Brew-Extended-60s.mp4` | Moved to `../static/film/` for the storefront (ADR-059). 60 s extended cut (1800 frames), same specs; every scene at full length |
| `Daily-Brew-Reel.mp4` | 15 s vertical reel, 1080 × 1920, footage re-rendered at 3840 × 2160 and scaled down, type re-set for 9:16 |
| `Daily-Brew-Hero-Loop.mp4` | 8 s seamless loop for a website hero (frame 240 = frame 0), silent |
| `Daily-Brew-Web.webm` | Silent, optimised VP9 version of the commercial that loops seamlessly (it starts 0.5 s in, so its last frame leads back into its first) |
| `Daily-Brew-Poster.png` | 3840 × 2160 poster frame |
| `Daily-Brew-Music.wav`, `Daily-Brew-SFX.wav`, `Daily-Brew-Mix.wav` | 48 kHz / 24-bit stems of the extended cut; music + SFX sum to the mix |
| `styleframes/` | Review frames for every scene |

### The 30-second commercial

The commercial is cut from the rendered film; picture and sound share one edit list
(`CUT` in `scripts/finish.sh`), and every cut lands on a beat of the 120 BPM score
(sound joins use 25 ms equal-power crossfades, so no click and no drift).

| Commercial | Taken from the film | Scene |
|---|---|---|
| 0:00–0:04 | 0:00–0:04 | 01 The drop — GOOD MORNING. |
| 0:04–0:06 | 0:05–0:07 | 02 The coffee universe — IT STARTS / WITH A BEAN |
| 0:06–0:08.5 | 0:16.5–0:19 | 04 Slow brewed — SLOW / BREWED |
| 0:08.5–0:13.5 | 0:21–0:26 | 05 Bottle reveal — the bean burst on the drop, lands as the storefront hero |
| 0:13.5–0:18 | 0:27.5–0:32 | 06 Two flavours — CLASSIC. / HAZELNUT. |
| 0:18–0:21 | 0:34.5–0:37.5 | 07 The perfect pour — ICE. POUR. ENJOY. |
| 0:21–0:22 | 0:41.5–0:42.5 | 08 The six-pack |
| 0:22–0:25 | 0:47–0:50 | 09 The real website |
| 0:25–0:30 | 0:55–1:00 | 10 Final brand moment — DAILY BREW., Slow brewed. Worth the wait., EXPLORE THE 6-PACK |

To re-cut it, edit `CUT` (seconds of the 60 s film, `start:end`, comma separated; keep
starts and ends on half-second beats) and run `bash scripts/finish.sh`. Nothing is
re-rendered.

## The idea

*A world inside every drop.* The film opens on a single drop of cold brew holding a
tiny, inverted copy of the sunrise-over-hills printed on the label. Everything that
follows happens inside that illustration: a coffee landscape, a machine that brews
time, coffee blooming in cold water, the bottle, the two flavours, the pour, the
six-pack, and finally the real website. The circle is the connective tissue: drop →
ripple → sunrise → portal → glass rim → bottle cap → flavour button → sun mark. The
last frame is the first frame again, so both cuts can loop.

This table follows the 60 s extended cut; the commercial keeps
every scene except 03 (the brewing machine), shortened.

| Time | Scene | Transition out |
|---|---|---|
| 0:00 | 01 The drop — macro drop, slow-motion crown, ripple becomes the sun, GOOD MORNING. | through the sun (iris) |
| 0:04 | 02 The coffee universe — grounds, cold-brew river, woodcut ridges, IT STARTS / WITH A BEAN. | the bean's crease tears open |
| 0:09 | 03 The impossible brewing machine — seesaw, gear, blocks, dial, water up a tube, split-flap GOOD THINGS → TAKE TIME. | water rises over the lens |
| 0:15 | 04 Slow brewed — coffee blooms in cold water and gathers into SLOW / BREWED. | extraction darkens the frame |
| 0:20 | 05 The bottle reveal — beans hold the bottle's shape around a rising spiral, burst on the drop, macro cuts, lands as the storefront hero | identical frame |
| 0:26 | 06 Two flavours — circular portal Classic → Hazelnut, split worlds, CLASSIC. bounces, HAZELNUT. rolls | an ice cube hits the lens |
| 0:33 | 07 The perfect pour — slow-motion ice, cap twisted off, pour, top-down "sun" of ice, ICE. POUR. ENJOY. | glass rim → bottle cap (match cut) |
| 0:39 | 08 The impossible six-pack — one bottle per beat, a sunrise from above, the storefront's pack formation | into the label |
| 0:44 | 09 From product to website — the label's sunrise separates into layers, becomes the site, then the real site: drag, Hazelnut, six-pack quantity, ingredients, serving | headline flies past the lens |
| 0:55 | 10 Final brand moment — Classic + Hazelnut, sun mark, DAILY BREW., Slow brewed. Worth the wait., EXPLORE THE 6-PACK; a drop falls and becomes frame one | loops |

## How it is made

* **Remotion** is the master timeline (`src/Root.tsx`, `src/Film.tsx`); every frame is a
  pure function of its number, so renders are deterministic.
* **One WebGL engine** (`src/engine/core.js`, three.js 0.180 — the site's version)
  draws each scene into an off-screen buffer; a compositor pass handles transitions
  (iris, liquid rise, crack, dissolve, type fly-through), film grain, printed-paper
  fibre and vignette.
* **Brand assets are reused, not redrawn.** `src/brand/` holds byte-for-byte copies of
  `frontend/src/bottle.js`, `artwork.js`, `ingredients.js` and `print.js`, plus
  `products/*.json`. The bottle shader, the 3072 × 1536 label, the beans, hazelnuts and
  ice are the storefront's own. Scene 07 is built on `pour.js`'s tumbler, drink, stream
  and splash shaders. The only additions are wrappers in `src/engine/materials.js`
  (a light-sweep and dimmer injected at the end of the bottle shader, and the sRGB
  encode the ingredient shaders need inside render targets).
* **The hero matches the live site exactly**: `scripts/capture-site.mjs` captured the
  storefront's own background, headline, header and UI as transparent layers
  (`public/site/`), and the film's bottle uses `stage.js`'s camera and pose maths.
* **The website footage is real** (`public/web/`): the Flask storefront driven by
  Playwright on a fake clock, one frame every 1/30 s, with all CSS and Web Animations
  pinned to the same clock. Flavour switching, the scroll-built six-pack, the quantity
  total and the pour run at true speed. The cursor is drawn by the film from the
  recorded path.
* **All lettering is real font rendering** (Anton, Fraunces, DM Sans, Caveat — the
  site's packages). No AI image or video generation was used anywhere.
* **Audio** (`audio/score.py`) is synthesized from oscillators, noise and filters:
  a 120 BPM D-major funk on the storefront's own `music.js` chord world, ~150 sound
  effects placed on the picture timeline and panned to the action, a three-note sonic
  logo (low bean thud, bright glass clink, warm Rhodes D). `audio/master.py` masters to
  −14 LUFS, true peak ≤ −1 dBTP.

## Rendering

Requirements: Node 20+, Python 3.11+ with `numpy scipy soundfile pyloudnorm`, ffmpeg,
Google Chrome, and the storefront running (`python -X utf8 app.py`) for captures.

```bash
cd brand-film
npm install
npm run studio                      # preview and scrub in Remotion Studio

# 1. (only if the site changed) re-capture the website
DAILY_BREW_OFFER=offer-off.json python -X utf8 ../app.py   # see note below
node scripts/capture-site.mjs http://127.0.0.1:5000 public/web

# 2. picture: the film in scene-sized chunks (re-render one chunk with: node scripts/render.mjs 4)
node scripts/render.mjs              # 1920 x 1080
SCALE=2 node scripts/render.mjs      # 3840 x 2160, on a machine with a GPU

# 3. sound
node scripts/export-timeline.mjs && python3 audio/score.py && python3 audio/master.py

# 4. assemble every deliverable
bash scripts/finish.sh
```

## Notes and limitations

* **Resolution.** The production machine had two CPU cores and no GPU (software
  WebGL), so the films are rendered natively at 1920 × 1080 (the brief's minimum),
  with no upscaling. The project is resolution-independent: `SCALE=2` renders
  3840 × 2160 natively. The poster and the reel's footage were rendered at 3840 × 2160.
* **References.** The reference films could not be played from the production
  environment; only their pages' titles and descriptions were readable. The film
  follows the principles the brief lists (2D/3D integration, temperature and texture
  contrast, motivated transitions, alternating fast/slow, kinetic typography) and
  reproduces nothing from them.
* **No AI footage.** No image or video generation service was available or used.
  Everything is procedural 3D, shaders, real site captures and synthesized audio.
* **Offer banner.** The live site shows a time-limited "BREW15" banner. The captures
  were made with the offer disabled (a copy of `config/offer.json` with
  `"enabled": false`), so the film does not date. Nothing else on the site was altered.
* **Label fonts.** `artwork.js` uses Arial Black and Arial; on Linux these resolve to
  Archivo Black and Liberation Sans (metric-compatible). On Windows the label renders
  with the original fonts.
* **Tasting notes vs ingredients.** Tasting notes are always set in handwriting and
  labelled as notes; ingredients are set separately in plain type. Classic is never
  shown with chocolate, caramel or almond objects.
* **Six-pack.** No retail pack exists in the repo, so the film shows six individual
  bottles in the storefront's own pack formation (`stage.js`).
* **Quantity.** The website demonstration adds one pack (1 → 2, Total ₹1,188).
