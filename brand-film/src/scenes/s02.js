import * as T from 'three'
import { ingredientLibrary } from '../engine/materials.js'
import { extrudedText, textCanvas, canvasTexture } from '../engine/text.js'
import { texMaterial } from '../engine/materials.js'
import { NOISE_GLSL } from '../engine/layers.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, rng, TAU } from '../engine/util.js'

// SCENE 02 — THE COFFEE UNIVERSE (frames 110–276)
// Through the sun into a landscape made of coffee: rolling hills of roasted
// grounds, a river of glossy cold brew, woodcut mountains from the label, a
// low orange sun. IT STARTS / WITH A BEAN. stand in the land like monuments.
// The flight ends on a giant bean whose crease cracks open into the machine.
const F0 = 110
const SUN = new T.Vector3(0, 26, -330)

const TERRAIN_V = `
uniform float uT;
varying vec3 vW; varying float vH; varying vec3 vN;
${NOISE_GLSL}
float river(vec2 p){ return p.x - (sin(p.y*.045)*9. + sin(p.y*.017+1.)*6.); }
float height(vec2 p){
  float h = fbm(p*.035)*7. + fbm(p*.11+3.)*1.6 - 4.;
  float rv = abs(river(p));
  h = mix(-2.6, h, smoothstep(2.2, 7.5, rv));
  return h;
}
void main(){
  vec3 p = position;
  vec2 q = (modelMatrix*vec4(p,1.)).xz;
  float h = height(q);
  float e = .4;
  vec3 n = normalize(vec3(height(q-vec2(e,0.))-height(q+vec2(e,0.)), 2.*e, height(q-vec2(0.,e))-height(q+vec2(0.,e))));
  vN = n; vH = h;
  vec4 w = modelMatrix*vec4(p.x, h, p.z, 1.);
  vW = w.xyz;
  gl_Position = projectionMatrix*viewMatrix*w;
}`
const TERRAIN_F = `
uniform float uT; uniform vec3 uSun;
varying vec3 vW; varying float vH; varying vec3 vN;
${NOISE_GLSL}
float river(vec2 p){ return p.x - (sin(p.y*.045)*9. + sin(p.y*.017+1.)*6.); }
void main(){
  vec3 N = normalize(vN);
  vec3 V = normalize(cameraPosition - vW);
  vec3 L = normalize(uSun - vW);
  float d = length(cameraPosition - vW);
  // roasted grounds: dark granular body, lit crests against the low sun
  float g1 = h21(floor(vW.xz*14.)), g2 = vnoise(vW.xz*3.);
  vec3 grounds = mix(vec3(.11,.045,.02), vec3(.3,.13,.055), g2*.8+g1*.25);
  float rim = pow(clamp(1.-dot(N,V),0.,1.),2.5)*smoothstep(-.2,.6,dot(N,L));
  float wrap = .5+.5*dot(N,normalize(vec3(0.,1.,-.6)));
  vec3 col = grounds*(.45+.75*wrap) + vec3(1.,.55,.2)*rim*.55 + vec3(.9,.6,.3)*step(.985,g1)*.25*wrap;
  // the river of cold brew: glossy, reflecting the sun
  float rv = abs(river(vW.xz));
  float wet = 1.-smoothstep(2.6, 3.4, rv);
  vec3 R = reflect(-V, vec3(0.,1.,0.) + .05*vec3(vnoise(vW.xz*.6+uT*.8)-.5, 0., vnoise(vW.xz*.6-uT)-.5));
  float sunRef = pow(max(dot(R, normalize(uSun-vW)),0.), 220.)*2.5 + pow(max(dot(R,normalize(uSun-vW)),0.),18.)*.35;
  vec3 skyR = mix(vec3(.98,.78,.48), vec3(.99,.93,.82), clamp(R.y*2.,0.,1.));
  vec3 brew = mix(vec3(.06,.02,.008), skyR*.55, pow(1.-max(dot(V,vec3(0,1,0)),0.),3.)) + vec3(1.,.72,.38)*sunRef;
  col = mix(col, brew, wet);
  col += vec3(.8,.5,.25)*exp(-pow((rv-3.)/.35,2.))*.25; // bright bank edge
  // aerial perspective towards the sunrise
  float haze = 1.-exp(-d*.0065);
  col = mix(col, vec3(.97,.72,.45), haze*.85);
  gl_FragColor = vec4(col,1.);
}`

