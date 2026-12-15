import * as T from 'three'

// The storefront hero's floating props (stage.js `props`): x, y as fractions
// of the viewport, size, base angle, ice flag. Beans show for Classic,
// hazelnuts for Hazelnut, ice for both.
export const HERO_PROPS = [
  [.18, .217, .067, 1.1], [.315, .64, .084, -.83], [.71, .235, .097, .43, 1], [.855, .6, .058, -.68],
  [.641, .734, .083, 1.2], [.073, .58, .098, -.45, 1], [.927, .23, .049, -1.2],
]

export function makeHeroProps(lib, scene) {
  return HERO_PROPS.map(([x, y, size, a, ice], i) => {
    const g = new T.Group()
    const parts = ice ? [lib.ice(i)] : [lib.bean(i), lib.nut(i)]
    g.add(...parts)
    scene.add(g)
    return { x, y, size, a, ice: !!ice, g, parts }
  })
}

// Pose a prop exactly as stage.js does for the hero (progress 0).
export function heroPropPose(prop, i, W, H, unit, time = 0, flavour = 'classic') {
  const { x, y, size, a, g, ice, parts } = prop
  if (!ice) { parts[0].visible = flavour === 'classic'; parts[1].visible = !parts[0].visible }
  const pos = new T.Vector3((x - .5) * W * unit, ((.5 - y) * H + Math.sin(time * 1.1 + i) * 6) * unit, 0)
  const scale = size * Math.min(H, W * .99) * unit
  const rot = new T.Euler(.23 * Math.sin(time * .75 + i), .45 * Math.cos(i + time * .36), a + .17 * Math.sin(time * .56 + i))
  return { pos, scale, rot }
}

// Soft contact shadow as drawn by the site's .shadow element.
export const SHADOW_FRAG = `
uniform vec2 uRes; uniform vec2 uCenter; uniform vec2 uSize; uniform float uAlpha; varying vec2 vUv;
void main(){
  vec2 px = vUv*uRes;
  vec2 d = (px-uCenter)/(uSize*.5);
  float r = length(d);
  float a = (1.-smoothstep(0.,.69,r))*.4 + (1.-smoothstep(.4,.95,r))*.06;
  gl_FragColor = vec4(.188,.075,.027, a*uAlpha);
}`

// ---------------------------------------------------------------------------
// The storefront first screen, rebuilt in the film engine for either flavour:
// the site's own background and type layers (captured from the live page),
// the repo's bottle and props, the site's camera. Scenes animate it via `set`.
import { filmBottle, ingredientLibrary } from '../engine/materials.js'
import { screenLayer, quad, placeQuad, shaderQuad } from '../engine/layers.js'
import { heroCamera, heroPose } from '../engine/core.js'
import { PRODUCTS } from '../engine/assets.js'

export function heroStage(E, flavour) {
  const { W, H } = E
  const A = E.assets
  const L = A.site[flavour]
  const { camera, unit } = heroCamera(W, H)
  const scene = new T.Scene()
  const lib = ingredientLibrary()
  const bottle = filmBottle(PRODUCTS[flavour], A.labels[flavour])
  scene.add(bottle.group)
  const props = makeHeroProps(lib, scene)
  const back = screenLayer(W, H)
  const bg = quad(L.bg, { x: 0, y: 0, w: W, h: H, z: -500 })
  const shadow = shaderQuad(W, H, SHADOW_FRAG, { uCenter: { value: new T.Vector2(910, 961.5) }, uSize: { value: new T.Vector2(583, 64.8) }, uAlpha: { value: 1 } }, { transparent: true, z: -400 })
  const daily = quad(L.h1, { x: 80, y: 300, w: 640, h: 330, sub: [80, 300, 640, 330], z: -300 })
  const brew = quad(L.h1, { x: 1170, y: 300, w: 690, h: 330, sub: [1170, 300, 690, 330], z: -300 })
  const hand = quad(L.hand, { x: 600, y: 170, w: 320, h: 120, sub: [600, 170, 320, 120], z: -200 })
  back.scene.add(bg, shadow, daily, brew, hand)
  const front = screenLayer(W, H)
  const ui = {
    header: quad(L.header, { x: 0, y: 0, w: W, h: 120, sub: [0, 0, W, 120], z: 0 }),
    motto: quad(L.motto, { x: 80, y: 750, w: 460, h: 180, sub: [80, 750, 460, 180], z: 0 }),
    select: quad(L.select, { x: 1530, y: 800, w: 320, h: 160, sub: [1530, 800, 320, 160], z: 0 }),
    micro: quad(L.micro, { x: 80, y: 975, w: 1000, h: 60, sub: [80, 975, 1000, 60], z: 0 }),
  }
  Object.values(ui).forEach(q => { q.visible = false; front.scene.add(q) })
  const state = { spin: 0, time: 0, dx: 0, dy: 0, s: 1, bottleOn: true, propsK: 1, words: 1, wordsDx: 0, hand: 1, shadow: 1, bgOpacity: 1, ui: 0, extra: null }
  return {
    camera, unit, scene, back, front, bottle, props, lib, bg, daily, brew, hand, shadow, ui, state,
    pose(st = {}) {
      Object.assign(state, st)
      const hp = heroPose(W, H, { spin: state.spin, time: state.time })
      bottle.group.position.copy(hp.position).add(new T.Vector3(state.dx * unit, -state.dy * unit, 0))
      bottle.group.rotation.copy(hp.rotation)
      bottle.group.scale.setScalar(hp.scale * state.s)
      bottle.group.visible = state.bottleOn
      for (const [i, pr] of props.entries()) {
        const pp = heroPropPose(pr, i, W, H, unit, state.time, flavour)
        pr.g.position.copy(pp.pos)
        pr.g.rotation.copy(pp.rot)
        pr.g.scale.setScalar(pp.scale * state.propsK)
        pr.g.visible = state.propsK > .001
      }
      placeQuad(daily, { dx: -state.wordsDx, opacity: state.words })
      placeQuad(brew, { dx: state.wordsDx, opacity: state.words })
      hand.material.uniforms.uOpacity.value = state.hand
      shadow.material.uniforms.uAlpha.value = state.shadow
      bg.material.uniforms.uOpacity.value = state.bgOpacity
      Object.values(ui).forEach(q => { q.visible = state.ui > 0; q.material.uniforms.uOpacity.value = state.ui })
    },
    draw(rt, clear = true) {
      const r = E.renderer
      r.setRenderTarget(rt)
      r.autoClear = false
      if (clear) { r.setClearColor(0x000000, 1); r.clear(true, true, true) }
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      if (state.ui > 0) r.render(front.scene, front.camera)
      if (state.extra) state.extra(r)
      r.autoClear = true
    },
  }
}
