import * as T from 'three'
import { staticFile } from 'remotion'
import { heroStage } from './hero.js'
import { screenLayer, quad, placeQuad, shaderQuad, NOISE_GLSL } from '../engine/layers.js'
import { canvasTexture } from '../engine/text.js'
import { loadImage } from '../engine/assets.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, TAU, rng } from '../engine/util.js'

// SCENE 09 — FROM PRODUCT TO WEBSITE (frames 1320–1662)
// 1320–1410  in-engine: dive into the printed label, the sunrise panel
//            separates into parallax layers and dissolves into the site's
//            dawn; logo, headline, bottle, props and UI settle into the
//            exact storefront first screen.
// 1404–1656  the real website, captured frame by frame on a fake clock
//            (scripts/capture-site.mjs), staged full-frame with a branded
//            cursor: drag the bottle, choose Hazelnut, scroll to the
//            six-pack, add packs; then two editorial cuts.
export const TAKES = { a: { from: 1404, n: 190 }, b: { from: 1592, n: 36 }, c: { from: 1622, n: 36 } }

// Label panorama layers, drawn with artwork.js's own hill formula
function labelLayers() {
  const R = rng(98)
  const make = (draw) => { const c = document.createElement('canvas'); c.width = 3072; c.height = 1536; const g = c.getContext('2d'); g.translate(1536, 0); draw(g); return canvasTexture(c) }
  const hill = (x, i) => 1047 + i * 63 + 49 * Math.sin(x * .009 + i * 4) + 36 * Math.sin(x * .0042 + i) + Math.sin(x * .033 + i) * 7 + Math.sin(x * .115 + i) * 2
  const ink = '#24140e', paper = '#f9ecd3'
  const tones = ['#df884c', '#b64215', ink]
  const paperT = make(g => { g.fillStyle = paper; g.fillRect(-1536, 0, 3072, 1536) })
  const sunT = make(g => { g.fillStyle = '#d54818'; g.beginPath(); g.arc(0, 1074, 144, 0, TAU); g.fill() })
  const hills = tones.map((tone, i) => make(g => {
    g.beginPath(); g.moveTo(-1536, 1536)
    for (let x = -1536; x <= 1536; x += 3) g.lineTo(x, hill(x, i) + R() * 4)
    g.lineTo(1536, 1536); g.closePath(); g.fillStyle = tone; g.fill()
    if (i === 2) {
      g.fillStyle = ink
      for (let x = -1528; x < 1536; x += 11) { const y = hill(x, 2), h = R() ** 3 * 63; g.beginPath(); g.moveTo(x - 7, y + 8); g.lineTo(x, y - h); g.lineTo(x + 8, y + 7); g.fill() }
      g.strokeStyle = paper; g.lineWidth = 3
      for (let j = -65; j < 65; j++) { const x = j * 24, y = hill(x, 2) + 16; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.sin(x * .006) * 70, y + 27, x * 1.19, 1290); g.stroke() }
    }
  }))
  return { paperT, sunT, hills }
}

const CURSOR = `
uniform vec2 uRes, uP; uniform float uDown, uRip, uShow; varying vec2 vUv;
void main(){
  vec2 px = vUv*uRes;
  float d = length(px-uP);
  float r = 15.*(1.-.22*uDown);
  float body = 1.-smoothstep(r-1., r+1., d);
  float ring = exp(-pow((d-r)/1.6,2.));
  float sh = exp(-pow(max(0.,length(px-uP-vec2(0.,4.))-r)/7.,2.))*.25;
  float rr = 18. + uRip*70.;
  float rip = exp(-pow((d-rr)/2.2,2.))*(1.-uRip)*step(.001,uRip);
  vec4 c = vec4(.161,.09,.063, sh*(1.-body));
  c = mix(c, vec4(.973,.937,.875,.96), body);
  c = mix(c, vec4(.161,.09,.063,1.), ring*.9);
  c = mix(c, vec4(.784,.263,.09,1.), rip);
  gl_FragColor = vec4(c.rgb, c.a*uShow);
}`

