import * as T from 'three'
import { screenLayer, shaderQuad, NOISE_GLSL } from '../engine/layers.js'
import { liquidMaterial } from '../engine/materials.js'
import { textMesh } from '../engine/text.js'
import { dropletPanorama, dropletMaterial } from './drop.js'
import { clamp, lerp, ramp, ease, inv, smooth, rng, TAU } from '../engine/util.js'

// SCENE 01 — THE DROP (frames 0–124)
// Darkness, one glossy drop holding a miniature sunrise. A fast push in, the
// fall, a slow-motion crown splash; the ripple becomes the brand's sunrise
// and GOOD MORNING. is revealed by the expanding ring.
export const IMPACT = 70
const SURF = -6

const SURFACE = `
uniform float uT, uGraphic, uRipple, uImpact, uSun, uRays, uLit;
uniform vec2 uRes;
varying vec3 vW; varying vec2 vUv;
${NOISE_GLSL}
void main(){
  vec2 p = vW.xz;
  float r = length(p);
  // decaying concentric ripples travelling outward from the impact
  float h = 0.; float dh = 0.;
  for(int k=0;k<6;k++){
    float fk = float(k);
    float front = uRipple*(1.1+fk*.05) - fk*.55;
    float env = exp(-pow((r-front)/.42,2.))*exp(-fk*.25)*step(0.,front);
    h += sin((r-front)*9.)*env;
    dh += cos((r-front)*9.)*env*9.;
  }
  dh *= uImpact;
  vec3 N = normalize(vec3(p.x/max(r,.001)*dh*.06, 1., p.y/max(r,.001)*dh*.06));
  vec3 V = normalize(cameraPosition - vW);
  vec3 R = reflect(-V, N);
  // reflection of the narrow warm light and its beam
  vec3 Lb = normalize(vec3(-.08,.32,-.95));
  float key = pow(max(dot(R, Lb),0.), 1400.)*.9 + exp(-pow((R.x+.08)/.012,2.))*smoothstep(.15,.3,R.y)*(1.-smoothstep(.3,.5,R.y))*.35;
  float fres = pow(1.-max(dot(N,V),0.),4.);
  vec3 real = vec3(.02,.008,.004) + vec3(.5,.2,.05)*fres*.3 + vec3(1.,.78,.5)*key;
  real *= uLit;
  real += vec3(.25,.1,.03)*abs(h)*uImpact*.25;
  // graphic sunrise, as printed in the brand's sun mark
  vec3 espresso = vec3(.161,.09,.063);
  vec3 orange = vec3(.784,.263,.09);
  vec3 gold = vec3(.957,.667,.333);
  float sunR = uSun;
  float disc = 1.-smoothstep(sunR-.02, sunR+.02, r);
  float ang = atan(p.y,p.x);
  float rays = step(.5, fract(ang/6.2831*28.))*smoothstep(sunR+.25, sunR+.32, r)*(1.-smoothstep(sunR+.9*uRays+.3, sunR+1.0*uRays+.35, r));
  float halo = exp(-pow((r-sunR)/.6,2.))*.35;
  vec3 graphic = espresso + (gold-espresso)*halo*.35;
  graphic = mix(graphic, orange, rays*.9*uRays);
  graphic = mix(graphic, mix(gold, orange, smoothstep(0.,sunR,r)*.65), disc);
  // ripple rings remain as fine engraved lines over the print
  float line = 0.;
  for(int k=0;k<6;k++){ float front=uRipple*(1.1+float(k)*.05)-float(k)*.55; line += exp(-pow((r-front)/.018,2.))*step(0.,front); }
  graphic = mix(graphic, gold, clamp(line,0.,1.)*.35*(1.-disc));
  float paper = fbm(p*6.)*.06;
  graphic *= 1.-paper;
  gl_FragColor = vec4(mix(real, graphic, uGraphic), 1.);
}`

