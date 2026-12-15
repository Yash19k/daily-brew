import * as T from 'three'
import { ingredientLibrary, solidMaterial, glassMaterial, colorMaterial } from '../engine/materials.js'
import { textCanvas, canvasTexture } from '../engine/text.js'
import { screenLayer, shaderQuad, NOISE_GLSL } from '../engine/layers.js'
import { clamp, lerp, ramp, ease, inv, smooth, spring, rng, TAU } from '../engine/util.js'

// SCENE 03 — THE IMPOSSIBLE BREWING MACHINE (frames 262–456)
// A precise, playful metaphor for brewing. One bean drops in, lands on a
// seesaw and is thrown into the brewing globe; the other end of the seesaw
// sets off the chain: gear, sliding blocks, dial, valve. Cool water climbs a
// glass tube, the coffee blooms in it, and split-flap cubes spell the line.
const F0 = 262
const ORANGE = '#C84317', CARAMEL = '#EDC695', ESPRESSO = '#291710', GOLD = '#F4AA55', CREAM = '#F8EFDF', CHOC = '#411F12'

const BACKDROP = `
uniform vec2 uRes; varying vec2 vUv;
${NOISE_GLSL}
void main(){
  vec2 p = vUv;
  vec3 top = vec3(.985,.95,.89), low = vec3(.95,.86,.74);
  vec3 col = mix(top, low, smoothstep(.0,1.,p.y));
  float glow = exp(-pow(length((p-vec2(.62,.35))*vec2(1.6,1.)),2.)*3.);
  col += vec3(.04,.025,.0)*glow;
  gl_FragColor = vec4(col,1.);
}`

