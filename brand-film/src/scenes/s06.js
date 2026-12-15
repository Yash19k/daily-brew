import * as T from 'three'
import { heroStage } from './hero.js'
import { screenLayer, quad, placeQuad, shaderQuad, NOISE_GLSL } from '../engine/layers.js'
import { textCanvas, canvasTexture } from '../engine/text.js'
import { liquidMaterial, ingredientLibrary } from '../engine/materials.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, rng, TAU } from '../engine/util.js'

// SCENE 06 — TWO FLAVOURS (frames 780–996)
// From the storefront hero, the Classic bottle turns through a circular
// portal into the Hazelnut world. Then each flavour gets its own half of the
// frame and its own physics: CLASSIC. bounces like beans, HAZELNUT. rolls in
// like nuts. Tasting notes are written by hand and kept apart from the real
// ingredients. An ice cube rushes the camera into the pour.
const PORTAL = `
uniform sampler2D tA, tB; uniform vec2 uRes, uC; uniform float uR; varying vec2 vUv;
void main(){
  vec2 px = vec2(vUv.x, 1.-vUv.y)*uRes;
  vec2 uv = vec2(vUv.x, 1.-vUv.y);
  float d = length(px-uC);
  float m = 1.-smoothstep(uR-1.5, uR+1.5, d);
  vec3 c = mix(texture2D(tA,uv).rgb, texture2D(tB,uv).rgb, m);
  float ring = exp(-pow((d-uR)/5.,2.));
  float glow = exp(-pow((d-uR)/28.,2.))*.35;
  c = mix(c, vec3(.957,.667,.333), ring*.95*step(1.,uR));
  c += vec3(.9,.5,.2)*glow*step(1.,uR);
  gl_FragColor = vec4(c,1.);
}`

const SPLIT_BG = `
uniform vec2 uRes; uniform float uSplit, uT, uRib; varying vec2 vUv;
${NOISE_GLSL}
void main(){
  vec2 px = vUv*uRes;
  vec3 cream = vec3(.973,.937,.875), caramel = vec3(.929,.776,.584);
  // each half has its own soft sunrise glow
  float gl = exp(-pow(length((px-vec2(uRes.x*.25,uRes.y*.5))/vec2(520.,520.)),2.));
  float gr = exp(-pow(length((px-vec2(uRes.x*.75,uRes.y*.5))/vec2(520.,520.)),2.));
  vec3 L = cream + vec3(.03,.01,-.04)*gl;
  vec3 R = caramel + vec3(.05,.025,-.02)*gr - vec3(.03,.03,.02)*fbm(px*.01);
  // printed amber ribbons flowing behind the Classic bottle
  for(int i=0;i<2;i++){
    float fi=float(i);
    float yc = uRes.y*(.56+fi*.1) + 120.*sin(px.x*.0042+uT*.7+fi*2.1) + 50.*sin(px.x*.011-uT*.5+fi);
    float wdt = 26.+14.*sin(px.x*.006+fi*3.+uT*.4);
    float d = (px.y-yc)/wdt;
    float band = (1.-smoothstep(.85,1.,abs(d)))*step(px.x, uRib*uRes.x*.52)*smoothstep(330.,420.,px.x);
    vec3 rib = mix(vec3(.55,.2,.05), vec3(.93,.55,.2), .5+.5*d) + vec3(1.,.9,.7)*exp(-pow((d+.45)/.12,2.))*.5;
    L = mix(L, rib, band*.9);
  }
  float m = smoothstep(uSplit-1., uSplit+1., px.x);
  vec3 c = mix(L, R, m);
  // the dividing line is a thin printed rule
  c = mix(c, vec3(.161,.09,.063), exp(-pow((px.x-uSplit)/1.2,2.))*.6);
  gl_FragColor = vec4(c,1.);
}`