const BACK = `
uniform vec2 uRes; uniform float uT, uLight, uGraphic; varying vec2 vUv;
${NOISE_GLSL}
void main(){
  vec2 px = vUv*uRes;
  // a single narrow warm beam from the upper left, with floating motes
  vec2 dir = normalize(vec2(.62,.78));
  vec2 o = vec2(uRes.x*.18, -uRes.y*.1);
  float across = dot(px-o, vec2(-dir.y, dir.x));
  float along = dot(px-o, dir);
  float beam = exp(-pow(across/(70.+along*.18),2.))*smoothstep(0.,500.,along)*exp(-along/1500.);
  float motes = 0.;
  vec2 g = px/46.;
  vec2 id = floor(g);
  float n = h21(id);
  vec2 off = vec2(h21(id+3.1), h21(id+7.7))*.8+.1 + .06*vec2(sin(uT*.7+n*9.), cos(uT*.5+n*7.));
  float dd = length(fract(g)-off);
  motes = step(.86, n)*smoothstep(.07,.0,dd)*beam*1.4*(.5+.5*h21(id+1.3));
  vec3 col = vec3(.008,.004,.003) + vec3(.55,.26,.09)*beam*.1*uLight + vec3(1.,.8,.5)*motes*uLight;
  gl_FragColor = vec4(col,1.);
}`

