import * as T from 'three'
import { filmBottle, ingredientLibrary } from '../engine/materials.js'
import { PRODUCTS } from '../engine/assets.js'
import { heroCamera } from '../engine/core.js'
import { screenLayer, quad, shaderQuad } from '../engine/layers.js'
import { SHADOW_FRAG } from './hero.js'
import { rng, TAU } from '../engine/util.js'

// 8-SECOND WEBSITE HERO LOOP (240 frames)
// The closing environment without type. Every motion is periodic over
// exactly 240 frames (whole numbers of cycles), so frame 240 == frame 0.
export const LOOP_FRAMES = 240

export function loop(E) {
  const { W, H } = E
  const A = E.assets
  const { camera, unit } = heroCamera(W, H)
  const scene = new T.Scene()
  const back = screenLayer(W, H)
  const sky = shaderQuad(W, H, `uniform vec2 uRes; uniform float uGlow; uniform sampler2D tBg; varying vec2 vUv;
    void main(){ vec3 c=texture2D(tBg, vec2(vUv.x,1.-vUv.y)).rgb; vec2 px=vUv*uRes; float d=length(px-.5*uRes);
      c+=vec3(.25,.14,.02)*exp(-d*d/(2.*pow(380.,2.)))*uGlow; gl_FragColor=vec4(c,1.); }`, { uGlow: { value: 1 }, tBg: { value: A.site.classic.bg } })
  back.scene.add(sky)
  for (const [x, y] of [[748, 936], [1148, 936]]) back.scene.add(shaderQuad(W, H, SHADOW_FRAG, { uCenter: { value: new T.Vector2(x, y) }, uSize: { value: new T.Vector2(330, 46) }, uAlpha: { value: 1 } }, { transparent: true, z: -400 }))
  const bC = filmBottle(PRODUCTS.classic, A.labels.classic)
  const bH = filmBottle(PRODUCTS.hazelnut, A.labels.hazelnut)
  scene.add(bC.group, bH.group)
  const lib = ingredientLibrary()
  const R = rng(4242)
  const pick = [-1, 1, -1, 1]
  const drifters = [
    ...Array.from({ length: 7 }, (_, i) => ({ g: lib.bean(i), side: -1, s: .28 })),
    ...Array.from({ length: 7 }, (_, i) => ({ g: lib.nut(i), side: 1, s: .3 })),
    ...Array.from({ length: 4 }, (_, i) => ({ g: lib.ice(i), side: pick[i], s: .36 })),
  ].map(d => {
    scene.add(d.g)
    return { ...d, a: R() * TAU, r: 2.6 + R() * 2.2, y: -2.0 + R() * 3.4, z: -2.4 + R() * 1.6, s: d.s + R() * .12, k: R() > .5 ? 1 : -1, n: [1, 2, -1][Math.floor(R() * 3)], ph: R() * TAU }
  })
  const place = (b, cx, rotY) => {
    b.group.position.set((cx - W / 2) * unit, (H / 2 - 648) * unit, 0)
    b.group.scale.setScalar(560 * unit / 4)
    b.group.rotation.set(.03, rotY, 0, 'ZXY')
  }
  return {
    render(rt, t, f, fx) {
      const ph = TAU * ((f % LOOP_FRAMES) / LOOP_FRAMES)
      place(bC, 760, .26 + Math.sin(ph) * .05)
      place(bH, 1160, -.26 - Math.sin(ph) * .05)
      // one light sweep across each label per loop
      for (const [b, off] of [[bC, 0], [bH, Math.PI]]) {
        const k = ((ph + off) % TAU) / TAU
        const s = Math.min(1, Math.max(0, (k - .1) / .45))
        b.u.uSweep.value = -1.9 + 3.8 * s
        b.u.uSweepGain.value = Math.sin(s * Math.PI) * .8
      }
      for (const d of drifters) {
        const a = d.a + d.k * ph
        d.g.position.set((d.side < 0 ? -1.1 : 1.1) + d.side * (1.5 + Math.abs(Math.cos(a)) * d.r * .7), d.y + Math.sin(ph * 2 + d.ph) * .15, d.z + Math.sin(a) * .4)
        d.g.rotation.set(d.ph + ph * d.n, d.ph * 2 + ph * d.k, d.ph)
        d.g.scale.setScalar(d.s)
      }
      sky.material.uniforms.uGlow.value = .9 + .1 * Math.sin(ph)
      const r = E.renderer
      r.setRenderTarget(rt)
      r.autoClear = false
      r.setClearColor(0x000000, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.autoClear = true
      fx.vignette = .2; fx.paper = .5
    },
  }
}