export function s06(E) {
  const { W, H } = E
  const C = heroStage(E, 'classic')
  const Hz = heroStage(E, 'hazelnut')
  const pw = Math.round(W * E.dpr), ph = Math.round(H * E.dpr)
  const rtA = E.makeRT()
  const rtB = E.makeRT()
  const comp = screenLayer(W, H)
  const portal = shaderQuad(W, H, PORTAL, { tA: { value: rtA.texture }, tB: { value: rtB.texture }, uC: { value: new T.Vector2(960, 560) }, uR: { value: 0 } })
  comp.scene.add(portal)

  // --- side-by-side stage: one camera, two bottles, two worlds
  const scene = new T.Scene()
  const camera = C.camera
  const unit = C.unit
  const back = screenLayer(W, H)
  const split = shaderQuad(W, H, SPLIT_BG, { uSplit: { value: W }, uT: { value: 0 }, uRib: { value: 0 } })
  back.scene.add(split)
  const word = (text, colour, x, y) => {
    const tc = textCanvas(text, { font: 'Anton', size: 250, color: colour, tracking: -6, scaleY: .9, res: 1.5, pad: .1 })
    const m = quad(canvasTexture(tc.canvas), { x: x - tc.width / 2, y: y - tc.height / 2, w: tc.width, h: tc.height, z: -100, texW: tc.width, texH: tc.height })
    back.scene.add(m)
    return m
  }
  // letters as separate quads so each word can have its own physics
  const letters = (text, colour, cx, cy, size = 250) => {
    const full = textCanvas(text, { font: 'Anton', size, color: colour, tracking: -4, scaleY: .9, res: 1.5, pad: .06 })
    let x = cx - full.width / 2 + full.pad
    return [...text].map(ch => {
      const tc = textCanvas(ch, { font: 'Anton', size, color: colour, tracking: 0, scaleY: .9, res: 1.5, pad: .06 })
      const adv = tc.width - tc.pad * 2 - 4
      const m = quad(canvasTexture(tc.canvas), { x: x - tc.pad, y: cy - tc.height / 2, w: tc.width, h: tc.height, z: -100, texW: tc.width, texH: tc.height })
      x += adv
      back.scene.add(m)
      return m
    })
  }
  const classicL = letters('CLASSIC.', '#291710', 480, 168, 205)
  const hazelL = letters('HAZELNUT.', '#411F12', 1440, 168, 205)
  const front = screenLayer(W, H)
  const note = (lines, opts, x, y, align = 'left') => {
    const tc = textCanvas('', { ...opts, lines, align, res: 1.5, pad: .1 })
    const m = quad(canvasTexture(tc.canvas), { x: align === 'left' ? x : x - tc.width, y, w: tc.width, h: tc.height, z: 0, texW: tc.width, texH: tc.height })
    front.scene.add(m)
    return m
  }
  const micro = { font: 'DM Sans Variable', weight: 700, size: 17, color: '#291710', tracking: 2.2 }
  const hand = { font: 'Caveat', weight: 700, size: 46, color: '#C84317', lineHeight: 1.05 }
  const body = { font: 'DM Sans Variable', weight: 500, size: 24, color: '#291710', lineHeight: 1.25 }
  const notes = [
    note(['TASTING NOTES'], micro, 72, 470),
    note(['dark chocolate', 'caramel', 'toasted almond'], hand, 68, 500),
    note(['INGREDIENTS'], micro, 72, 690),
    note(['Coffee, water'], body, 70, 714),
    note(['TASTING NOTES'], { ...micro, color: '#411F12' }, 1848, 470, 'right'),
    note(['toasted hazelnut', 'cocoa', 'brown sugar'], { ...hand, color: '#90340C' }, 1852, 500, 'right'),
    note(['INGREDIENTS'], { ...micro, color: '#411F12' }, 1848, 690, 'right'),
    note(['Coffee, water,', 'hazelnut extract'], { ...body, color: '#411F12' }, 1850, 714, 'right'),
  ]
  const moodC = textCanvas("What's your mood?", { font: 'Fraunces Variable', weight: 560, italic: true, size: 92, color: '#291710', tracking: -2.5, res: 1.5, pad: .2 })
  const mood = quad(canvasTexture(moodC.canvas), { x: 960 - moodC.width / 2, y: 930, w: moodC.width, h: moodC.height, z: 0, texW: moodC.width, texH: moodC.height })
  front.scene.add(mood)

  const bC = C.bottle, bH = Hz.bottle
  // the two bottles live in the split scene once the portal has closed
  const lib = ingredientLibrary()
  const R = rng(66)
  const floatBeans = Array.from({ length: 9 }, (_, i) => { const g = lib.bean(i); scene.add(g); return { g, x: -4.2 + R() * 3.0, y: -2.9 + R() * 4.2, z: -1.5 + R() * 2.5, s: .3 + R() * .22, ph: R() * TAU } })
  const floatNuts = Array.from({ length: 9 }, (_, i) => { const g = lib.nut(i); scene.add(g); return { g, x: 1.2 + R() * 3.0, y: -2.9 + R() * 4.2, z: -1.5 + R() * 2.5, s: .32 + R() * .2, ph: R() * TAU } })
  // amber liquid ribbons in the Classic world
  const ice = lib.ice(3)
  scene.add(ice)
  // placeholders: the hero stages' bottles are reused in the split scene
  const holderC = new T.Group(), holderH = new T.Group()
  scene.add(holderC, holderH)

  return {
    render(rt, t, f, fx) {
      const r = E.renderer
      const exitWords = ramp(780, 796, f, ease.inCubic)
      const spin = ramp(782, 846, f, ease.inOutCubic) * TAU
      if (f < 832) {
        // ---- portal phase: two complete worlds, a growing circle between them
        C.scene.add(bC.group); Hz.scene.add(bH.group)
        for (const S of [C, Hz]) {
          S.pose({ spin, time: 0, words: E.options.noType ? 0 : 1 - exitWords, wordsDx: exitWords * 900, hand: E.options.noType ? 0 : 1 - ramp(780, 790, f), propsK: 1, shadow: 1 })
          S.props.forEach((p, i) => { p.g.rotation.y += spin * (i % 2 ? 1 : -1) * .5 })
        }
        const pr = ramp(796, 830, f, ease.inOutCubic)
        portal.material.uniforms.uR.value = pr * 1300
        C.draw(rtA); Hz.draw(rtB)
        r.setRenderTarget(rt)
        r.render(comp.scene, comp.camera)
        fx.vignette = .16; fx.paper = .5
        return
      }
      // ---- split phase: bottles side by side, each in its own world
      const slide = ramp(832, 856, f, ease.inOutCubic)
      split.material.uniforms.uSplit.value = lerp(-2, 960, slide)
      const place = (b, cx, extraSpin, s) => {
        const hp = { y: H * .585, height: H * .6 * s }
        b.group.position.set((cx - W / 2) * unit, (H / 2 - hp.y) * unit, 0)
        b.group.scale.setScalar(hp.height * unit / 4)
        b.group.rotation.set(.04, extraSpin, -.05, 'ZXY')
      }
      holderC.add(bC.group); holderH.add(bH.group)
      bC.group.visible = bH.group.visible = true
      const sway = Math.sin(t * 1.4) * .12
      place(bH, lerp(960, 1440, slide), TAU + sway + ramp(832, 860, f) * .4, 1)
      place(bC, lerp(-300, 480, slide), -.4 + sway * -1 + .4 * ramp(832, 860, f), 1)
      for (const fb of floatBeans) {
        fb.g.position.set(fb.x + Math.sin(t * .8 + fb.ph) * .15 - (1 - slide) * 8, fb.y + Math.sin(t + fb.ph) * .2, fb.z)
        fb.g.rotation.set(t * .8 + fb.ph, t * 1.1, fb.ph)
        fb.g.scale.setScalar(fb.s * slide)
      }
      for (const fn of floatNuts) {
        fn.g.position.set(fn.x + Math.sin(t * .7 + fn.ph) * .15, fn.y + Math.sin(t * .9 + fn.ph) * .2, fn.z)
        fn.g.rotation.set(t * .6 + fn.ph, t * .9 + fn.ph, fn.ph)
        fn.g.scale.setScalar(fn.s)
      }
      split.material.uniforms.uT.value = t
      split.material.uniforms.uRib.value = ramp(846, 884, f, ease.outCubic)
      // CLASSIC. drops in letter by letter and bounces; HAZELNUT. rolls in from the right
      classicL.forEach((m, i) => {
        const s = spring((f - 840 - i * 2.5) / 30, { freq: 2.2, damp: .32 })
        placeQuad(m, { dy: -520 * (1 - s), opacity: f >= 840 + i * 2.5 ? 1 : 0 })
      })
      hazelL.forEach((m, i) => {
        const k = ramp(868 + i * 2.2, 890 + i * 2.2, f, ease.outCubic)
        placeQuad(m, { dx: 420 * (1 - k), rot: (1 - k) * -TAU * .5, s: lerp(.4, 1, k), opacity: k > 0 ? Math.min(1, k * 3) : 0 })
      })
      // tasting notes write in, ingredients set in plain type
      notes.forEach((m, i) => {
        const at = (i < 4 ? 852 : 880) + (i % 4) * 5
        const k = ramp(at, at + 12, f, ease.outCubic)
        placeQuad(m, { dy: 16 * (1 - k), opacity: k })
      })
      // What's your mood? swings in like a hanging sign
      const sw = spring((f - 915) / 30, { freq: 1.5, damp: .28 })
      placeQuad(mood, { rot: (1 - sw) * .3, dy: 40 * (1 - Math.min(1, sw)), opacity: ramp(915, 922, f) })
      // the ice cube that carries us into the glass
      const ik = ramp(956, 988, f, ease.inExpo)
      ice.position.set(lerp(.3, 0, ik), lerp(-.4, 0, ik), lerp(-6, 13.15, ik))
      ice.rotation.set(t * .9, t * 1.3 + ik * 2, .3)
      ice.scale.setScalar(lerp(.7, 1.6, ik))
      ice.visible = f >= 956

      r.setRenderTarget(rt)
      r.autoClear = false
      r.setClearColor(0x000000, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.render(front.scene, front.camera)
      r.autoClear = true
      fx.vignette = .14; fx.paper = .55
      fx.flash = [.25, .25, .25].map(v => v * ramp(986, 996, f, ease.inCubic))
    },
    transitionOut: p => ({ mode: 3, p: ease.inOutSine(p) }),
  }
}
