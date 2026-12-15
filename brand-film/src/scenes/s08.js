import * as T from 'three'
import { filmBottle } from '../engine/materials.js'
import { PRODUCTS } from '../engine/assets.js'
import { screenLayer, shaderQuad, quad, placeQuad, NOISE_GLSL } from '../engine/layers.js'
import { textCanvas, canvasTexture } from '../engine/text.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, TAU } from '../engine/util.js'

// SCENE 08 — THE IMPOSSIBLE SIX-PACK (frames 1166–1324)
// Match cut from the glass rim to a bottle cap. On each beat another bottle
// arrives with its own move while a giant numeral counts. From above the six
// make a sunrise; then they lock into the storefront's six-pack formation
// (stage.js), and the camera dives for the label.
const RING = 2.9
const BEATS = [1170, 1185, 1200, 1215, 1230, 1245]
// stage.js six-pack offsets, in bottle heights: [x, depth]
const PACK = [[0, 0], [-.38, -.18], [.38, -.18], [-.22, -.59], [.18, -.59], [.55, -.59]]

const FLOOR = `
uniform vec3 uB[6]; uniform float uRays, uT; varying vec3 vW;
${NOISE_GLSL}
void main(){
  vec2 p = vW.xz;
  float r = length(p);
  vec3 c = mix(vec3(.975,.935,.87), vec3(.93,.84,.72), smoothstep(4.,26.,r));
  // printed sunrise rays radiating from the centre of the ring
  float a = atan(p.y,p.x);
  float rays = step(.5, fract(a/6.2831*36.+.25))*smoothstep(1.2,1.5,r)*(1.-smoothstep(5.5,7.5,r));
  c = mix(c, vec3(.957,.667,.333), rays*.55*uRays);
  float disc = 1.-smoothstep(1.0,1.04,r);
  c = mix(c, vec3(.784,.263,.09), disc*uRays);
  // soft contact shadows under each bottle
  float sh = 0.;
  for(int i=0;i<6;i++){ vec2 d = (p-uB[i].xy); sh += exp(-dot(d,d)*2.2)*uB[i].z; }
  c *= 1.-.32*clamp(sh,0.,1.);
  gl_FragColor = vec4(c,1.);
}`

