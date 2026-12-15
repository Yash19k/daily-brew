import * as T from 'three'
import { filmBottle, ingredientLibrary } from '../engine/materials.js'
import { PRODUCTS } from '../engine/assets.js'
import { screenLayer, shaderQuad, quad, placeQuad, NOISE_GLSL } from '../engine/layers.js'
import { textCanvas, canvasTexture } from '../engine/text.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, TAU } from '../engine/util.js'
const THREE = T
const { smoothstep } = T.MathUtils

// SCENE 07 — THE PERFECT POUR (frames 984–1172)
// The tumbler, drink, stream and splash below are the storefront's own
// serving animation (frontend/src/pour.js), re-shot with a perspective
// camera and film timing: slow-motion ice, the cap twisted off, the pour,
// then a top-down macro where the ice turns like the sun mark.
// The tumbler is a continuous turned profile with a rounded lip, heavy foot
// and fine vertical fluting. The rear wall renders before the contents.
function tumblerGeometry() {
  const profile = [[0,0], [.87,0], [.94,.015], [.972,.04], [.99,.09], [.99,.12]]
  for (let i = 0; i <= 24; i++) {
    const y = .16 + 2.18 * i / 24
    profile.push([.982 + .045 * y, y])
  }
  profile.push([1.087,2.36], [1.08,2.372], [1.06,2.376], [1.04,2.366], [1.036,2.34],
    [.948,.34], [.941,.3], [.91,.25], [.85,.225], [0,.225])
  const geo = new THREE.LatheGeometry(profile.map(([r,y]) => new THREE.Vector2(r,y)), 256)
  const pos = geo.attributes.position
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), y = pos.getY(i), z = pos.getZ(i)
    const depth = .017 * smoothstep(y,.1,.32) * (1 - smoothstep(y,1.24,1.85))
    const scale = 1 - depth * (.5 + .5 * Math.cos(32 * Math.atan2(x,z)))
    pos.setXYZ(i, x * scale, y, z * scale)
  }
  geo.computeVertexNormals()
  return geo
}

// All colours below are authored in display space. Analytic reflections and
// absorption keep the small scene to a single pass on mobile.
const surfaceShader = `
  varying vec3 p, n;
  uniform float t, fill, agitation;
  float band(float x, float width) { return exp(-x*x/(width*width)); }
`

const crystalFragment = surfaceShader + `
  uniform float sideSign;
  void main() {
    if (sideSign * p.z < 0.) discard;
    vec3 N = normalize(n);
    float x = N.x;
    float fresnel = pow(1. - abs(N.z), 3.);
    float panel = .68 * band(x+.58,.062) + .38 * band(x-.68,.036)
                + .94 * band(x+.88,.022) + .8 * band(x-.92,.018)
                + .18 * band(x+.42,.22);
    float foot = 1. - smoothstep(.12,.29,p.y);
    float rim = smoothstep(2.33,2.37,p.y);
    float edge = max(rim,foot);
    float streaks = .5 + .5*sin(51.*N.y + 1.6*x + 4.*p.y);
    float dark = band(x-.83,.075) + band(x+.78,.053);
    float shine = panel + .56*fresnel + edge*(.22 + .73*streaks);
    vec3 c = mix(vec3(.21,.084,.034),vec3(1.,.94,.82),smoothstep(.01,.59,shine));
    c += .15*band(x+.59,.015);
    float alpha = clamp(.045 + .70*shine + .45*dark + .25*edge, .0, .99);
    gl_FragColor = vec4(c,alpha);
  }
`

const drinkVertex = surfaceShader + `
  void main(){
    p = position;
    p.xz *= .925 + .043*fill*position.y;
    float r = length(p.xz);
    float ripple = sin(24.*r - 16.*t) + .6*cos(12.*p.x + 20.*p.z + 11.*t);
    float meniscus = .036*smoothstep(.94,.99,r);
    p.y = .226 + (fill + meniscus + .024*agitation*ripple)*position.y;
    n = normalMatrix*normal;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(p,1.);
  }
`