export function s01(E) {
  const { W, H } = E
  const A = E.assets
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(30, W / H, .05, 200)
  const back = screenLayer(W, H)
  const bq = shaderQuad(W, H, BACK, { uT: { value: 0 }, uLight: { value: 0 }, uGraphic: { value: 0 } })
  back.scene.add(bq)

  const pano = dropletPanorama()
  const dropMat = dropletMaterial(pano)
  const drop = new T.Mesh(new T.SphereGeometry(.5, 96, 64), dropMat)
  scene.add(drop)
  const mirrorMat = dropletMaterial(pano)
  mirrorMat.depthTest = false
  const mirror = new T.Mesh(drop.geometry, mirrorMat)
  mirror.renderOrder = 5
  scene.add(mirror)

  const surfMat = new T.ShaderMaterial({
    uniforms: { uLit: { value: 0 }, uT: { value: 0 }, uGraphic: { value: 0 }, uRipple: { value: 0 }, uImpact: { value: 0 }, uSun: { value: 0 }, uRays: { value: 0 }, uRes: { value: new T.Vector2(W, H) } },
    vertexShader: 'varying vec3 vW; varying vec2 vUv; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: SURFACE,
  })
  const surface = new T.Mesh(new T.PlaneGeometry(80, 80), surfMat)
  surface.rotation.x = -Math.PI / 2
  surface.position.y = SURF
  scene.add(surface)

  // Crown splash: an open lathe whose rim breaks into points
  const crownGeo = new T.CylinderGeometry(1, 1, 1, 128, 12, true)
  crownGeo.translate(0, .5, 0)
  const crownBase = crownGeo.attributes.position.array.slice()
  const crownMat = new T.ShaderMaterial({
    uniforms: { uT: { value: 0 } },
    vertexShader: 'varying vec3 vN,vW; varying float vY; void main(){ vY=position.y; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: `varying vec3 vN,vW; varying float vY;
      void main(){
        vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-vW); if(dot(N,V)<0.) N=-N;
        float f=pow(1.-abs(dot(N,V)),2.);
        vec3 Lb=normalize(vec3(-.08,.32,-.95));
        float back=pow(max(dot(-V,Lb),0.),3.);
        float thin=smoothstep(.0,1.,vY);
        vec3 c=mix(vec3(.045,.016,.007), vec3(.9,.4,.1), .08+.62*pow(thin,3.)+.25*back);
        vec3 R=reflect(-V,N);
        c+=vec3(1.,.86,.62)*(pow(max(dot(R,normalize(vec3(-.55,.72,.42))),0.),80.)*1.4+exp(-pow((R.x+.5)/.06,2.))*.35);
        gl_FragColor=vec4(c, .9+.1*f);
      }`,
    side: T.DoubleSide, transparent: true, depthWrite: false,
  })
  const crown = new T.Mesh(crownGeo, crownMat)
  crown.position.y = SURF
  scene.add(crown)
  // secondary droplets thrown from the crown's points
  const R = rng(11)
  const spikes = 16
  const flyers = Array.from({ length: spikes }, (_, i) => {
    const m = new T.Mesh(new T.SphereGeometry(1, 20, 14), liquidMaterial())
    scene.add(m)
    return { m, a: (i + .5) / spikes * TAU + (R() - .5) * .1, v: .9 + R() * .7, up: 1.1 + R() * .9, s: .035 + R() * .03 }
  })
  // central jet rising after the crown
  const jet = new T.Mesh(new T.SphereGeometry(1, 32, 24), liquidMaterial())
  scene.add(jet)

  // GOOD MORNING. revealed inside the expanding ring (top-down, on the surface)
  const word = textMesh('GOOD MORNING.', { font: 'Anton', size: 220, color: '#F8EFDF', tracking: 2, res: 2 }, .0066)
  word.rotation.x = -Math.PI / 2
  word.position.set(0, SURF + .02, 0)
  word.material.fragmentShader = word.material.fragmentShader.replace('void main(){', 'uniform float uMask; varying vec3 vWp; void main(){').replace('gl_FragColor=vec4(c.rgb*uColor+uAddC, c.a*uOpacity);', 'float rr=length(vWp.xz); gl_FragColor=vec4(c.rgb*uColor+uAddC, c.a*uOpacity*(1.-smoothstep(uMask-.08,uMask+.08,rr)));')
  word.material.vertexShader = 'varying vec3 vWp; ' + word.material.vertexShader.replace('vUv=uv;', 'vUv=uv; vWp=(modelMatrix*vec4(position,1.)).xyz;')
  word.material.uniforms.uMask = { value: 0 }
  scene.add(word)

  // simulation clock with the slow-motion ramp around the impact
  const sim = f => {
    if (f <= 66) return f / 30
    const base = 66 / 30
    if (f <= 92) { // ease into 0.2x speed around the impact
      const k = (f - 66) / 26
      return base + (f - 66) / 30 * lerp(1, .2, ease.outCubic(Math.min(1, k * 2.5)))
    }
    return base + 26 / 30 * .3 + (f - 92) / 30 * lerp(.2, 1, ramp(92, 104, f))
  }

  function dropPos(f) {
    if (f < 50) return new T.Vector3(0, Math.sin(f / 30 * 1.7) * .03, 0)
    const s = (f - 50) / (IMPACT - 50) // 0..1 at impact
    return new T.Vector3(0, SURF + .5 + 2.3 * (1 - s * s), 0)
  }

  return {
    render(rt, t, f, fx) {
      // --- droplet
      const light = ramp(4, 24, f, ease.outCubic)
      dropMat.uniforms.uLight.value = light
      dropMat.uniforms.uT.value = t
      dropMat.uniforms.uWob.value = .25 + .2 * Math.exp(-Math.max(0, f - 50) / 6)
      dropMat.uniforms.uStretch.value = ramp(50, IMPACT - 2, f, ease.inCubic)
      const dp = dropPos(f)
      drop.position.copy(dp)
      dropMat.uniforms.uCenter.value.copy(dp)
      drop.visible = f < IMPACT
      drop.rotation.y = t * .2
      mirror.position.set(dp.x, 2 * SURF - dp.y, dp.z)
      mirror.scale.set(1, -1, 1)
      mirror.visible = drop.visible && f >= 50
      mirrorMat.uniforms.uLight.value = .28 * ramp(52, 62, f)
      mirrorMat.uniforms.uCenter.value.copy(mirror.position)
      mirrorMat.uniforms.uStretch.value = dropMat.uniforms.uStretch.value

      // --- camera choreography
      let cam = new T.Vector3(), look = new T.Vector3()
      if (f < 50) {
        const push = ramp(24, 49, f, ease.inOutExpo)
        cam.set(lerp(.25, .02, push), lerp(.08, .02, push), lerp(6.4, 1.75, push) + Math.sin(t * .8) * .05 * (1 - push))
        look.set(0, 0, 0)
      } else if (f < IMPACT + 2) { // cut on action: low over the still surface, the drop falls in
        const k = ramp(50, IMPACT, f)
        cam.set(.0, SURF + 1.0 - k * .05, 5.6 - k * .5)
        look.set(0, SURF + .75 - k * .15, 0)
      } else { // low side view of the crown, then crane up to top-down
        const k = ramp(86, 100, f, ease.inOutCubic)
        const side = new T.Vector3(0, SURF + .97 + ramp(IMPACT, 88, f) * .2, 4.75 - ramp(IMPACT, 88, f, ease.outCubic) * .5)
        const top = new T.Vector3(0, SURF + 9.5, .001)
        cam.lerpVectors(side, top, k)
        look.set(0, SURF + lerp(.35, 0, k), 0)
        cam.y += ramp(110, 124, f, ease.inExpo) * -8.5 // fall through the sunrise
      }
      camera.position.copy(cam)
      camera.up.set(0, 1, 0)
      if (f > 92) camera.up.set(0, 0, -1)
      camera.lookAt(look)
      camera.fov = 30
      camera.aspect = W / H
      camera.updateProjectionMatrix()

      // --- impact, crown, ripples
      const s = Math.max(0, sim(f) - sim(IMPACT))
      const c = s / .3 // crown life 0..1 in sim time
      const imp = f >= IMPACT ? 1 : 0
      crown.visible = imp > 0 && c < 1
      if (crown.visible) {
        const pos = crownGeo.attributes.position
        const radius = .3 + .95 * Math.sqrt(c)
        const height = 1.15 * Math.sin(Math.min(1, c * 1.7) * Math.PI * .5) * (1 - ease.inCubic(clamp((c - .55) / .45)))
        for (let i = 0; i < pos.count; i++) {
          const x = crownBase[i * 3], y = crownBase[i * 3 + 1], z = crownBase[i * 3 + 2]
          const a = Math.atan2(z, x)
          const pts = Math.pow(Math.max(0, Math.cos(a * spikes / 2)), 14)
          const flare = 1 + y * y * y * .38
          const top = y * height * (1 + pts * .6 * smooth(.15, .45, c) * y * y)
          const rad = radius * flare * (1 - .14 * (1 - y) * (1 - y))
          pos.setXYZ(i, Math.cos(a) * rad, top, Math.sin(a) * rad)
        }
        pos.needsUpdate = true
        crownGeo.computeVertexNormals()
      }
      crownMat.uniforms.uT.value = t
      for (const fl of flyers) {
        const k = (c - .42) / .9
        fl.m.visible = imp > 0 && k > 0 && k < 1.2 && f < 94
        const r = (.3 + .95 * Math.sqrt(.42)) * 1.38 + fl.v * k * 1.1
        fl.m.position.set(Math.cos(fl.a) * r, SURF + .95 + fl.up * k - 2.9 * k * k, Math.sin(fl.a) * r)
        fl.m.scale.set(fl.s, fl.s * (1.4 - .4 * k), fl.s)
      }
      const jk = clamp((c - .7) / .7)
      jet.visible = imp > 0 && jk > 0 && jk < 1 && f < 92
      jet.position.set(0, SURF + 1.6 * Math.sin(jk * Math.PI) - .1, 0)
      jet.scale.set(.16 * (1 - jk * .4), .32 * Math.sin(jk * Math.PI) + .05, .16 * (1 - jk * .4))

      const su = surfMat.uniforms
      su.uT.value = t
      su.uLit.value = ramp(50, 70, f)
      su.uImpact.value = imp
      su.uRipple.value = f >= IMPACT ? s * 2.6 + ramp(88, 124, f) * 6 : 0
      su.uGraphic.value = ramp(88, 100, f, ease.inOutCubic)
      su.uSun.value = lerp(0, 1.45, ramp(90, 102, f, ease.outCubic)) + ramp(112, 124, f, ease.inCubic) * 8
      su.uRays.value = ramp(94, 106, f, ease.outCubic)
      word.material.uniforms.uMask.value = lerp(0, 9, ramp(96, 106, f, ease.outCubic))
      word.material.uniforms.uOpacity.value = 1 - ramp(116, 122, f)
      word.visible = f >= 95 && !E.options.noType

      const bu = bq.material.uniforms
      bu.uT.value = t
      bu.uLight.value = light * (1 - ramp(84, 98, f))

      const r = E.renderer
      r.setRenderTarget(rt)
      r.autoClear = false
      r.setClearColor(0x000000, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.autoClear = true
      fx.vignette = .55
      fx.paper = ramp(88, 102, f) * .6
      fx.flash = [.12, .06, .02].map(v => v * Math.exp(-Math.max(0, f - IMPACT) / 4) * imp)
    },
    transitionOut: p => ({ mode: 1, r: lerp(150, 1250, ease.inCubic(p)), soft: 30, c: [960, 540] }),
  }
}
