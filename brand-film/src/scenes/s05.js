import * as T from 'three'
import { filmBottle, liquidMaterial, ingredientLibrary } from '../engine/materials.js'
import { screenLayer, quad, placeQuad, shaderQuad, NOISE_GLSL } from '../engine/layers.js'
import { heroCamera, heroPose } from '../engine/core.js'
import { PRODUCTS } from '../engine/assets.js'
import { makeHeroProps, heroPropPose, SHADOW_FRAG } from './hero.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, rng, TAU } from '../engine/util.js'

// SCENE 05 — THE BOTTLE REVEAL (global frames 596–780)
// Beans gather into the shape of an invisible bottle around a rising spiral
// of cold brew, burst outward on the drop, three macro cuts on the beat,
// then the bottle settles into the exact storefront hero between DAILY / BREW.
const F0 = 596
const BURST = 660, LAND = 735

const BG = `
uniform vec2 uRes; uniform float uT, uBurst, uSun, uWarm; uniform sampler2D tBg; varying vec2 vUv;
${NOISE_GLSL}
void main(){
  vec2 px = vUv*uRes;
  vec2 c = vec2(.5,.51)*uRes;
  float d = length(px-c);
  vec3 dark = vec3(.035,.016,.01);
  float glow = exp(-d*d/(2.*pow(uRes.y*.36,2.)));
  vec3 col = dark + vec3(.32,.11,.03)*glow*uWarm + vec3(.05,.02,.01)*fbm(px*.004+uT*.05);
  // burst shockwave ring
  float rr = uBurst*uRes.x*.9;
  float ring = exp(-pow((d-rr)/(18.+60.*uBurst),2.))*(1.-uBurst);
  col += vec3(1.,.55,.2)*ring*.7;
  // the sunrise opens from the centre into the storefront's printed dawn
  vec3 bg = texture2D(tBg, vec2(vUv.x, 1.-vUv.y)).rgb;
  float R = uSun*uRes.x*.75;
  float m = 1.-smoothstep(R-60., R+60., d);
  float edge = exp(-pow((d-R)/50.,2.))*(1.-smoothstep(.85,1.,uSun));
  col = mix(col, bg, m) + vec3(1.,.66,.3)*edge*.5;
  gl_FragColor = vec4(col,1.);
}`

