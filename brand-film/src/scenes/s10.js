import * as T from 'three'
import { filmBottle, ingredientLibrary } from '../engine/materials.js'
import { PRODUCTS } from '../engine/assets.js'
import { heroCamera } from '../engine/core.js'
import { screenLayer, quad, placeQuad, shaderQuad, NOISE_GLSL } from '../engine/layers.js'
import { textCanvas, canvasTexture } from '../engine/text.js'
import { SHADOW_FRAG } from './hero.js'
import { dropletPanorama, dropletMaterial } from './drop.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, rng, TAU } from '../engine/util.js'

// SCENE 10 — THE FINAL BRAND MOMENT (frames 1646–1800)
// The website's DAILY BREW swells past the lens and opens onto a sunrise.
// Classic left, Hazelnut right; ice, beans and hazelnuts drift; light sweeps
// both labels. Sun mark, wordmark, line, call to action. A condensation drop
// runs down the Classic bottle and falls, and the frame closes on it in the
// exact pose of the film's opening shot, so the film can loop.
export const LOOP_FRAME = 14

const SKY = `
uniform vec2 uRes; uniform float uT, uGlow, uDark; uniform sampler2D tBg; uniform float uScale; varying vec2 vUv;
void main(){
  vec2 uv = (vUv-vec2(.5,.52))/uScale+vec2(.5,.52);
  vec3 c = texture2D(tBg, vec2(uv.x, 1.-uv.y)).rgb;
  vec2 px = vUv*uRes;
  float d = length(px-vec2(.5,.5)*uRes);
  c += vec3(.25,.14,.02)*exp(-d*d/(2.*pow(380.,2.)))*uGlow;
  gl_FragColor = vec4(c,1.);
}`