const drinkFragment = surfaceShader + `
  uniform float roast;
  void main() {
    float edge = pow(min(1., abs(p.x)), 4.);
    vec3 coffee = mix(vec3(.138,.046,.014),vec3(.224,.079,.022),roast);
    float light = .26 + .6*edge + .24*band(p.x-.73,.18);
    vec3 c = coffee + vec3(.53,.17,.02)*light*(.55+.34*p.y);
    float h = p.y - fill - .226;
    float foamBand = band(h+.032, .023);
    if (normalize(n).y > .52 && abs(h) < .09) {
      vec3 normal = normalize(cross(dFdx(p), dFdy(p)));
      float r = length(p.xz);
      float glint = band(normal.x-.24, .10) + .96*band(normal.z+.21, .075);
      c = coffee + vec3(.31,.14,.055) * (glint + .57*r);
      vec2 grid = p.xz * 23.;
      float bubbles = band(length(fract(grid)-.5)-.29,.14);
      float foam = smoothstep(.74,1.0,r) + agitation*(1.-smoothstep(.16,.43,r));
      c += vec3(.57,.38,.17) * foam*(.51 + bubbles);
    } else {
      c += vec3(.65,.42,.23)*foamBand + .105*band(p.x+.57,.1);
    }
    gl_FragColor = vec4(c, .96 - .22*edge);
  }
`

// The stream starts tangent to the lip, accelerates vertically and narrows
// as it falls. Separate leading/trailing times let the final drops clear.
const streamVertex = surfaceShader + `
  uniform vec3 mouth;
  uniform vec2 span;
  uniform float targetY;
  void main(){
    float u = mix(span.x, span.y, position.y + .5);
    float phase = 24.*u - 18.*t;
    float wobble = .006*sin(phase) + .003*sin(2.7*phase + 2.*position.x);
    float radius = (.14 + wobble) / sqrt(1. + 1.9*u);
    radius *= .33 + .67*agitation;
    vec3 axis = vec3(mouth.x*(1.-u) + wobble,
                    mix(mouth.y, targetY, .15*u+.85*u*u),
                    mouth.z*(1.-u) + .005*cos(phase));
    vec3 across = normalize(vec3((mouth.y-targetY)*(.15+1.7*u),-mouth.x,0.));
    p = vec3(position.x, u, position.z);
    n = vec3(normal.x + wobble*6.,normal.y,normal.z);
    vec3 world = axis + radius*(position.x*across + vec3(0,0,position.z));
    gl_Position = projectionMatrix * modelViewMatrix * vec4(world,1.);
  }
`

const streamFragment = surfaceShader + `
  void main(){
    float x = n.x;
    float wave = sin(58.*p.y - 35.*t);
    float glint = band(x+.62,.11) + .72*band(x-.8,.09);
    vec3 c = mix(vec3(.225,.054,.013),vec3(.91,.39,.1), pow(abs(p.x),1.85));
    c += vec3(.8,.72,.54)*glint*(.8 + .18*wave);
    gl_FragColor = vec4(c,.975);
  }
`


const BACK = `
uniform vec2 uRes; uniform float uTop; varying vec2 vUv;
${NOISE_GLSL}
void main(){
  vec2 px = vUv*uRes;
  vec3 a = vec3(.985,.93,.85), b = vec3(.95,.76,.52);
  float g = exp(-pow(length((px-vec2(uRes.x*.42,uRes.y*.42))/vec2(760.,620.)),2.));
  vec3 c = mix(b, a, g);
  c += vec3(.05,.03,.0)*g;
  // top-down: a warm table with a soft sun-like halo around the glass
  float r = length(px-uRes*.5);
  vec3 table = mix(vec3(.96,.86,.7), vec3(.85,.62,.38), smoothstep(200.,900.,r));
  float rays = step(.5,fract(atan(px.y-uRes.y*.5,px.x-uRes.x*.5)/6.2831*56.))*smoothstep(330.,380.,r)*(1.-smoothstep(560.,700.,r))*.1;
  table = mix(table, vec3(1.,.95,.82), rays);
  gl_FragColor = vec4(mix(c, table, uTop),1.);
}`