export function s05(E) {
  const { W, H } = E
  const A = E.assets
  const product = PRODUCTS.classic
  const { camera, unit } = heroCamera(W, H)
  const scene = new T.Scene()
  const lib = ingredientLibrary()
  const bottle = filmBottle(product, A.labels.classic)
  scene.add(bottle.group)

  // screen-space backdrop + website typography + contact shadow
  const back = screenLayer(W, H)
  const bg = shaderQuad(W, H, BG, { uT: { value: 0 }, uBurst: { value: 0 }, uSun: { value: 0 }, uWarm: { value: 0 }, tBg: { value: A.site.classic.bg } })
  back.scene.add(bg)
  const shadow = shaderQuad(W, H, SHADOW_FRAG, { uCenter: { value: new T.Vector2(910, 961.5) }, uSize: { value: new T.Vector2(583, 64.8) }, uAlpha: { value: 0 } }, { transparent: true, z: -400 })
  back.scene.add(shadow)
  const h1 = A.site.classic.h1
  const daily = quad(h1, { x: 80, y: 300, w: 640, h: 330, sub: [80, 300, 640, 330], z: -300 })
  const brew = quad(h1, { x: 1170, y: 300, w: 690, h: 330, sub: [1170, 300, 690, 330], z: -300 })
  back.scene.add(daily, brew)
  const hand = quad(A.site.classic.hand, { x: 600, y: 170, w: 320, h: 120, sub: [600, 170, 320, 120], z: -200 })
  back.scene.add(hand)

  // Bean vortex: sampled on the bottle's own lathe profile
  const profile = [[.715, -1.78], [.715, .52], [.7, .692], [.622, .841], [.49, .956], [.39, 1.07], [.37, 1.155], [.356, 1.52], [.396, 1.6], [.42, 1.95]]
  const radiusAt = y => { for (let i = 1; i < profile.length; i++) if (y <= profile[i][1]) { const [r0, y0] = profile[i - 1], [r1, y1] = profile[i]; return r0 + (r1 - r0) * (y - y0) / (y1 - y0) } return .42 }
  const R = rng(505)
  const N = 230
  const beans = Array.from({ length: N }, (_, i) => {
    const g = lib.bean(i)
    scene.add(g)
    const y = -1.85 + 3.8 * R()
    const a = R() * TAU
    const v = 5 + R() * 9
    return { g, y, a, r: radiusAt(y) + .13 + R() * .06, v, vy: (R() - .4) * 3, spin: (R() - .5) * 8, axis: new T.Vector3(R() - .5, R() - .5, R() - .5).normalize(), s: .2 + R() * .12, k: 2.4 + R() * 1.4, del: R() * .1 }
  })
  // The seven storefront props settle into their hero places after the burst.
  const props = makeHeroProps(lib, scene)

  // Rising spiral of cold brew through the centre
  const turns = 2.6
  const helix = new T.Curve()
  helix.getPoint = (u, out = new T.Vector3()) => out.set(Math.cos(u * turns * TAU) * .42, -1.9 + u * 3.7, Math.sin(u * turns * TAU) * .42)
  const spiralMat = liquidMaterial()
  const spiral = new T.Mesh(new T.TubeGeometry(helix, 360, .075, 14, false), spiralMat)
  scene.add(spiral)

  const q = new T.Quaternion(), e = new T.Euler(), v3 = new T.Vector3(), m4 = new T.Matrix4()

  function bottlePose(f) {
    const hero = heroPose(W, H)
    const s = hero.scale
    const settle = ramp(722, LAND, f, ease.outCubic)
    const yFloat = lerp(.35, hero.position.y, settle) + (f > LAND ? 0 : 0)
    const spin = lerp(-2.4, 0, ramp(BURST, LAND, f, ease.outCubic))
    const tilt = lerp(0, -.19, ramp(705, LAND, f, ease.inOutCubic))
    const tx = lerp(0, .04, ramp(705, LAND, f))
    // tiny landing compression
    const land = f >= LAND ? Math.sin(Math.min(1, (f - LAND) / 8) * Math.PI) * .012 : 0
    return { pos: new T.Vector3(0, yFloat - land * 3, 0), scale: s, rot: new T.Euler(tx, spin, tilt, 'ZXY'), squash: land }
  }

  return {
    transitionIn: p => ({ mode: 3, p: ease.inOutCubic(p) }),
    render(rt, t, f, fx) {
      const tt = (f - F0) / 30
      // --- bottle
      const bp = bottlePose(f)
      bottle.group.position.copy(bp.pos)
      bottle.group.rotation.copy(bp.rot)
      bottle.group.scale.set(bp.scale * (1 + bp.squash * .5), bp.scale * (1 - bp.squash), bp.scale * (1 + bp.squash * .5))
      bottle.group.visible = f >= BURST - 6
      const reveal = ramp(BURST - 2, BURST + 6, f, ease.outCubic)
      bottle.u.uBDim.value = lerp(.0, 1, reveal) * lerp(.85, 1, ramp(720, 760, f))
      bottle.u.uBAdd.value.setRGB(.25 * (1 - reveal), .12 * (1 - reveal), .04 * (1 - reveal))
      // golden light sweeps: during macros, again across the hero
      const sw1 = inv(688, 722, f), sw2 = inv(748, 776, f)
      if (f < 740) { bottle.u.uSweep.value = lerp(-1.8, 1.9, sw1); bottle.u.uSweepGain.value = Math.sin(sw1 * Math.PI) * 1.1 }
      else { bottle.u.uSweep.value = lerp(-1.8, 1.9, sw2); bottle.u.uSweepGain.value = Math.sin(sw2 * Math.PI) * .55 }

      // --- spiral
      spiral.visible = f >= 612 && f < BURST + 2
      spiralMat.uniforms.uReveal.value = ramp(612, 654, f, ease.inOutCubic)
      spiralMat.uniforms.uTail.value = ramp(648, BURST, f, ease.inCubic)
      spiralMat.uniforms.uT.value = tt
      spiral.position.copy(bp.pos)
      spiral.rotation.set(0, -tt * 2.2, 0)
      spiral.scale.setScalar(bp.scale)

      // --- beans: gather, hold the bottle shape, burst
      const light = lib.light
      light.uDim.value = ramp(598, 640, f, ease.outCubic) * lerp(1, .9, ramp(735, 760, f))
      light.uTint.value.setRGB(1, lerp(.82, 1, ramp(640, 700, f)), lerp(.7, 1, ramp(640, 700, f)))
      const gather = ramp(600, 656, f, ease.inOutCubic)
      for (const [i, b] of beans.entries()) {
        let p
        const ang = b.a + (1 - gather) * 2.4 + tt * (1.8 - 1.4 * gather)
        if (f < BURST) {
          const rr = b.r * (1 + 3.4 * (1 - gather) ** 1.5) + (1 - gather) * Math.sin(i * 1.7 + tt * 2) * .6
          p = v3.set(Math.cos(ang) * rr, b.y + (1 - gather) * Math.sin(ang * 2 + i) * .9, Math.sin(ang) * rr)
          b.g.scale.setScalar(b.s * bp.scale * lerp(.6, 1, gather))
          e.set(ang * .7 + i, ang + i * .3, i * .9)
          b.g.rotation.copy(e)
        } else {
          const dt = Math.max(0, (f - BURST) / 30 - b.del * .2)
          const d = b.v / b.k * (1 - Math.exp(-b.k * dt))
          const dir = v3.set(Math.cos(ang), 0, Math.sin(ang))
          p = new T.Vector3(Math.cos(ang) * (b.r + d), b.y + b.vy / b.k * (1 - Math.exp(-b.k * dt)) - .4 * dt * dt, Math.sin(ang) * (b.r + d))
          b.g.scale.setScalar(b.s * bp.scale)
          q.setFromAxisAngle(b.axis, b.spin * dt)
          e.set(ang * .7 + i, ang + i * .3, i * .9)
          b.g.quaternion.setFromEuler(e).premultiply(q)
        }
        // into world space around the bottle axis (no tilt before the burst)
        b.g.position.set(p.x * bp.scale + bp.pos.x, p.y * bp.scale + bp.pos.y, p.z * bp.scale)
        const z = b.g.position.z
        b.g.visible = f < BURST + 40 && z < 11 && !(f >= 675 && f < 720 && z > 2)
      }
      // hero props fly in from the burst and land in their storefront places
      for (const [i, pr] of props.entries()) {
        const hp = heroPropPose(pr, i, W, H, unit, 0, 'classic')
        const k = ramp(726 + i * 2, 756 + i * 2, f, ease.outQuart)
        const from = new T.Vector3((i % 2 ? 1 : -1) * (4 + i), (i - 3) * 1.2, 6 - i)
        pr.g.position.lerpVectors(from, hp.pos, k)
        pr.g.scale.setScalar(hp.scale * k)
        pr.g.rotation.set(hp.rot.x + (1 - k) * 3, hp.rot.y + (1 - k) * 4, hp.rot.z)
        pr.g.visible = k > .01
        if (!pr.ice) { pr.parts[0].visible = true; pr.parts[1].visible = false }
      }

      // --- camera: wide, three macro cuts on the beat, pull back to the hero
      camera.fov = 24
      camera.position.set(0, 0, 14); camera.up.set(0, 1, 0)
      let look = new T.Vector3(0, 0, 0)
      const local = (x, y, z) => bottle.group.localToWorld(new T.Vector3(x, y, z))
      bottle.group.updateMatrixWorld(true)
      if (f < BURST) {
        const push = ramp(600, BURST, f, ease.inOutCubic)
        camera.position.set(Math.sin(tt * .5) * .8, .3, lerp(19, 15.5, push))
        look.set(0, .2, 0)
      } else if (f < 675) {
        const k = inv(BURST, 675, f)
        camera.position.set(lerp(.6, -.4, k), .2, lerp(15.5, 13.8, ease.outCubic(k)))
        look.set(0, .25, 0)
      } else if (f < 690) { // macro 1: ribbed cap and the shoulder
        const k = inv(675, 690, f)
        const c = local(0, 1.78, 0)
        camera.position.copy(local(.9 - k * .5, 1.55 + k * .12, 2.7))
        look = c
        camera.fov = 26
      } else if (f < 705) { // macro 2: wordmark, beam passing
        const k = inv(690, 705, f)
        camera.position.copy(local(-1 + k * 1.1, -.18 + k * .05, 3.3))
        look = local(0, -.38, 0)
        camera.fov = 26
      } else if (f < 720) { // macro 3: illustrated sunrise and flavour strip
        const k = inv(705, 720, f)
        camera.position.copy(local(.55 - k * .5, -1.25 + k * .1, 2.6))
        look = local(0, -1.18, 0)
        camera.fov = 27
      } else { // pull back to the storefront framing
        const k = ramp(720, 744, f, ease.outQuart)
        const from = local(.05, -1.15, 2.6)
        camera.position.lerpVectors(from, new T.Vector3(0, 0, 14), k)
        look.lerpVectors(local(0, -1.18, 0), new T.Vector3(0, 0, 0), k)
        camera.fov = lerp(27, 24, k)
      }
      camera.aspect = W / H
      camera.updateProjectionMatrix()
      camera.lookAt(look)

      // --- backdrop and type
      const bu = bg.material.uniforms
      bu.uT.value = tt
      bu.uBurst.value = clamp((f - BURST) / 22)
      bu.uWarm.value = ramp(610, BURST, f) * (1 - ramp(722, 745, f) * 0) + (f >= BURST ? .4 : 0)
      bu.uSun.value = ramp(721, 748, f, ease.inOutCubic)
      shadow.material.uniforms.uAlpha.value = ramp(728, LAND + 4, f)
      // DAILY / BREW slam in from the sides with a little overshoot
      const sd = spring((f - 742) / 30, { freq: 2.4, damp: .55 })
      const sb = spring((f - 745) / 30, { freq: 2.4, damp: .55 })
      placeQuad(daily, { dx: -900 * (1 - sd), sx: 1 + .12 * (1 - sd), opacity: f >= 742 ? 1 : 0 })
      placeQuad(brew, { dx: 960 * (1 - sb), sx: 1 + .12 * (1 - sb), opacity: f >= 745 ? 1 : 0 })
      // the handwritten "Classic" annotation writes itself in
      const hw = ramp(758, 776, f, ease.inOutCubic)
      const hb = hand.userData.base
      hand.scale.x = hb.w * hw
      hand.geometry.attributes.uv.setX(1, (600 + 320 * hw) / 1920); hand.geometry.attributes.uv.setX(3, (600 + 320 * hw) / 1920)
      hand.geometry.attributes.uv.needsUpdate = true
      hand.visible = hw > 0 && !E.options.noType
      daily.visible = brew.visible = !E.options.noType

      const r = E.renderer
      r.setRenderTarget(rt)
      r.autoClear = false
      r.setClearColor(0x000000, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.autoClear = true
      fx.flash = [.26, .14, .05].map(c => c * Math.exp(-Math.max(0, f - BURST) / 2.2) * (f >= BURST ? 1 : 0))
      fx.vignette = lerp(.5, .18, ramp(722, 748, f))
      fx.paper = lerp(.1, .55, ramp(722, 748, f))
    },
  }
}
