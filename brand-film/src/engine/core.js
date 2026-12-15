import * as T from 'three'
import { SCENES } from '../timeline.js'
import { loadAssets } from './assets.js'
import { FPS, clamp, ease, inv } from './util.js'

// One WebGL renderer per browser tab. Each scene draws into an off-screen
// buffer; the compositor then applies the transition between neighbouring
// scenes, film grain, printed-paper texture and vignette in a single pass.
const COMPOSITE = `
precision highp float;
uniform sampler2D tA, tB, tOver;
uniform int uMode;
uniform float uP, uR, uSoft, uFrame, uGrain, uVig, uPaper, uOverOn, uDip;
uniform vec2 uRes, uC;
uniform vec3 uFlash, uDipColor, uOverInk;
uniform mat3 uOverM;
varying vec2 vUv;
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vnoise(p); p*=2.03; a*=.5; } return s; }
void main(){
  vec2 px = vUv*uRes;
  vec4 A = texture2D(tA, vUv);
  vec3 col = A.rgb;
  if(uMode>0){
    vec4 B = texture2D(tB, vUv);
    float m = 0.;
    if(uMode==1){ // iris: B inside a growing circle
      m = 1.-smoothstep(uR-uSoft, uR+uSoft, length(px-uC));
    } else if(uMode==2){ // liquid rising from the bottom with a wavy meniscus
      float edge = uP*(uRes.y*1.25) - uRes.y*.12 + 34.*sin(px.x*.006+uP*7.)+14.*sin(px.x*.017-uP*11.)+22.*(fbm(vec2(px.x*.004,uP*3.))-.5);
      m = 1.-smoothstep(edge-3., edge+3., px.y);
      float lip = exp(-pow((px.y-edge)/5.,2.));
      col = mix(col, vec3(1.,.97,.9), lip*.55*(1.-uP));
    } else if(uMode==3){ // dissolve
      m = uP;
    } else if(uMode==4){ // crack: a jagged slit that tears open
      float j = (fbm(vec2(px.y*.012, 3.1))-.5)*90.*(1.-uP*.6) + sin(px.y*.05)*6.;
      float d = abs(px.x - uC.x - j);
      m = 1.-smoothstep(uR-uSoft, uR+uSoft, d);
      col += vec3(1.,.72,.35)*exp(-pow((d-uR)/10.,2.))*(1.-uP)*1.4;
    }
    col = mix(col, B.rgb, clamp(m,0.,1.));
  }
  if(uOverOn>0.){ // full-screen type layer with its own transform (typography fly-through)
    vec3 q = uOverM*vec3(vUv,1.);
    vec4 O = (q.x<0.||q.x>1.||q.y<0.||q.y>1.)?vec4(0.):texture2D(tOver, q.xy);
    col = mix(col, uOverInk, O.a*uOverOn);
  }
  col = mix(col, uDipColor, uDip);
  col += uFlash;
  // printed-paper fibre and vignette
  float paper = fbm(px*vec2(.9,.35)*.08)+.5*fbm(px*.6);
  col *= 1. - uPaper*(paper-.75)*.09;
  vec2 d = vUv-.5; d.x *= uRes.x/uRes.y;
  col *= 1. - uVig*smoothstep(.35,1.05,length(d));
  // animated film grain, seeded by frame number
  float g = h21(px + vec2(uFrame*17.13, uFrame*7.71)) + h21(px*1.37 - uFrame*3.1) - 1.;
  col += g*uGrain*(.6+.4*(1.-dot(col,vec3(.33))));
  gl_FragColor = vec4(clamp(col,0.,1.),1.);
}`

export class Engine {
  constructor(canvas, { width, height, dpr = 1, scenes = SCENES, factories = {}, options = {} }) {
    this.canvas = canvas
    this.options = options
    this.W = width; this.H = height; this.dpr = dpr
    this.aspect = width / height
    this.portrait = height > width
    this.scenes = scenes
    this.factories = factories
    this.instances = new Map()
    const r = this.renderer = new T.WebGLRenderer({ canvas, antialias: false, alpha: false, preserveDrawingBuffer: true, powerPreference: 'high-performance' })
    r.setPixelRatio(dpr)
    r.setSize(width, height, false)
    r.outputColorSpace = T.SRGBColorSpace
    const pw = Math.round(width * dpr), ph = Math.round(height * dpr)
    // MSAA at 1080p; at 4K the image is already supersampled and 4x MSAA buffers would exhaust memory
    this.samples = dpr >= 1.5 ? 0 : 4
    this.makeRT = () => new T.WebGLRenderTarget(pw, ph, { type: T.HalfFloatType, samples: this.samples, colorSpace: T.NoColorSpace })
    this.rtA = this.makeRT(); this.rtB = this.makeRT()
    this.quadScene = new T.Scene()
    this.quadCam = new T.OrthographicCamera(-1, 1, 1, -1, 0, 1)
    this.comp = new T.ShaderMaterial({
      uniforms: {
        tA: { value: null }, tB: { value: null }, tOver: { value: null }, uMode: { value: 0 }, uP: { value: 0 }, uR: { value: 0 }, uSoft: { value: 2 },
        uFrame: { value: 0 }, uGrain: { value: .028 }, uVig: { value: .22 }, uPaper: { value: .5 }, uOverOn: { value: 0 }, uDip: { value: 0 },
        uRes: { value: new T.Vector2(pw, ph) }, uC: { value: new T.Vector2(pw / 2, ph / 2) }, uFlash: { value: new T.Color(0, 0, 0) },
        uDipColor: { value: new T.Color(0, 0, 0) }, uOverInk: { value: new T.Color('#291710') }, uOverM: { value: new T.Matrix3() },
      },
      vertexShader: 'varying vec2 vUv; void main(){vUv=uv; gl_Position=vec4(position.xy,0.,1.);}',
      fragmentShader: COMPOSITE, depthTest: false, depthWrite: false,
    })
    this.quadScene.add(new T.Mesh(new T.PlaneGeometry(2, 2), this.comp))
    this.px = (x) => x * dpr
  }