export function s08(E) {
  const { W, H } = E
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(26, W / H, .05, 300)
  const back = screenLayer(W, H)
  back.scene.add(shaderQuad(W, H, 'uniform vec2 uRes; varying vec2 vUv; void main(){ vec3 c=mix(vec3(.985,.955,.9), vec3(.93,.84,.72), smoothstep(.0,.75,vUv.y)); gl_FragColor=vec4(c,1.); }'))
  const floorScene = new T.Scene()
  const mid = screenLayer(W, H)
  const floorMat = new T.ShaderMaterial({
    uniforms: { uB: { value: Array.from({ length: 6 }, () => new T.Vector3()) }, uRays: { value: 0 }, uT: { value: 0 } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: FLOOR,
  })
  const floor = new T.Mesh(new T.PlaneGeometry(80, 80), floorMat)
  floor.rotation.x = -Math.PI / 2
  floor.position.y = -2
  floorScene.add(floor)
  const art = E.assets.labels.classic
  const bottles = BEATS.map(() => { const b = filmBottle(PRODUCTS.classic, art); scene.add(b.group); return b })

  // the counting numeral and the two lines of type
  const nums = [1, 2, 3, 4, 5, 6].map(n => {
    const tc = textCanvas(String(n), { font: 'Anton', size: 760, color: '#EDC695', res: 1, pad: .05 })
    const m = quad(canvasTexture(tc.canvas), { x: 960 - tc.width / 2, y: 470 - tc.height / 2, w: tc.width, h: tc.height, texW: tc.width, texH: tc.height, z: -100 })
    mid.scene.add(m)
    return m
  })
  const front = screenLayer(W, H)
  const line = (text, x, y, size, color, align = 'left') => {
    const tc = textCanvas(text, { font: 'Anton', size, color, tracking: -2, res: 1.5, pad: .06 })
    const m = quad(canvasTexture(tc.canvas), { x: align === 'left' ? x : x - tc.width, y, w: tc.width, h: tc.height, texW: tc.width, texH: tc.height })
    front.scene.add(m)
    return m
  }
  const six = line('6 BOTTLES.', 96, 56, 150, '#291710')
  const ml = line('200 ML EACH.', 1824, 860, 130, '#C84317', 'right')

  const ringPos = i => { const a = -Math.PI / 2 + i * TAU / 6; return new T.Vector3(Math.cos(a) * RING, 0, -Math.sin(a) * RING) }
  const packPos = i => new T.Vector3(PACK[i][0] * 4.3, 0, PACK[i][1] * 4.3 + .9)

  return {
    transitionIn: p => ({ mode: 3, p: ease.inOutSine(p) }),
    transitionOut: p => ({ mode: 3, p }),
    render(rt, t, f, fx) {
      // arrivals, each with its own physics
      bottles.forEach((b, i) => {
        const at = BEATS[i]
        const k = clamp((f - at) / 30)
        const sp = spring((f - at) / 30, { freq: 2.4, damp: .5 })
        let p = ringPos(i).clone(), rotY = 0, squash = 0, vis = f >= at - 12
        switch (i) {
          case 0: break
          case 1: { p.y += (1 - ease.inQuart(Math.min(1, (f - at + 10) / 10))) * 9; squash = f >= at ? Math.exp(-(f - at) / 4) * Math.sin((f - at) / 2.2) * .07 : 0; break }
          case 2: { p.x -= (1 - sp) * 9; rotY = (1 - sp) * -1.2; break }
          case 3: { p.y -= (1 - ease.outBack(Math.min(1, Math.max(0, (f - at + 6) / 14)))) * 4.4; break }
          case 4: { p.x += (1 - ease.outCubic(Math.min(1, Math.max(0, (f - at + 8) / 16)))) * 9; rotY = (1 - ease.outCubic(clamp((f - at + 8) / 22))) * 9; break }
          case 5: { const q = Math.min(1, Math.max(0, (f - at + 10) / 10)); p.y += (1 - ease.inCubic(q)) * 9; rotY = (1 - q) * 5; squash = f >= at ? Math.exp(-(f - at) / 4) * Math.sin((f - at) / 2.2) * .06 : 0; break }
        }
        // settle into the storefront's six-pack formation
        const lock = ramp(1274 + i, 1292 + i, f, ease.inOutCubic)
        p.lerp(packPos(i), lock)
        b.group.position.set(p.x, p.y, p.z)
        b.group.scale.set(1 + squash, 1 - squash * 1.6, 1 + squash)
        b.group.rotation.set(0, rotY + lerp(.4 + i * .1, PACK[i][0] * .56 + .12, lock), 0)
        b.group.visible = vis
        floorMat.uniforms.uB.value[i].set(p.x, p.z, vis ? clamp(1 - Math.max(0, p.y) / 4) : 0)
      })
      floorMat.uniforms.uRays.value = ramp(1250, 1262, f) * (1 - ramp(1276, 1290, f))
      // camera: from straight above the first cap, down to a slow orbit,
      // up again for the sunrise, back for the pack, then into the label
      const key = (keys) => { for (let i = 1; i < keys.length; i++) if (f <= keys[i][0]) { const [f0, a] = keys[i - 1], [f1, b] = keys[i]; return lerp(a, b, ease.inOutCubic(inv(f0, f1, f))) } return keys[keys.length - 1][1] }
      const height = key([[1166, 4.3], [1172, 4.7], [1194, 4.2], [1246, 4.8], [1262, 25], [1272, 25], [1290, 3.0], [1324, 2.4]])
      const dist = key([[1166, .01], [1172, .01], [1194, 18], [1246, 17.5], [1262, .01], [1272, .01], [1290, 17], [1306, 17], [1324, 4.6]])
      const orbit = key([[1166, 0], [1246, .55], [1262, .7], [1290, .06], [1324, 0]])
      const lookY = key([[1166, 1.9], [1172, 1.9], [1194, .3], [1246, .4], [1262, 0], [1272, 0], [1290, .2], [1306, .2], [1324, -.15]])
      const lookX = key([[1290, 0], [1324, 0]])
      const target = f < 1172 ? ringPos(0).clone().setY(1.9) : new T.Vector3(lookX, lookY, f > 1290 ? packPos(0).z : 0)
      camera.position.set(target.x + Math.sin(orbit) * dist, height, target.z + Math.cos(orbit) * dist)
      camera.up.set(0, 1, 0)
      if (dist < .1) camera.up.set(0, 0, -1)
      camera.lookAt(target)
      camera.fov = 26
      camera.aspect = W / H
      camera.updateProjectionMatrix()
      // counting numeral: each digit snaps in on its beat
      nums.forEach((m, i) => {
        const on = f >= BEATS[i] && (i === 5 || f < BEATS[i + 1])
        const s = spring((f - BEATS[i]) / 30, { freq: 3, damp: .45 })
        placeQuad(m, { s: lerp(.85, 1, Math.min(1.1, s)), opacity: on && f < 1250 ? .9 : 0 })
      })
      const s6 = spring((f - 1250) / 30, { freq: 2.4, damp: .5 }), sml = spring((f - 1292) / 30, { freq: 2.4, damp: .5 })
      placeQuad(six, { dx: -500 * (1 - s6), opacity: f >= 1250 ? 1 - ramp(1306, 1314, f) : 0 })
      placeQuad(ml, { dx: 500 * (1 - sml), opacity: f >= 1292 ? 1 - ramp(1306, 1314, f) : 0 })
      six.visible = ml.visible = !E.options.noType
      nums.forEach(m => { if (E.options.noType) m.visible = false })

      const r = E.renderer
      r.setRenderTarget(rt)
      r.autoClear = false
      r.setClearColor(0x000000, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(floorScene, camera)
      r.render(mid.scene, mid.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.render(front.scene, front.camera)
      r.autoClear = true
      fx.vignette = .18; fx.paper = .45
    },
  }
}