function flapTexture(ch, bg = CREAM, ink = ESPRESSO) {
  const c = document.createElement('canvas'); c.width = c.height = 256
  const g = c.getContext('2d')
  g.fillStyle = bg; g.fillRect(0, 0, 256, 256)
  g.fillStyle = '#00000014'; g.fillRect(0, 127, 256, 3) // split-flap seam
  if (ch.trim()) {
    g.fillStyle = ink; g.font = '400 200px Anton'; g.textAlign = 'center'; g.textBaseline = 'alphabetic'
    g.fillText(ch, 128, 206)
  }
  return canvasTexture(c)
}
function flatTexMat(tex, flip = false) {
  return new T.ShaderMaterial({
    uniforms: { map: { value: tex } },
    vertexShader: `varying vec2 vUv; varying vec3 vN; void main(){ vUv=${flip ? 'vec2(1.-uv.x,1.-uv.y)' : 'uv'}; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: 'uniform sampler2D map; varying vec2 vUv; varying vec3 vN; void main(){ vec3 c=texture2D(map,vUv).rgb; float l=.82+.18*max(dot(normalize(vN),normalize(vec3(-.4,.6,.7))),0.); gl_FragColor=vec4(c*l,1.); }',
  })
}

export function s03(E) {
  const { W, H } = E
  const scene = new T.Scene()
  const camera = new T.PerspectiveCamera(30, W / H, .1, 300)
  const back = screenLayer(W, H)
  back.scene.add(shaderQuad(W, H, BACKDROP))
  const lib = ingredientLibrary()
  const add = (geo, mat, x = 0, y = 0, z = 0) => { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); scene.add(m); return m }

  // floor with soft contact shadows
  const floorMat = new T.ShaderMaterial({
    uniforms: { uSh: { value: [] } },
    vertexShader: 'varying vec3 vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: `varying vec3 vW;
      float blob(vec2 p, vec2 c, vec2 r){ vec2 d=(p-c)/r; return exp(-dot(d,d)*2.2); }
      void main(){
        vec2 p=vW.xz;
        float sh = blob(p,vec2(-8.6,0.),vec2(1.,1.))+blob(p,vec2(-6.,0.),vec2(3.4,1.1))+blob(p,vec2(-3.6,0.),vec2(2.,.9))
                 + blob(p,vec2(-.6,0.),vec2(1.8,1.2))+blob(p,vec2(2.,0.),vec2(2.6,1.))+blob(p,vec2(4.4,0.),vec2(1.3,1.))
                 + blob(p,vec2(7.,0.),vec2(2.3,1.8))+blob(p,vec2(0.,-3.2),vec2(7.,1.));
        vec3 c = mix(vec3(.965,.91,.83), vec3(.975,.935,.87), smoothstep(-2.,14.,-vW.z));
        c *= 1.-.16*clamp(sh,0.,1.);
        gl_FragColor=vec4(c,1.);
      }`,
  })
  const floor = add(new T.PlaneGeometry(120, 60), floorMat)
  floor.rotation.x = -Math.PI / 2

  const M = {
    orange: solidMaterial(ORANGE, { gloss: .35 }), caramel: solidMaterial(CARAMEL, { gloss: .25 }), espresso: solidMaterial(ESPRESSO, { gloss: .6, rim: .4 }),
    gold: solidMaterial(GOLD, { gloss: .7, rim: .3 }), cream: solidMaterial('#efe2cc', { gloss: .15 }), metal: solidMaterial('#b9a58c', { gloss: 1.1, rim: .5 }),
    choc: solidMaterial(CHOC, { gloss: .4 }),
  }

  // 1) glass chute and ramp
  const chute = add(new T.CylinderGeometry(.42, .42, 5.5, 48, 1, true), glassMaterial(), -8.9, 8.2, 0)
  add(new T.TorusGeometry(.43, .05, 12, 48), M.espresso, -8.9, 5.5, 0).rotation.x = Math.PI / 2
  const ramp1 = add(new T.BoxGeometry(5.2, .22, 1.1), M.orange, -6.3, 4.1, 0)
  ramp1.rotation.z = -.36
  add(new T.CylinderGeometry(.09, .09, 4.1, 16), M.espresso, -8.3, 2.5, 0)
  add(new T.CylinderGeometry(.09, .09, 2.4, 16), M.espresso, -4.4, 1.2, 0)
  // 2) seesaw on a triangular pivot
  add(new T.CylinderGeometry(.0, .55, .9, 3), M.espresso, -3.5, .45, 0).rotation.y = Math.PI / 2
  const seesaw = new T.Group(); seesaw.position.set(-3.5, .98, 0); scene.add(seesaw)
  const plank = new T.Mesh(new T.BoxGeometry(3.4, .16, .9), M.caramel); seesaw.add(plank)
  const cup = new T.Mesh(new T.CylinderGeometry(.42, .3, .28, 32, 1, true), M.orange); cup.position.set(-1.45, .2, 0); seesaw.add(cup)
  // 3) gear with teeth
  const gear = new T.Group(); gear.position.set(-.6, 2.2, -.1); scene.add(gear)
  gear.add(new T.Mesh(new T.CylinderGeometry(1.25, 1.25, .36, 64).rotateX(Math.PI / 2), M.gold))
  gear.add(new T.Mesh(new T.CylinderGeometry(.42, .42, .5, 32).rotateX(Math.PI / 2), M.espresso))
  for (let i = 0; i < 12; i++) { const tooth = new T.Mesh(new T.BoxGeometry(.34, .34, .36), M.gold); const a = i / 12 * TAU; tooth.position.set(Math.cos(a) * 1.35, Math.sin(a) * 1.35, 0); tooth.rotation.z = a; gear.add(tooth) }
  for (let i = 0; i < 6; i++) { const hole = new T.Mesh(new T.CylinderGeometry(.16, .16, .4, 20).rotateX(Math.PI / 2), M.choc); const a = i / 6 * TAU; hole.position.set(Math.cos(a) * .82, Math.sin(a) * .82, .01); gear.add(hole) }
  add(new T.BoxGeometry(.3, 2.2, .3), M.espresso, -.6, 1.0, -.35)
  // 4) rail with sliding blocks
  add(new T.BoxGeometry(4.6, .12, 1), M.espresso, 2.1, .35, 0)
  const blocks = [0, 1, 2, 3].map(i => add(new T.BoxGeometry(.72, .72, .72), [M.orange, M.caramel, M.gold, M.orange][i], .3 + i * .78, .77, 0))
  // 5) dial and valve
  const dial = new T.Group(); dial.position.set(4.6, 2.0, .05); scene.add(dial)
  dial.add(new T.Mesh(new T.TorusGeometry(.9, .13, 16, 64), M.espresso))
  dial.add(new T.Mesh(new T.CylinderGeometry(.86, .86, .1, 64).rotateX(Math.PI / 2), M.cream))
  const pointer = new T.Mesh(new T.BoxGeometry(.12, .8, .08), M.orange); pointer.position.y = .35; pointer.position.z = .08
  const pointerPivot = new T.Group(); pointerPivot.add(pointer); pointerPivot.position.z = .02; dial.add(pointerPivot)
  for (let i = 0; i < 12; i++) { const tick = new T.Mesh(new T.BoxGeometry(.04, .16, .05), M.espresso); const a = i / 12 * TAU; tick.position.set(Math.sin(a) * .7, Math.cos(a) * .7, .07); tick.rotation.z = -a; dial.add(tick) }
  add(new T.BoxGeometry(.3, 1.6, .3), M.espresso, 4.6, .8, -.3)
  // 6) glass tube climbing to the brewing globe
  const tubePath = new T.CatmullRomCurve3([new T.Vector3(5.7, .3, 0), new T.Vector3(5.7, 4.6, 0), new T.Vector3(5.9, 7.0, 0), new T.Vector3(6.6, 7.7, 0), new T.Vector3(7.3, 7.2, 0), new T.Vector3(7.35, 6.5, 0)])
  const tube = add(new T.TubeGeometry(tubePath, 200, .26, 24, false), glassMaterial())
  const waterMat = new T.ShaderMaterial({
    uniforms: { uFill: { value: 0 }, uT: { value: 0 } },
    vertexShader: 'varying vec2 vUv; varying vec3 vN,vW; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: `uniform float uFill,uT; varying vec2 vUv; varying vec3 vN,vW;
      float h(float n){ return fract(sin(n)*43758.5453); }
      void main(){
        if(vUv.x>uFill) discard;
        vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-vW);
        float f=pow(1.-abs(dot(N,V)),2.);
        vec3 c=mix(vec3(.80,.90,.93), vec3(.95,.99,1.), f);
        float band=smoothstep(.0,.04,uFill-vUv.x);
        vec2 g=vec2(vUv.x*120.-uT*9., vUv.y*8.); vec2 id=floor(g); vec2 fr=fract(g)-.5;
        float bub=step(.7,h(id.x*7.+id.y))*smoothstep(.32,.18,length(fr*vec2(1.,.35)));
        c+=vec3(.25)*bub*band;
        c=mix(vec3(1.),c,band);
        gl_FragColor=vec4(c,.86);
      }`,
    transparent: true, depthWrite: false,
  })
  const water = add(new T.TubeGeometry(tubePath, 200, .19, 16, false), waterMat)
  water.renderOrder = 2
  // the globe where the bloom happens
  const globeC = new T.Vector3(7.35, 4.3, 0)
  const bloomMat = new T.ShaderMaterial({
    uniforms: { uT: { value: 0 }, uLevel: { value: 0 }, uBloom: { value: 0 }, uC: { value: globeC } },
    vertexShader: 'varying vec3 vW,vN; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }',
    fragmentShader: `uniform float uT,uLevel,uBloom; uniform vec3 uC; varying vec3 vW,vN;
      ${NOISE_GLSL}
      void main(){
        vec3 V=normalize(vW-cameraPosition);
        vec3 p=vW-uC;
        if(p.y>uLevel) discard;
        // march a few steps through the sphere: coffee clouds unfurl in the water
        float dens=0.; vec3 q=vW;
        for(int i=0;i<10;i++){
          vec3 r=q-uC;
          if(length(r)<1.66 && r.y<uLevel){
            float n=fbm3(r*1.3+vec3(0.,-uT*.6,uT*.2)+fbm3(r*.8-uT*.3));
            float src=exp(-pow(length(r-vec3(0.,uLevel-.25,0.))/(.4+uBloom*1.4),2.));
            dens+=smoothstep(.5-.22*uBloom,.78,n+src*.32)*uBloom*.14;
          }
          q+=V*.3;
        }
        vec3 water=vec3(.93,.96,.95);
        vec3 coffee=mix(vec3(.86,.48,.18), vec3(.3,.11,.035), clamp(dens*1.6-.4,0.,1.));
        vec3 c=mix(water, coffee, clamp(dens,0.,1.));
        float f=pow(1.-abs(dot(normalize(vN),-V)),2.);
        c+=vec3(1.)*f*.05;
        float surf=exp(-pow((p.y-uLevel)/.03,2.));
        c=mix(c,vec3(1.),surf*.5);
        gl_FragColor=vec4(c,.9);
      }`,
    transparent: true, depthWrite: false,
  })
  const bloom = add(new T.SphereGeometry(1.66, 64, 48), bloomMat, globeC.x, globeC.y, globeC.z)
  bloom.renderOrder = 3
  const globe = add(new T.SphereGeometry(1.78, 64, 48), glassMaterial({ strength: .6 }), globeC.x, globeC.y, globeC.z)
  globe.renderOrder = 4
  add(new T.TorusGeometry(.5, .08, 12, 48), M.espresso, 7.35, 6.06, 0).rotation.x = Math.PI / 2
  add(new T.CylinderGeometry(1.0, 1.25, .5, 48), M.espresso, 7.35, 2.35, 0)
  add(new T.CylinderGeometry(1.3, 1.3, .14, 48), M.orange, 7.35, 2.05, 0)
  const lid = add(new T.CylinderGeometry(.62, .62, .26, 48), M.orange, 7.35, 9.4, 0)

  // synchronized pathway in the background: a loop of travelling beans
  const loop = new T.CatmullRomCurve3([new T.Vector3(-8, 1.0, -5), new T.Vector3(-3, 2.6, -5.4), new T.Vector3(1, 1.2, -5), new T.Vector3(5, 2.8, -5.4), new T.Vector3(9, 1.6, -5.2), new T.Vector3(5, 4.4, -6.2), new T.Vector3(-2, 4.8, -6.2), new T.Vector3(-8.5, 3.6, -5.8)], true)
  add(new T.TubeGeometry(loop, 300, .085, 10, true), M.metal)
  const runners = Array.from({ length: 18 }, (_, i) => { const b = lib.bean(i); b.scale.setScalar(.5); scene.add(b); return b })

  // the bean that starts it all
  const hero = lib.bean(2); hero.scale.setScalar(.72); scene.add(hero)

  // split-flap cubes: blank -> GOOD THINGS -> TAKE TIME.
  const A1 = 'GOOD THINGS', A2 = 'TAKE TIME. '
  const blank = flapTexture(' ')
  const cubes = [...A1].map((ch, i) => {
    const mats = [M.choc, M.choc, flatTexMat(flapTexture(ch)), M.choc, flatTexMat(blank), flatTexMat(flapTexture(A2[i], ORANGE, CREAM), true)]
    const m = new T.Mesh(new T.BoxGeometry(1.04, 1.04, 1.04), mats)
    m.position.set((i - 5) * 1.12 + .2, 7.55, -2.6)
    scene.add(m)
    return m
  })
  add(new T.BoxGeometry(13.0, .18, 1.3), M.espresso, .2, 6.94, -2.6)
  add(new T.BoxGeometry(.2, 6.9, .2), M.espresso, -6.0, 3.45, -2.6)
  add(new T.BoxGeometry(.2, 6.9, .2), M.espresso, 6.4, 3.45, -2.6)

  // timeline helpers
  const BEAT = 15
  const ev = { land: 300, gear: 315, slide: 330, dial: 345, valve: 360, flip1: 330, flip2: 390, lid: 405 }

  return {
    transitionIn: p => ({ mode: 4, r: lerp(2, 1100, ease.inExpo(p)), soft: 4, c: [960, 540] }),
    transitionOut: p => ({ mode: 2, p: ease.inOutCubic(p) }),
    render(rt, t, f, fx) {
      // camera: slow precise track left to right, then into the globe
      const key = (keys) => { for (let i = 1; i < keys.length; i++) if (f <= keys[i][0]) { const [f0, a] = keys[i - 1], [f1, b] = keys[i]; return lerp(a, b, ease.inOutSine(inv(f0, f1, f))) } return keys[keys.length - 1][1] }
      const dive = ramp(420, 456, f, ease.inExpo)
      const lx = key([[262, -6.0], [296, -5.0], [312, -3.0], [340, -.4], [360, 2.6], [392, 4.8], [420, 6.2]])
      const ly = key([[262, 7.0], [296, 5.0], [330, 4.9], [370, 5.0], [420, 4.8]])
      const camPos = new T.Vector3(lx + 3.0, ly + 2.6, 19.5 - .025 * (f - 262))
      const look = new T.Vector3(lx, ly, 0)
      camPos.lerp(new T.Vector3(globeC.x, globeC.y + .2, 2.2), dive)
      look.lerp(globeC, dive)
      camera.position.copy(camPos)
      camera.lookAt(look)
      camera.fov = lerp(30, 36, dive)
      camera.aspect = W / H
      camera.updateProjectionMatrix()

      // the hero bean: falls down the chute, rolls down the ramp, lands in the seesaw cup
      const hb = new T.Vector3()
      let spin = 0
      if (f < 288) { const k = ease.inCubic(inv(270, 288, f)); hb.set(-8.9, lerp(11.5, 5.25, k), 0); spin = f * .2 }
      else if (f < 300) { const k = ease.inCubic(inv(288, 300, f)); hb.set(lerp(-8.4, -4.75, k), lerp(5.0, 3.2, k) + Math.sin(k * Math.PI) * .15, 0); spin = -k * 9 }
      // seesaw tips at the landing; the other end throws the bean in an arc to the globe
      const tip = f < ev.land ? 0 : spring((f - ev.land) / 30, { freq: 3, damp: .45 })
      seesaw.rotation.z = lerp(.18, -.22, Math.min(1.2, tip))
      if (f >= 300 && f < 306) { hb.set(-4.95, 1.35 - (f - 300) * .04, 0) }
      if (f >= 306) {
        const k = inv(306, 342, f)
        const from = new T.Vector3(-4.95, 1.4, 0), to = new T.Vector3(7.35, 6.3, 0)
        hb.lerpVectors(from, to, k)
        hb.y += Math.sin(k * Math.PI) * 6.5 - (k > .9 ? (k - .9) * 3 : 0)
        spin = k * 14
      }
      hero.position.copy(hb)
      hero.rotation.set(spin * .6, spin, spin * .3)
      hero.visible = f >= 270 && f < 344

      // gear clicks round on the beat, blocks slide one by one, dial turns, valve opens
      const steps = (start, count) => { let a = 0; for (let i = 0; i < count; i++) a += spring((f - start - i * BEAT) / 30, { freq: 3.2, damp: .5 }); return a }
      gear.rotation.z = -steps(ev.gear, 7) * (TAU / 12)
      for (const [i, b] of blocks.entries()) b.position.x = .3 + i * .78 + spring((f - ev.slide - i * 3) / 30, { freq: 3, damp: .55 }) * .62
      pointerPivot.rotation.z = -steps(ev.dial, 4) * (TAU / 8)
      lid.position.y = lerp(9.4, 6.32, spring((f - ev.lid) / 30, { freq: 2.6, damp: .62 }))

      // water climbs the tube, then fills the globe where the coffee blooms
      const fill = ramp(ev.valve, 392, f, ease.inOutSine)
      waterMat.uniforms.uFill.value = fill
      waterMat.uniforms.uT.value = t
      water.visible = fill > 0
      bloomMat.uniforms.uT.value = t
      bloomMat.uniforms.uLevel.value = lerp(-1.7, 1.25, ramp(384, 420, f, ease.outCubic))
      bloomMat.uniforms.uBloom.value = ramp(340, 440, f, ease.inOutSine) * (f >= 342 ? 1 : 0)
      bloom.visible = f >= 380

      // runners circulate in perfect sync
      for (const [i, b] of runners.entries()) {
        const u = (i / runners.length + t * .12) % 1
        b.position.copy(loop.getPoint(u))
        b.rotation.set(t * 2 + i, t * 3 + i, i)
      }

      // split-flap cubes flip with a slight stagger and a mechanical overshoot
      for (const [i, c] of cubes.entries()) {
        const a1 = spring((f - ev.flip1 - i * 2) / 30, { freq: 2.8, damp: .48 })
        const a2 = spring((f - ev.flip2 - i * 2) / 30, { freq: 2.8, damp: .48 })
        c.rotation.x = (a1 + a2) * Math.PI / 2
      }

      const r = E.renderer
      r.setRenderTarget(rt)
      r.autoClear = false
      r.setClearColor(0xffffff, 1)
      r.clear(true, true, true)
      r.render(back.scene, back.camera)
      r.clearDepth()
      r.render(scene, camera)
      r.autoClear = true
      fx.vignette = .12
      fx.paper = .45
    },
  }
}