const SKY_F = `
uniform vec3 uSunDir; varying vec3 vDir;
${NOISE_GLSL}
void main(){
  vec3 d = normalize(vDir);
  float y = d.y;
  vec3 col = mix(vec3(.98,.76,.46), vec3(1.,.95,.86), smoothstep(-.02,.45,y));
  float c = max(dot(d,uSunDir),0.);
  float ang = acos(clamp(c,-1.,1.));
  vec3 up = vec3(0.,1.,0.); vec3 sx = normalize(cross(uSunDir, up)); vec3 sy = cross(sx, uSunDir);
  float a = atan(dot(d,sy), dot(d,sx));
  float rays = step(.5, fract(a/6.2831*84.))*smoothstep(.2,.09,ang)*smoothstep(.05,.075,ang)*.22;
  col += vec3(1.,.97,.78)*rays;
  col = mix(col, vec3(1.,.9,.62), smoothstep(.22,.0,ang)*.55);
  float disc = 1.-smoothstep(.058,.062,ang);
  col = mix(col, mix(vec3(.957,.6,.27), vec3(.86,.33,.1), smoothstep(.0,.06,ang)*.9), disc);
  gl_FragColor = vec4(col,1.);
}`

// Woodcut mountain ridges, painted like the label's panorama
function ridgeCanvas(i, seed) {
  const w = 4096, h = 900
  const c = document.createElement('canvas'); c.width = w; c.height = h
  const g = c.getContext('2d')
  const R = rng(seed)
  const tones = ['#f0b07a', '#df884c', '#b64215', '#6e2410']
  const base = 330 + i * 70
  const edge = x => base - (140 - i * 18) * (.55 * Math.sin(x * .0016 + seed) + .3 * Math.sin(x * .0041 + seed * 2) + .15 * Math.sin(x * .011 + i)) - 12 * Math.sin(x * .05 + i) * (i > 1 ? 1 : .3)
  g.beginPath(); g.moveTo(0, h)
  for (let x = 0; x <= w; x += 6) g.lineTo(x, edge(x) + R() * 3)
  g.lineTo(w, h); g.closePath(); g.fillStyle = tones[i]; g.fill()
  // engraved contour lines and pine spikes, as on the printed label
  g.save(); g.clip()
  g.strokeStyle = i < 2 ? '#ffe3b866' : '#ffb07844'
  g.lineWidth = 2.2
  for (let k = 0; k < 9; k++) { g.beginPath(); for (let x = 0; x <= w; x += 12) g.lineTo(x, edge(x) + 26 + k * 30 + 9 * Math.sin(x * .004 + k)); g.stroke() }
  g.restore()
  if (i >= 2) {
    g.fillStyle = tones[i]
    for (let x = 0; x < w; x += 7) { const y = edge(x), hh = 3 + R() ** 4 * 9; g.beginPath(); g.moveTo(x - 4, y + 4); g.lineTo(x, y - hh); g.lineTo(x + 4, y + 4); g.fill() }
  }
  const t = canvasTexture(c)
  return t
}