const floor = -2.96
const glassX = -1.22

export function s07(E) {
  const { W, H } = E
  const product = PRODUCTS.classic
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(28, W / H, .05, 200)
  const back = screenLayer(W, H)
  const bq = shaderQuad(W, H, BACK, { uTop: { value: 0 } })
  back.scene.add(bq)
  const bottle = filmBottle(product, E.assets.labels.classic)
  scene.add(bottle.group)
  const cap = bottle.cap
  const glass = new T.Group()
  glass.position.set(glassX, floor, 0)
  scene.add(glass)
  const uniforms = {
    t: { value: 0 }, fill: { value: 0 }, agitation: { value: 0 }, roast: { value: 0 },
    mouth: { value: new T.Vector3() }, span: { value: new T.Vector2() }, targetY: { value: 0 },
  }
  const meshes = []
  function layer(geometry, vertexShader, fragmentShader, order, extra = {}) {
    const material = new T.ShaderMaterial({ uniforms: { ...uniforms, ...extra }, vertexShader, fragmentShader, transparent: true, depthWrite: false })
    const mesh = new T.Mesh(geometry, material)
    mesh.renderOrder = order
    meshes.push(mesh)
    glass.add(mesh)
    return mesh
  }
  const shadowGeo = new T.PlaneGeometry(4.5, 4.5)
  function shadow(x, z, scale) {
    const mesh = layer(shadowGeo,
      'varying vec2 v; void main(){v=uv-.5; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      `varying vec2 v;
       void main(){
         float d = length(v);
         float a = .81*(1.-smoothstep(.14,.25,d)) + .25*exp(-21.*d*d);
         gl_FragColor = vec4(.05,.017,.008,min(a,.94)*.55);
       }`, -5)
    mesh.rotation.x = -Math.PI / 2
    mesh.position.set(x, 0, z)
    mesh.scale.setScalar(scale)
    return mesh
  }
  shadow(0, 0, 1.04)
  const bottleShadow = shadow(2.34, -.22, .75)
  const shell = tumblerGeometry()
  for (const sign of [-1, 1]) {
    layer(shell, surfaceShader + `
      void main(){
        p = position;
        n = normalMatrix*normal;
        gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`, crystalFragment, sign * 5, { sideSign: { value: sign } })
  }
  const lib = ingredientLibrary()
  const cubes = Array.from({ length: 5 }, (_, i) => {
    const cube = lib.ice(i)
    cube.children[0].material.depthWrite = true
    cube.scale.setScalar(i === 4 ? .89 : .97)
    glass.add(cube)
    return cube
  })
  const heroIce = lib.ice(7)
  heroIce.children[0].material.depthWrite = true
  scene.add(heroIce)
  const rings = [new T.Vector2(0, 0), new T.Vector2(1, 0), new T.Vector2(1, .99), new T.Vector2(1, .999)]
  for (let i = 52; i >= 0; i--) rings.push(new T.Vector2(i / 52, 1))
  const drink = layer(new T.LatheGeometry(rings, 96), drinkVertex, drinkFragment, 2)
  drink.material.depthWrite = true
  const stream = layer(new T.CylinderGeometry(1, 1, 1, 20, 64), streamVertex, streamFragment, 3)
  stream.frustumCulled = false
  const splash = new T.InstancedMesh(new T.SphereGeometry(1, 8, 6), new T.ShaderMaterial({ vertexShader: 'void main(){ gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.); }', fragmentShader: 'void main(){ gl_FragColor=vec4(.894,.592,.263,1.); }' }), 34)
  splash.frustumCulled = false
  glass.add(splash)
  const particle = new T.Object3D()

  // words land exactly on the action
  const front = screenLayer(W, H)
  const word = (text, x, y, size = 190, color = '#291710') => {
    const tc = textCanvas(text, { font: 'Anton', size, color, tracking: -2, res: 1.5, pad: .08 })
    const m = quad(canvasTexture(tc.canvas), { x: x - tc.width / 2, y: y - tc.height / 2, w: tc.width, h: tc.height, texW: tc.width, texH: tc.height })
    front.scene.add(m)
    return m
  }
  const wIce = word('ICE.', 360, 300)
  const wPour = word('POUR.', 380, 520)
  const wEnjoy = word('ENJOY.', 960, 985, 130, '#291710')

  return {
    transitionIn: p => ({ mode: 3, p: ease.inOutSine(p) }),
    render(rt, tt, f, fx) {
      const t = f / 30
      // --- choreography (film frames)
      const lift = ramp(1036, 1056, f, ease.inOutCubic)
      const tilt = ramp(1054, 1066, f, ease.inOutCubic)
      const leave = ramp(1124, 1146, f, ease.inCubic)
      const pour = ramp(1064, 1068, f) * (1 - ramp(1120, 1126, f))
      const fill = 1.64 * ramp(1067, 1126, f, x => 1 - (1 - x) ** 1.6)
      uniforms.t.value = t
      uniforms.fill.value = fill
      uniforms.agitation.value = pour
      drink.visible = fill > .001
      // cap: twisted off and lifted away before the pour
      const tw = ramp(1046, 1058, f, ease.inOutCubic)
      cap.rotation.y = -tw * 4.2
      cap.position.y = ramp(1052, 1062, f, ease.inCubic) * 1.4
      cap.visible = f < 1062
      bottleShadow.visible = lift < .04
      const enter = 1 - ramp(1024, 1044, f, ease.outCubic)
      bottle.group.position.set(1.12 - .16 * lift + 5.65 * leave + enter * 4, floor + 2 + 2.61 * lift - .42 * leave, -.22 * (1 - lift))
      bottle.group.rotation.set(0, .11 - .11 * tilt, 2.04 * tilt + .026 * pour * Math.sin(t * 2.5) - 1.64 * leave)
      bottle.group.visible = f >= 1022 && f < 1146
      uniforms.mouth.value.set(-.15, 1.925, 0).applyQuaternion(bottle.group.quaternion).add(bottle.group.position).sub(glass.position)
      uniforms.span.value.set(ramp(1118, 1126, f), ramp(1064, 1074, f))
      uniforms.targetY.value = .22 + fill
      stream.visible = f > 1064 && f < 1127
      splash.visible = f > 1067 && f < 1127
      if (splash.visible) {
        for (let i = 0; i < splash.count; i++) {
          const phase = (t * 3.3 + i * .387) % 1
          const r = .09 + phase * (.22 + .26 * Math.cos(i * 2) ** 2)
          const size = (.011 + .025 * Math.sin(i) ** 2) * pour
          particle.position.set(r * Math.sin(i * 7), .22 + fill + phase * (1 - phase) * (.42 + .5 * Math.cos(i) ** 2), r * Math.cos(i * 7))
          particle.scale.set(size, size * (1 + phase), size)
          particle.updateMatrix()
          splash.setMatrixAt(i, particle.matrix)
        }
        splash.instanceMatrix.needsUpdate = true
      }
      // ice: slow-motion drops, one per beat-eighth; then a slow turn in the top view
      const top = ramp(1134, 1150, f, ease.inOutCubic)
      cubes.forEach((cube, i) => {
        const a = i * Math.PI / 2 + .56 + top * (f - 1134) / 30 * .5
        const at = i === 0 ? 992 : 1004 + i * 6
        const drop = ramp(at, at + 13, f, ease.inQuad ?? (x => x * x))
        const bounce = ramp(at + 13, at + 20, f)
        const radius = i === 4 ? .055 : .527
        const rock = Math.sin(t * 4 + i) * pour
        const float = Math.max(i === 4 ? 1.46 : .71, .226 + fill + (i === 4 ? .095 : -.118))
        cube.visible = f >= at && !(i === 0 && f < 1005)
        cube.position.set(radius * Math.cos(a) + .034 * rock, lerp(5.65, float, drop * drop) + .78 * bounce * (1 - bounce) + .04 * rock, radius * Math.sin(a))
        cube.rotation.set(.11 * rock - .3 * i, (1 - drop) * 2 + i * .67 + a * top, .5 * rock + .32 * i + (1 - drop) * 3)
      })
      // --- camera: out of the ice, a low hero angle, then straight down over the glass
      const g = new T.Vector3(glassX, floor + 1.2, 0)
      const out = ramp(992, 1010, f, ease.inOutCubic)
      let pos = new T.Vector3(lerp(glassX + .2, glassX + 1.6, out), lerp(floor + 1.7, floor + 3.3, out), lerp(1.0, 9.6, out))
      let look = new T.Vector3(glassX + .6 * out, floor + lerp(1.4, 1.6, out), 0)
      const dolly = ramp(1004, 1124, f, ease.inOutSine)
      pos.x += dolly * .9; pos.z -= dolly * 1.2
      look.x += dolly * 1.1; look.y += dolly * .5
      look.x -= 1.5 * out
      const pull = ramp(1030, 1050, f, ease.inOutCubic) * (1 - ramp(1066, 1090, f, ease.inOutCubic))
      pos.z += pull * 5.5; pos.y += pull * 2.0; look.y += pull * 2.3; look.x += pull * .7
      const topPos = new T.Vector3(glassX, floor + 9.5, .001), topLook = new T.Vector3(glassX, floor + 1, 0)
      pos.lerp(topPos, top); look.lerp(topLook, top)
      camera.position.copy(pos)
      camera.up.set(0, 1, 0)
      if (top > .5) camera.up.set(0, 0, -1)
      camera.lookAt(look)
      camera.fov = lerp(28, 22, top)
      camera.aspect = W / H
      camera.updateProjectionMatrix()
      bq.material.uniforms.uTop.value = top
      // the ice cube from the previous shot leaves the lens and drops into the glass (becoming cube 0)
      {
        const k = ramp(994, 1005, f, ease.inCubic)
        const dir = camera.getWorldDirection(new T.Vector3())
        const from = camera.position.clone().addScaledVector(dir, .78 + ramp(984, 994, f) * .45)
        const to = new T.Vector3(glassX + .527 * Math.cos(.56), floor + 4.2, .527 * Math.sin(.56))
        heroIce.position.lerpVectors(from, to, k)
        heroIce.rotation.set(f * .05, f * .07 + 1, .3)
        heroIce.scale.setScalar(lerp(.7, .97, k))
        heroIce.visible = f < 1005
      }
      // words
      const hit = (m, at, dx = 0) => { const s = spring((f - at) / 30, { freq: 2.6, damp: .45 }); placeQuad(m, { s: lerp(1.25, 1, Math.min(1, s)), dy: -30 * (1 - Math.min(1, s)), opacity: ramp(at, at + 4, f) }) }
      hit(wIce, 1005); hit(wPour, 1066); hit(wEnjoy, 1150)
      wIce.visible = wPour.visible = wEnjoy.visible = !E.options.noType
      wIce.material.uniforms.uOpacity.value *= 1 - ramp(1128, 1136, f)
      wPour.material.uniforms.uOpacity.value *= 1 - ramp(1128, 1136, f)

      const r = E.renderer
      r.setRenderTarget(rt)
      r.autoClear = false
      r.setClearColor(0x000000, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.render(front.scene, front.camera)
      r.autoClear = true
      fx.vignette = lerp(.25, .4, top)
      fx.paper = .3
    },
  }
}