export function s09(E) {
  const { W, H } = E
  const A = E.assets
  const S = heroStage(E, 'classic')
  const art = A.labels.classic
  const labelT = canvasTexture(art)
  const LL = labelLayers()
  // --- 2D layers for the label dive (label space: 3072 x 1536, scaled into view)
  const dive = screenLayer(W, H)
  const L = (tex, z) => { const m = quad(tex, { x: 0, y: 0, w: 3072, h: 1536, z }); dive.scene.add(m); return m }
  const label = L(labelT, -10)
  const paper = L(LL.paperT, -9)
  const sun = L(LL.sunT, -8)
  const hills = LL.hills.map((t, i) => L(t, -7 + i))
  const siteBg = quad(A.site.classic.bg, { x: 0, y: 0, w: W, h: H, z: -20 })
  dive.scene.add(siteBg)
  siteBg.renderOrder = -100
  // place a label-space quad so that label point (cx, cy) lands at screen (sx, sy) with scale s
  const placeL = (m, cx, cy, s, sx = 960, sy = 540, op = 1) => {
    m.scale.set(3072 * s, 1536 * s, 1)
    m.position.set(sx - cx * s, -(sy - cy * s), m.position.z)
    m.material.uniforms.uOpacity.value = op
  }
  // the label's little sun mark flies to the header logo
  const sunMark = quad(A.sunTex, { x: 0, y: 0, w: 64, h: 58, z: 5 })
  const markScene = screenLayer(W, H)
  markScene.scene.add(sunMark)

  // --- live capture plane, staged in 3D
  const capScene = new T.Scene()
  const capCam = new T.PerspectiveCamera(30, W / H, 1, 10000)
  const dist = (H / 2) / Math.tan(15 * Math.PI / 180)
  capCam.position.set(0, 0, dist)
  const capTex = new T.Texture()
  capTex.colorSpace = T.NoColorSpace
  capTex.minFilter = T.LinearFilter; capTex.generateMipmaps = false
  const capMat = new T.ShaderMaterial({
    uniforms: { map: { value: capTex }, uO: { value: 1 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'uniform sampler2D map; uniform float uO; varying vec2 vUv; void main(){ gl_FragColor=vec4(texture2D(map,vUv).rgb,uO); }',
    transparent: true,
  })
  const plane = new T.Mesh(new T.PlaneGeometry(W, H), capMat)
  capScene.add(plane)
  const ui = screenLayer(W, H)
  const cur = shaderQuad(W, H, CURSOR, { uP: { value: new T.Vector2() }, uDown: { value: 0 }, uRip: { value: 0 }, uShow: { value: 0 } }, { transparent: true, z: 10 })
  ui.scene.add(cur)
  const cursors = {}
  const frames = new Map()

  function capFrame(f) {
    for (const [k, tk] of Object.entries(TAKES).reverse()) {
      if (f >= tk.from) return { take: k, i: Math.min(tk.n - 1, f - tk.from) }
    }
    return null
  }

  return {
    async prepare(t, f) {
      const c = capFrame(f)
      if (!c || f < 1404) return
      if (!cursors[c.take]) cursors[c.take] = await (await fetch(staticFile(`web/${c.take}/cursor.json`))).json()
      const key = c.take + c.i
      if (!frames.has(key)) {
        const img = await loadImage(`web/${c.take}/${String(c.i).padStart(4, '0')}.jpg`)
        frames.clear()
        frames.set(key, img)
      }
    },
    render(rt, t, f, fx) {
      const r = E.renderer
      r.setRenderTarget(rt)
      r.setClearColor(0x000000, 1)
      r.clear()
      if (f < 1410) {
        // ---------------- the label dive and the hero assembly
        const zoom = ramp(1320, 1352, f, ease.inExpo)
        const sep = ramp(1342, 1372, f, ease.inOutCubic)
        const toSite = ramp(1352, 1378, f, ease.inOutCubic)
        // camera on the label: from the wordmark to the sunrise, then into it
        const cx = 1536, cy = lerp(520, 1074, ramp(1320, 1342, f, ease.inOutCubic))
        const s = lerp(.95, 4.2, zoom) * lerp(1, .55, sep)
        placeL(label, cx, cy, s, 960, 540, 1 - ramp(1336, 1346, f))
        placeL(paper, cx, cy, s, 960, 540, ramp(1336, 1346, f) * (1 - toSite))
        placeL(sun, cx, cy, s * lerp(1, 1.6, sep), 960, 540 + sep * 30, ramp(1336, 1346, f) * (1 - toSite))
        hills.forEach((h, i) => placeL(h, cx, cy - 40 * (1 - sep), s * (1 + sep * (.18 + i * .22)), 960, 540 + sep * (120 + i * 260), ramp(1336, 1346, f) * (1 - toSite * (i < 2 ? 1 : .0)) * (1 - ramp(1366, 1384, f) * (i === 2 ? 1 : 0))))
        siteBg.material.uniforms.uOpacity.value = toSite
        siteBg.visible = toSite > 0
        // the hero assembles: headline slides in, bottle rises into place, props settle, UI arrives
        const words = spring((f - 1366) / 30, { freq: 2.4, damp: .6 })
        const rise = ramp(1362, 1392, f, ease.outQuart)
        S.pose({ bottleOn: f >= 1362, spin: (1 - rise) * -2.2, time: 0, dy: (1 - rise) * 700, s: lerp(1.7, 1, rise), words: f >= 1366 ? 1 : 0, wordsDx: (1 - words) * 1000, hand: ramp(1390, 1400, f), propsK: ramp(1374, 1398, f, ease.outBack), shadow: rise, bgOpacity: 0, ui: ramp(1388, 1402, f) })
        S.state.extra = null
        r.autoClear = false
        r.render(dive.scene, dive.camera)
        S.draw(rt, false)
        // header logo: the sun mark travels from the label to the upper left
        const lk = ramp(1356, 1388, f, ease.inOutCubic)
        placeQuad(sunMark, { dx: lerp(960 - 32, 96, lk), dy: lerp(300, 32, lk), s: lerp(2.2, .79, lk), opacity: ramp(1352, 1358, f) * (1 - ramp(1388, 1394, f)) })
        r.autoClear = false
        r.render(markScene.scene, markScene.camera)
        r.autoClear = true
        fx.vignette = .16; fx.paper = .4
        if (f < 1404) return
      }
      // ---------------- the live website
      const c = capFrame(f)
      const img = frames.get(c.take + c.i)
      if (img && capTex.image !== img) { capTex.image = img; capTex.needsUpdate = true }
      const ta = f - 1404
      // spatial staging: gentle push-ins on each interaction, a tilt with the scroll
      let sc = 1, ox = 0, oy = 0, rx = 0, ry = 0
      if (c.take === 'a') {
        const pushBottle = ramp(10, 26, ta, ease.inOutCubic) * (1 - ramp(42, 58, ta, ease.inOutCubic))
        const pushPick = ramp(52, 66, ta, ease.inOutCubic) * (1 - ramp(96, 114, ta, ease.inOutCubic))
        const tilt = ramp(112, 130, ta, ease.inOutSine) * (1 - ramp(134, 152, ta, ease.inOutSine))
        const pushQty = ramp(150, 166, ta, ease.inOutCubic)
        sc = 1 + .07 * pushBottle + .16 * pushPick + .12 * pushQty
        ox = -60 * pushBottle * 0 + (-(1752 - 960) * .16) * pushPick + (-(1400 - 960) * .12) * pushQty
        oy = (-(866 - 540) * .16) * pushPick + (-(781 - 540) * .12) * pushQty
        rx = -.05 * tilt
        ry = .03 * pushPick - .02 * pushQty
      } else if (c.take === 'b') {
        const k = ramp(1592, 1622, f)
        sc = lerp(1.06, 1.0, k); ry = lerp(-.035, 0, k)
      } else {
        const k = ramp(1622, 1656, f)
        sc = lerp(1.0, 1.08, k); ry = lerp(.03, 0, k)
      }
      plane.scale.setScalar(sc)
      plane.position.set(ox, -oy, 0)
      plane.rotation.set(rx, ry, 0)
      capMat.uniforms.uO.value = f < 1410 ? ramp(1404, 1410, f) : 1
      r.autoClear = false
      if (f >= 1410) { r.setClearColor(0xf8efdf, 1); r.clear() }
      r.render(capScene, capCam)
      // branded cursor mapped through the same staging
      const cd = cursors[c.take]?.[c.i]
      if (cd && cd.show !== false && c.take === 'a') {
        plane.updateMatrixWorld(true)
        const p = new T.Vector3(cd.x - W / 2, -(cd.y - H / 2), 0).applyMatrix4(plane.matrixWorld).project(capCam)
        const u = cur.material.uniforms
        u.uP.value.set((p.x * .5 + .5) * W, (1 - (p.y * .5 + .5)) * H)
        u.uDown.value = cd.down ? 1 : 0
        let rip = 0
        const arr = cursors[c.take]
        for (let k = 0; k <= 12; k++) { const j = c.i - k; if (j >= 0 && arr[j]?.click) { rip = k / 12; break } }
        u.uRip.value = rip
        u.uShow.value = f < 1410 ? ramp(1404, 1410, f) : 1
        r.render(ui.scene, ui.camera)
      }
      r.autoClear = true
      fx.vignette = .1; fx.paper = .15; fx.grain = .02
      // the website's typography expands beyond the screen (handled with scene 10)
    },
  }
}
