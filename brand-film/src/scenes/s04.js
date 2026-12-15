import * as T from 'three'
import { textCanvas, canvasTexture } from '../engine/text.js'
import { screenLayer, shaderQuad, NOISE_GLSL } from '../engine/layers.js'
import { clamp, lerp, ramp, ease, inv, smooth } from '../engine/util.js'

// SCENE 04 — SLOW BREWED (frames 440–606)
// Calm after the machine: inside cold water, coffee blooms in amber and deep
// brown clouds, drifting in slow motion, and gathers into the word SLOW; then
// BREWED. settles beneath it. The extraction deepens until the frame is
// entirely coffee-dark, the breath before the reveal.
const INK = `
uniform vec2 uRes; uniform float uT, uFormA, uFormB, uFill, uIn, uAspect;
uniform sampler2D tA, tB, tAs, tBs;
varying vec2 vUv;
${NOISE_GLSL}
mat2 rot(float a){ float c=cos(a), s=sin(a); return mat2(c,-s,s,c); }
float caustic(vec2 p, float t){
  float c=0.;
  for(int i=0;i<3;i++){ float fi=float(i); vec2 q=p*(1.+fi*.6)+vec2(sin(t*.3+fi),cos(t*.25+fi*2.));
    c+=abs(sin(q.x*3.+sin(q.y*2.1+t*.4))*sin(q.y*3.2+sin(q.x*1.7-t*.35))); }
  return pow(1.-c/3.,6.);
}
void main(){
  vec2 uv = vUv;
  vec2 p = (uv-.5)*vec2(uAspect,1.);
  // the camera drifts and slowly turns around the formation
  float drift = uT*.012;
  vec2 pc = rot(drift*.6)*p*(1.-uT*.012);
  vec3 water = mix(vec3(.95,.955,.93), vec3(.83,.89,.88), smoothstep(.2,1.,length(p*vec2(.8,1.2))));
  water += vec3(1.,.98,.9)*caustic(pc*2.2, uT)*.18;
  float dens = 0.; float core = 0.;
  for(int i=0;i<3;i++){
    float fi=float(i);
    float par = 1.+fi*.22;                 // deeper layers move less
    vec2 q = rot(drift*(1.-fi*.3))*p*par + vec2(fi*.13, -fi*.07)*(1.-.8*max(uFormA,uFormB)*step(fi,.5));
    vec2 w = vec2(fbm(q*1.6+vec2(uT*.06,fi)), fbm(q*1.6+vec2(5.2,-uT*.05+fi)));
    vec2 qq = q + (w-.5)*.55;
    // plumes sinking in from above, unfurling as they fall
    float n = fbm(qq*2.6 + vec2(0., uT*.18) + fi*3.7);
    float fall = 1.-smoothstep(-.45, .55, q.y + .5 - uIn*1.6);
    float cloud = smoothstep(.56, .86, n + fall*.18)*fall;
    // the letters: text masks sampled through the same warp so the ink flows into them
    float form = max(uFormA, uFormB);
    vec2 tq = mix(qq, q, .55 + .43*form);
    vec2 tuv = vec2(tq.x/uAspect + .5, .5 - tq.y);
    float ma = texture2D(tAs, tuv + (w-.5)*.05*(1.-uFormA)).a;
    float mb = texture2D(tBs, tuv + (w-.5)*.05*(1.-uFormB)).a;
    float sa = texture2D(tA, tuv).a, sb = texture2D(tB, tuv).a;
    float detail = .55 + .45*smoothstep(.3,.8,fbm(qq*7.+uT*.1));
    float letters = max(ma*uFormA, mb*uFormB)*detail;
    float crisp = max(sa*uFormA, sb*uFormB);
    float layer = mix(cloud*.7, max(cloud*.16, letters), form*(fi<.5?1.:.6));
    dens += layer*(fi<.5?.66:.22);
    core += crisp*(fi<.5?1.:0.);
  }
  dens = clamp(dens + uFill*1.2*(.6+.4*fbm(p*3.+uT*.2)), 0., 1.2);
  vec3 amber = vec3(.80,.42,.15), deep = vec3(.19,.07,.025), black = vec3(.075,.03,.015);
  vec3 ink = mix(amber, deep, smoothstep(.15,.75,dens));
  ink = mix(ink, black, smoothstep(.85,1.15,dens));
  ink = mix(ink, deep*.85, clamp(core*.9,0.,1.)*(1.-uFill));
  vec3 col = mix(water, ink, smoothstep(.02,.55,dens));
  // fine suspended particles at three depths
  for(int k=0;k<3;k++){
    float fk=float(k);
    vec2 g = (pc*(1.+fk*.5)+vec2(fk*.3, uT*(.012+fk*.006)))*vec2(34.+fk*20.);
    vec2 id=floor(g); vec2 f=fract(g)-.5;
    float h=h21(id+fk*17.);
    vec2 o=vec2(h21(id+3.)-.5,h21(id+9.)-.5)*.6;
    float d=length(f-o);
    float pt=step(.9,h)*smoothstep(.09-fk*.02,.0,d);
    col = mix(col, mix(vec3(.45,.2,.07), vec3(1.,.95,.85), step(.5,h21(id+5.))), pt*(.55-fk*.15));
  }
  gl_FragColor = vec4(col,1.);
}`