  async load() {
    if (!this.assets) this.assets = await loadAssets(this.dpr)
    return this.assets
  }

  scene(id) {
    if (!this.instances.has(id)) this.instances.set(id, this.factories[id](this))
    return this.instances.get(id)
  }

  active(frame) {
    return this.scenes.filter(s => frame >= s.from && frame < s.to)
  }

  async prepare(frame) {
    await this.load()
    for (const s of this.active(frame)) {
      const inst = this.scene(s.id)
      if (inst.prepare) await inst.prepare((frame - s.from) / FPS, frame)
    }
  }

  // Draw one frame. Pure function of the frame number.
  render(frame) {
    const act = this.active(frame)
    const u = this.comp.uniforms
    if (!act.length) { this.renderer.setRenderTarget(null); this.renderer.setClearColor(0x000000, 1); this.renderer.clear(); return }
    const fx = { grain: .028, vignette: .22, paper: .5, flash: [0, 0, 0], dip: 0, dipColor: [0, 0, 0], over: null }
    u.uMode.value = 0
    const [a, b] = act
    const ia = this.scene(a.id)
    ia.render(this.rtA, (frame - a.from) / FPS, frame, fx)
    if (b) {
      const ib = this.scene(b.id)
      ib.render(this.rtB, (frame - b.from) / FPS, frame, fx)
      const p = inv(b.from, a.to, frame + .5)
      const tr = (ib.transitionIn || ia.transitionOut || (() => ({ mode: 3 })))(p, frame, this)
      u.uMode.value = tr.mode
      u.uP.value = tr.p ?? p
      if (tr.c) u.uC.value.set(tr.c[0] * this.dpr, (this.H - tr.c[1]) * this.dpr)
      else u.uC.value.set(this.W / 2 * this.dpr, this.H / 2 * this.dpr)
      u.uR.value = (tr.r ?? 0) * this.dpr
      u.uSoft.value = (tr.soft ?? 1.5) * this.dpr
    }
    u.tA.value = this.rtA.texture
    u.tB.value = this.rtB.texture
    u.uFrame.value = frame
    u.uGrain.value = fx.grain
    u.uVig.value = fx.vignette
    u.uPaper.value = fx.paper
    u.uFlash.value.setRGB(...fx.flash)
    u.uDip.value = fx.dip
    u.uDipColor.value.setRGB(...fx.dipColor)
    if (fx.over) {
      u.uOverOn.value = fx.over.on
      u.tOver.value = fx.over.tex
      u.uOverM.value.copy(fx.over.m)
      u.uOverInk.value.set(fx.over.ink)
    } else u.uOverOn.value = 0
    this.renderer.setRenderTarget(null)
    this.renderer.render(this.quadScene, this.quadCam)
  }
}

// Shared camera helper reproducing stage.js: a 24° camera at z=14 where one
// CSS pixel at the bottle's depth is `unit` world units.
export function heroCamera(W, H) {
  const camera = new T.PerspectiveCamera(24, W / H, .1, 200)
  camera.position.set(0, 0, 14)
  const unit = 14 * 2 * Math.tan(Math.PI / 15) / H
  return { camera, unit }
}

// Bottle pose on the storefront's first screen (stage.js draw(0), time frozen).
export function heroPose(W, H, { spin = 0, time = 0, mobile = false } = {}) {
  const unit = 14 * 2 * Math.tan(Math.PI / 15) / H
  const y = H * (mobile ? .446 : .516) - Math.sin(time * 1.55) * 4
  const x = W * (mobile ? .467 : .5)
  const height = Math.min(H * (mobile ? .48 : .70), W * (mobile ? .99 : .68))
  return {
    position: new T.Vector3((x - W / 2) * unit, (H / 2 - y) * unit, 0),
    scale: height * unit / 4,
    rotation: new T.Euler(.04, spin + Math.sin(time * .83) * .047, -.19 + Math.sin(time) * .014, 'ZXY'),
    unit, height, x, y,
  }
}

export { clamp, ease }