export function s02(E) {
  const { W, H } = E
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(40, W / H, .1, 1200)
  const sunDir = SUN.clone().normalize()

  const sky = new T.Mesh(new T.SphereGeometry(900, 48, 24), new T.ShaderMaterial({
    uniforms: { uSunDir: { value: sunDir } },
    vertexShader: 'varying vec3 vDir; void main(){ vDir=position; vec4 w=modelMatrix*vec4(position,1.); gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: SKY_F, side: T.BackSide, depthWrite: false,
  }))
  scene.add(sky)

  // Ridges between the land and the sun
  const ridges = [0, 1, 2, 3].map(i => {
    const tex = ridgeCanvas(i, 7 + i * 13)
    const mat = texMaterial(tex, { depthWrite: false })
    mat.fragmentShader = mat.fragmentShader.replace('gl_FragColor=vec4(c.rgb*uColor+uAddC, c.a*uOpacity);', 'gl_FragColor=vec4(mix(c.rgb, vec3(.98,.8,.55), uOpacity), c.a);')
    const z = [-300, -255, -215, -185][i]
    const pw = 1600 - i * 200, ph = pw * 900 / 4096
    const m = new T.Mesh(new T.PlaneGeometry(pw, ph), mat)
    const target = [34, 22, 13, 6][i], base = 330 + i * 70
    m.position.set(0, target - ph / 2 + base / 900 * ph, z)
    m.userData.haze = [.55, .38, .2, .08][i]
    m.renderOrder = -10 + i
    scene.add(m)
    return m
  })

  const terrainMat = new T.ShaderMaterial({ uniforms: { uT: { value: 0 }, uSun: { value: SUN } }, vertexShader: TERRAIN_V, fragmentShader: TERRAIN_F })
  const terrain = new T.Mesh(new T.PlaneGeometry(420, 420, 300, 300).rotateX(-Math.PI / 2), terrainMat)
  terrain.position.set(0, 0, -100)
  scene.add(terrain)

  // Floating beans in the warm air
  const lib = ingredientLibrary()
  const R = rng(202)
  const floaters = Array.from({ length: 46 }, (_, i) => {
    const g = lib.bean(i)
    const z = 10 - R() * 190
    const p = new T.Vector3((R() - .5) * (30 + Math.abs(z) * .35), 3 + R() * 16, z)
    scene.add(g)
    return { g, p, s: .6 + R() * 1.4, rs: new T.Vector3(R() - .5, R() - .5, R() - .5), ph: R() * TAU }
  })

  // Monumental type standing in the land, with long shadows thrown at us
  const unit = .05
  const word = (text, z, x = 0) => {
    const g = extrudedText(text, { font: 'Anton', size: 180, color: '#F8EFDF', tracking: 2, res: 2, pad: .06 }, unit, { depth: 1.6, layers: 18, side: '#2a120a' })
    g.position.set(x, 0, z)
    scene.add(g)
    const sh = textCanvas(text, { font: 'Anton', size: 180, color: '#1a0904', tracking: 2, res: 1, pad: .3, blur: 9 })
    const shMat = texMaterial(canvasTexture(sh.canvas), { depthWrite: false, opacity: .55, side: T.DoubleSide })
    const L = sh.height * unit * 2.4
    const shadow = new T.Mesh(new T.PlaneGeometry(sh.width * unit, L), shMat)
    shadow.userData.L = L
    shadow.rotation.x = -Math.PI / 2
    scene.add(shadow)
    return { g, shadow, z, x, h: g.userData.h }
  }
  const w1 = word('IT STARTS', -100, 0)
  const w2 = word('WITH A BEAN.', -186, 1.5)

  // The giant bean, split in two halves so its crease can crack open
  const giant = new T.Group()
  const halves = [-1, 1].map(side => {
    const l = ingredientLibrary()
    const b = l.bean(1)
    const m = b.children[0].material
    const prev = m.onBeforeCompile
    m.uniforms.uSide = { value: side }
    m.onBeforeCompile = s => { prev(s); s.fragmentShader = s.fragmentShader.replace('return texture(field, (p + vec3(shape.z * 3.19)) / 32.) - 0.5;', 'vec3 q = p + vec3(shape.z * 3.19) - .5; vec3 fq = fract(q); q = floor(q) + fq*fq*fq*(fq*(fq*6.-15.)+10.) + .5; return texture(field, q / 32.) - 0.5;').replace('void main() {', 'uniform float uSide;\n  void main() {\n    if (shape.y > 0. ? shape.x*uSide < 0. : obj.x*uSide < 0.) discard;') }
    m.side = T.DoubleSide
    m.customProgramCacheKey = () => 'split' + side
    m.needsUpdate = true
    giant.add(b)
    return { b, l }
  })
  const glow = new T.Mesh(new T.PlaneGeometry(.12, .95), new T.ShaderMaterial({
    uniforms: { uO: { value: 0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: 'uniform float uO; varying vec2 vUv; void main(){ float x=abs(vUv.x-.5)*2.; float y=abs(vUv.y-.5)*2.; float a=exp(-x*x*4.)*(1.-pow(y,4.)); gl_FragColor=vec4(vec3(1.,.66,.28)+vec3(0.,.25,.45)*exp(-x*x*30.),a*uO); }',
    transparent: true, depthWrite: false, blending: T.AdditiveBlending,
  }))
  giant.add(glow)
  giant.position.set(1.5, 7, -236)
  giant.scale.setScalar(16)
  scene.add(giant)

  // camera path: out of the sun, low over the land, up past the words, down to the bean
  const path = new T.CatmullRomCurve3([
    new T.Vector3(0, 9, 40), new T.Vector3(0, 6.5, 0), new T.Vector3(-1, 5.5, -40), new T.Vector3(0, 9.5, -85),
    new T.Vector3(2, 7.5, -125), new T.Vector3(2, 8.5, -170), new T.Vector3(1.6, 7.4, -208), new T.Vector3(1.5, 7.1, -226.5),
  ])
  const looks = new T.CatmullRomCurve3([
    SUN.clone().add(new T.Vector3(0, 0, 0)), new T.Vector3(0, 6, -120), new T.Vector3(0, 6, -160), new T.Vector3(1, 5, -210),
    new T.Vector3(1.5, 7, -236), new T.Vector3(1.5, 7, -236), new T.Vector3(1.5, 7, -236), new T.Vector3(1.5, 7, -236),
  ])

  return {
    transitionIn: p => ({ mode: 1, r: lerp(150, 1250, ease.inCubic(p)), soft: 30, c: [960, 540] }),
    transitionOut: p => ({ mode: 4, r: lerp(2, 1100, ease.inExpo(p)), soft: 4, c: [960, 540] }),
    render(rt, t, f, fx) {
      // flight progress along the path, fast then slowing at the bean
      const key = (keys) => { for (let i = 1; i < keys.length; i++) if (f <= keys[i][0]) { const [f0, a] = keys[i - 1], [f1, b] = keys[i]; return lerp(a, b, ease.inOutSine(inv(f0, f1, f))) } return keys[keys.length - 1][1] }
      const z = key([[110, 34], [150, 4], [196, -52], [214, -86], [234, -160], [250, -222], [262, -227.2]])
      const y = key([[110, 9], [150, 6.5], [190, 6], [210, 13.5], [228, 10], [244, 7.4], [262, 7.05]])
      const x = key([[110, 0], [170, -1.2], [214, 1], [262, 1.5]])
      camera.position.set(x, y, z)
      const lk = new T.Vector3(key([[110, 0], [200, 0], [240, 1.5]]), key([[110, 6], [190, 5], [214, 4], [240, 7]]), z - 60)
      if (f > 222) lk.lerp(new T.Vector3(1.5, 7, -236), ramp(222, 242, f, ease.inOutCubic))
      // first beat: straight into the sun so the iris matches
      const sunLock = 1 - ramp(118, 146, f, ease.inOutCubic)
      lk.lerp(SUN, sunLock)
      camera.lookAt(lk)
      camera.fov = lerp(40, 34, ramp(220, 262, f))
      camera.aspect = W / H
      camera.updateProjectionMatrix()
      sky.position.copy(camera.position)
      terrainMat.uniforms.uT.value = t
      for (const r of ridges) r.material.uniforms.uOpacity.value = r.userData.haze

      // words rise out of the ground on the beat
      for (const [w, at] of [[w1, 146], [w2, 182]]) {
        const s = spring((f - at) / 30, { freq: 1.6, damp: .5 })
        w.g.scale.set(1, Math.max(.001, s), 1)
        w.g.position.y = -1.2 + w.h / 2 * s
        w.g.visible = f >= at
        w.shadow.visible = f >= at
        w.shadow.position.set(w.x, -1.05, w.z + w.shadow.userData.L * .42 * s)
        w.shadow.scale.set(1, -Math.max(.001, s), 1)
      }

      // floating beans drift and tumble
      for (const fl of floaters) {
        fl.g.position.copy(fl.p).add(new T.Vector3(Math.sin(t * .6 + fl.ph) * .6, Math.sin(t * .9 + fl.ph) * .5, 0))
        fl.g.rotation.set(fl.rs.x * t * 1.2 + fl.ph, fl.rs.y * t * 1.5, fl.rs.z * t + fl.ph)
        fl.g.scale.setScalar(fl.s)
      }
      lib.light.uTint.value.setRGB(1, .92, .85)

      // the giant bean turns to face us, then its crease cracks open with light
      const crack = ramp(246, 264, f, ease.inExpo)
      giant.rotation.set(lerp(.5, 0, ramp(190, 240, f, ease.outCubic)), lerp(-.9, 0, ramp(185, 240, f, ease.outCubic)), lerp(.35, 0, ramp(185, 240, f)))
      halves[0].b.position.x = -crack * .05
      halves[1].b.position.x = crack * .05
      halves[0].b.rotation.y = -crack * .1
      halves[1].b.rotation.y = crack * .1
      glow.position.set(0, 0, .06)
      glow.material.uniforms.uO.value = ramp(244, 258, f) * 1.1
      glow.scale.set(.4 + crack * 6, 1, 1)

      const r = E.renderer
      r.setRenderTarget(rt)
      r.setClearColor(0x000000, 1)
      r.clear()
      r.render(scene, camera)
      fx.vignette = .25
      fx.paper = .35
      fx.flash = [.3, .2, .08].map(v => v * ramp(246, 262, f, ease.inCubic))
    },
  }
}