export function s04(E) {
  const { W, H } = E
  // Full-frame text masks (sharp and soft) for SLOW and BREWED.
  const mask = (text, opts, y, blur) => {
    const c = document.createElement('canvas'); c.width = 1920; c.height = 1080
    const g = c.getContext('2d')
    const tc = textCanvas(text, { ...opts, blur, res: 1, color: '#000' })
    g.drawImage(tc.canvas, (1920 - tc.width) / 2, y - tc.height / 2)
    return canvasTexture(c)
  }
  const slowOpts = { font: 'Anton', size: 540, tracking: -6, scaleY: .92, pad: .12 }
  const brewOpts = { font: 'Fraunces Variable', weight: 520, italic: true, size: 215, tracking: -6, pad: .12 }
  const tA = mask('SLOW', slowOpts, 430, 0), tAs = mask('SLOW', slowOpts, 430, 16)
  const tB = mask('BREWED.', brewOpts, 790, 0), tBs = mask('BREWED.', brewOpts, 790, 12)
  const lay = screenLayer(W, H)
  const q = shaderQuad(W, H, INK, {
    uT: { value: 0 }, uFormA: { value: 0 }, uFormB: { value: 0 }, uFill: { value: 0 }, uIn: { value: 0 }, uAspect: { value: W / H },
    tA: { value: tA }, tB: { value: tB }, tAs: { value: tAs }, tBs: { value: tBs },
  })
  lay.scene.add(q)
  // the ink is soft, so it is simulated at two-thirds resolution and upsampled
  const k = 2 / 3
  const half = new T.WebGLRenderTarget(Math.round(W * E.dpr * k), Math.round(H * E.dpr * k), { type: T.HalfFloatType })
  const blit = screenLayer(W, H)
  const bq = shaderQuad(W, H, 'uniform sampler2D tI; varying vec2 vUv; void main(){ gl_FragColor=vec4(texture2D(tI, vec2(vUv.x,1.-vUv.y)).rgb,1.); }', { tI: { value: half.texture } })
  blit.scene.add(bq)

  return {
    transitionIn: p => ({ mode: 2, p: ease.inOutCubic(p) }),
    transitionOut: p => ({ mode: 3, p }),
    render(rt, t, f, fx) {
      const u = q.material.uniforms
      u.uT.value = 4 + t
      u.uIn.value = ramp(440, 500, f, ease.outCubic)
      u.uFormA.value = ramp(468, 500, f, ease.inOutSine) * (1 - .35 * ramp(560, 590, f))
      u.uFormB.value = ramp(528, 556, f, ease.inOutSine)
      u.uFill.value = ramp(580, 604, f, ease.inCubic)
      const r = E.renderer
      r.setRenderTarget(half)
      r.render(lay.scene, lay.camera)
      r.setRenderTarget(rt)
      r.render(blit.scene, blit.camera)
      fx.vignette = .3
      fx.paper = .2
      fx.grain = .03
    },
  }
}