export function s10(E) {
  const { W, H } = E
  const A = E.assets
  const { camera, unit } = heroCamera(W, H)
  const scene = new T.Scene()
  const back = screenLayer(W, H)
  const sky = shaderQuad(W, H, SKY, { uT: { value: 0 }, uGlow: { value: 0 }, uDark: { value: 0 }, tBg: { value: A.site.classic.bg }, uScale: { value: 1 } })
  back.scene.add(sky)
  const shadows = [[748, 936], [1148, 936]].map(([x, y]) => {
    const s = shaderQuad(W, H, SHADOW_FRAG, { uCenter: { value: new T.Vector2(x, y) }, uSize: { value: new T.Vector2(330, 46) }, uAlpha: { value: 1 } }, { transparent: true, z: -400 })
    back.scene.add(s)
    return s
  })
  const bC = filmBottle(PRODUCTS.classic, A.labels.classic)
  const bH = filmBottle(PRODUCTS.hazelnut, A.labels.hazelnut)
  scene.add(bC.group, bH.group)
  const lib = ingredientLibrary()
  const R = rng(1010)
  const drifters = [
    ...Array.from({ length: 7 }, (_, i) => ({ g: lib.bean(i), side: -1 })),
    ...Array.from({ length: 7 }, (_, i) => ({ g: lib.nut(i), side: 1 })),
    ...Array.from({ length: 4 }, (_, i) => ({ g: lib.ice(i), side: i % 2 ? 1 : -1 })),
  ].map((d, i) => {
    scene.add(d.g)
    const ang = R() * TAU
    return { ...d, r: 2.6 + R() * 2.2, a: ang, y: -2.2 + R() * 3.6, z: -2.6 + R() * 1.7, s: (d.g.children[0].geometry.type === 'BoxGeometry' ? .34 : .28) + R() * .14, sp: (.08 + R() * .1) * (R() > .5 ? 1 : -1), ph: R() * TAU }
  })

  // type and marks
  const front = screenLayer(W, H)
  const tq = (tc, x, y, z = 0) => { const m = quad(canvasTexture(tc.canvas), { x, y, w: tc.width, h: tc.height, texW: tc.width, texH: tc.height, z }); front.scene.add(m); return m }
  const sunMark = quad(A.sunTex, { x: 960 - 44, y: 46, w: 88, h: 80 })
  front.scene.add(sunMark)
  const word = textCanvas('DAILY BREW.', { font: 'Anton', size: 150, color: '#291710', tracking: -4, scaleY: .92, res: 1.5, pad: .06 })
  const wordQ = tq(word, 960 - word.width / 2, 132)
  const m1 = textCanvas('Slow brewed.', { font: 'Fraunces Variable', weight: 570, size: 66, color: '#291710', tracking: -3.6, res: 1.5, pad: .12 })
  const m2 = textCanvas('Worth the wait.', { font: 'Fraunces Variable', weight: 470, italic: true, size: 66, color: '#C84317', tracking: -3.6, res: 1.5, pad: .12 })
  const m1Q = tq(m1, 96, 470), m2Q = tq(m2, 96, 540)
  // call to action pill, in the storefront's .cta style
  const cta = (() => {
    const c = document.createElement('canvas'); const s = 1.5
    c.width = 430 * s; c.height = 84 * s
    const g = c.getContext('2d'); g.scale(s, s)
    g.fillStyle = '#C84317'; g.beginPath(); g.roundRect(4, 4, 422, 76, 38); g.fill()
    g.fillStyle = '#ffffff'; g.font = '650 22px "DM Sans Variable"'; g.letterSpacing = '2px'; g.textBaseline = 'middle'
    g.fillText('EXPLORE THE 6-PACK', 40, 43)
    g.strokeStyle = '#fff'; g.lineWidth = 2.2; g.lineCap = 'round'
    g.beginPath(); g.moveTo(352, 43); g.lineTo(386, 43); g.moveTo(374, 31); g.lineTo(386, 43); g.lineTo(374, 55); g.stroke()
    return { canvas: c, width: 430, height: 84 }
  })()
  const ctaQ = tq(cta, 1824 - 430, 520)
  const small = textCanvas('CLASSIC  ·  HAZELNUT   —   200 ML × 6', { font: 'DM Sans Variable', weight: 700, size: 15, color: '#5a392d', tracking: 2.4, res: 1.5, pad: .2 })
  const smallQ = tq(small, 1824 - small.width + 4, 620)

  // the final drop, then the opening shot again
  const pano = dropletPanorama()
  const dropMat = dropletMaterial(pano)
  const drop = new T.Mesh(new T.SphereGeometry(.5, 64, 48), dropMat)
  scene.add(drop)
  const pw = Math.round(W * E.dpr), ph = Math.round(H * E.dpr)
  const rtOpen = E.makeRT()
  const rtHere = E.makeRT()
  const closeL = screenLayer(W, H)
  const close = shaderQuad(W, H, `uniform sampler2D tA,tB; uniform vec2 uRes,uC; uniform float uR,uMix; varying vec2 vUv;
    void main(){ vec2 uv=vec2(vUv.x,1.-vUv.y); vec2 px=vUv*uRes; float m=1.-smoothstep(uR-40.,uR+40.,length(px-uC));
      vec3 a=texture2D(tA,uv).rgb*m; vec3 c=mix(a, texture2D(tB,uv).rgb, uMix); gl_FragColor=vec4(c,1.); }`,
  { tA: { value: rtHere.texture }, tB: { value: rtOpen.texture }, uC: { value: new T.Vector2(960, 540) }, uR: { value: 3000 }, uMix: { value: 0 } })
  closeL.scene.add(close)

  const place = (b, cx, rotY, f) => {
    const height = 560
    b.group.position.set((cx - W / 2) * unit, (H / 2 - 648) * unit, 0)
    b.group.scale.setScalar(height * unit / 4)
    b.group.rotation.set(.03, rotY, 0, 'ZXY')
  }

  return {
    transitionIn: p => ({ mode: 3, p: ramp(.25, .75, p) }),
    render(rt, t, f, fx) {
      // the website's headline flies past the lens (drawn by the compositor over both scenes)
      if (f < 1668) {
        const s = lerp(1, 16, ramp(1648, 1668, f, ease.inExpo))
        const cx = 941 / 1920, cy = 1 - 470 / 1080
        const m = new T.Matrix3().set(1 / s, 0, cx * (1 - 1 / s), 0, 1 / s, cy * (1 - 1 / s), 0, 0, 1)
        fx.over = { on: ramp(1646, 1650, f), tex: A.site.hazelnut.h1, m, ink: '#411F12' }
      }
      const pull = ramp(1650, 1700, f, ease.outCubic)
      sky.material.uniforms.uScale.value = lerp(1.5, 1.0, pull)
      sky.material.uniforms.uGlow.value = lerp(.2, 1, ramp(1660, 1720, f))
      const rise = ramp(1652, 1690, f, ease.outQuart)
      place(bC, lerp(860, 760, rise), lerp(.9, .26, rise) + Math.sin(t * .6) * .03, f)
      place(bH, lerp(1060, 1160, rise), lerp(-.9, -.26, rise) - Math.sin(t * .6) * .03, f)
      bC.group.position.y -= (1 - rise) * .8; bH.group.position.y -= (1 - rise) * .8
      shadows.forEach(s => (s.material.uniforms.uAlpha.value = rise))
      // warm light passes across both labels
      for (const [b, d] of [[bC, 0], [bH, 6]]) {
        const k = inv(1694 + d, 1736 + d, f)
        b.u.uSweep.value = lerp(-1.9, 1.9, k); b.u.uSweepGain.value = Math.sin(k * Math.PI) * .9
      }
      for (const d of drifters) {
        const a = d.a + t * d.sp
        const cx = d.side < 0 ? -1.1 : 1.1
        // keep clear of the type columns: drift in the band around and behind the bottles
        d.g.position.set(cx + d.side * (.5 + Math.abs(Math.cos(a)) * .75), d.y + Math.sin(t * .5 + d.ph) * .15, d.z + Math.sin(a) * .3)
        d.g.rotation.set(t * .35 + d.ph, t * .5 + d.ph, d.ph)
        d.g.scale.setScalar(d.s * ramp(1656, 1690, f, ease.outCubic))
      }
      // type: sun mark draws in, wordmark, line, call to action
      const sm = spring((f - 1704) / 30, { freq: 2, damp: .55 })
      placeQuad(sunMark, { s: lerp(.4, 1, Math.min(1.1, sm)), rot: (1 - Math.min(1, sm)) * -.6, opacity: ramp(1704, 1710, f) })
      const wk = spring((f - 1708) / 30, { freq: 2, damp: .62 })
      placeQuad(wordQ, { dy: 40 * (1 - wk), opacity: ramp(1708, 1716, f) })
      const ls = ramp(1714, 1726, f, ease.outCubic), lw = ramp(1720, 1732, f, ease.outCubic)
      placeQuad(m1Q, { dx: -30 * (1 - ls), opacity: ls }); placeQuad(m2Q, { dx: -30 * (1 - lw), opacity: lw })
      const ck = spring((f - 1725) / 30, { freq: 2.6, damp: .5 })
      placeQuad(ctaQ, { s: lerp(.8, 1, Math.min(1.05, ck)), opacity: ramp(1725, 1731, f) })
      placeQuad(smallQ, { opacity: ramp(1734, 1744, f) })
      const fadeType = 1 - ramp(1768, 1778, f)
      for (const q of [sunMark, wordQ, m1Q, m2Q, ctaQ, smallQ]) { q.material.uniforms.uOpacity.value *= E.options.noDrop ? 1 : fadeType; q.visible = !E.options.noType }

      // condensation drop: slides down the Classic bottle, falls, comes to the lens
      bC.group.updateMatrixWorld(true)
      const slide = ramp(1752, 1774, f, ease.inCubic)
      const onBottle = bC.group.localToWorld(new T.Vector3(.5, lerp(.2, -1.85, slide), .52))
      const fall = ramp(1774, 1792, f, ease.inOutCubic)
      const lens = new T.Vector3(0, 0, 5.9)
      drop.position.lerpVectors(onBottle, lens, fall)
      drop.scale.setScalar(lerp(.07, 1, fall ** 1.5))
      drop.visible = f >= 1752 && !E.options.noDrop
      dropMat.uniforms.uCenter.value.copy(drop.position)
      dropMat.uniforms.uLight.value = 1
      dropMat.uniforms.uT.value = t
      dropMat.uniforms.uWob.value = .25

      const r = E.renderer
      const closing = f >= 1774 && !E.options.noDrop
      const target = closing ? rtHere : rt
      r.setRenderTarget(target)
      r.autoClear = false
      r.setClearColor(0x000000, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.render(front.scene, front.camera)
      r.autoClear = true
      fx.vignette = E.options.noDrop ? .2 : lerp(.2, .55, ramp(1774, 1792, f)); fx.paper = .5
      if (closing) {
        // the frame closes around the drop, then becomes the opening shot
        const open = E.scene('s01')
        const sub = { grain: 0, vignette: 0, paper: 0, flash: [0, 0, 0] }
        open.render(rtOpen, LOOP_FRAME / 30, LOOP_FRAME, sub)
        close.material.uniforms.uR.value = lerp(1400, 175, ramp(1774, 1794, f, ease.inOutCubic))
        close.material.uniforms.uMix.value = ramp(1788, 1798, f, ease.inOutSine)
        r.setRenderTarget(rt)
        r.render(closeL.scene, closeL.camera)
        fx.vignette = lerp(.2, .55, ramp(1774, 1794, f))
        fx.paper = lerp(.5, 0, ramp(1774, 1794, f))
      }
    },
  }
}
