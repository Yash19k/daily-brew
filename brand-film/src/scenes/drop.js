import * as T from 'three'

// The coffee droplet, shared by the opening shot and the closing frame so the
// film can loop. Inside it, refracted and inverted, sits a miniature of the
// sunrise-over-hills illustration printed on the label.
export function dropletPanorama() {
  // A miniature of the label's sunrise-over-hills panel, painted for the lens:
  // cream sky, the orange sun with fine rays, three woodcut hill layers.
  const c = document.createElement('canvas')
  c.width = 1024; c.height = 512
  const g = c.getContext('2d')
  const sky = g.createLinearGradient(0, 0, 0, 512)
  sky.addColorStop(0, '#fff3dc'); sky.addColorStop(.55, '#f8d39a'); sky.addColorStop(1, '#f0a85a')
  g.fillStyle = sky; g.fillRect(0, 0, 1024, 512)
  g.save(); g.translate(512, 300)
  for (let i = 0; i < 64; i++) { g.rotate(Math.PI * 2 / 64); g.fillStyle = i % 2 ? '#ffe6b088' : '#ffffff33'; g.fillRect(-2, -420, 4, 300) }
  g.restore()
  g.fillStyle = '#d54818'; g.beginPath(); g.arc(512, 300, 92, 0, Math.PI * 2); g.fill()
  const hill = (x, i) => 300 + i * 46 + 34 * Math.sin(x * .013 + i * 4) + 22 * Math.sin(x * .006 + i) + 5 * Math.sin(x * .05 + i)
  ;['#df884c', '#b64215', '#24140e'].forEach((col, i) => {
    g.beginPath(); g.moveTo(0, 512)
    for (let x = 0; x <= 1024; x += 4) g.lineTo(x, hill(x, i))
    g.lineTo(1024, 512); g.closePath(); g.fillStyle = col; g.fill()
  })
  const t = new T.CanvasTexture(c)
  t.colorSpace = T.NoColorSpace
  t.wrapS = t.wrapT = T.MirroredRepeatWrapping
  return t
}

export function dropletMaterial(pano) {
  return new T.ShaderMaterial({
    uniforms: { uCenter: { value: new T.Vector3() }, tPano: { value: pano }, uLight: { value: 1 }, uWob: { value: 0 }, uT: { value: 0 }, uStretch: { value: 0 }, uInner: { value: 1 } },
    vertexShader: `
      uniform float uWob, uT, uStretch;
      varying vec3 vN, vW, vO;
      void main(){
        vec3 p = position;
        // l=2 wobble mode and a teardrop stretch along the fall
        float w = uWob*(.5*(3.*p.y*p.y-1.))*sin(uT*21.);
        p *= 1.+w*.12;
        p.y *= 1.+uStretch*.28;
        p.y += uStretch*.12*max(0.,p.y)*p.y;
        p.xz *= 1.-uStretch*.1;
        vO = p;
        vec4 w4 = modelMatrix*vec4(p,1.);
        vW = w4.xyz;
        vN = normalize(mat3(modelMatrix)*normal);
        gl_Position = projectionMatrix*viewMatrix*w4;
      }`,
    fragmentShader: `
      uniform sampler2D tPano; uniform float uLight, uInner; uniform vec3 uCenter;
      varying vec3 vN, vW, vO;
      void main(){
        vec3 N = normalize(vN);
        vec3 V = normalize(cameraPosition - vW);
        float ndv = max(dot(N,V),0.);
        float fres = pow(1.-ndv, 3.);
        // refract into the drop: the illustration behind appears inverted and shrunk
        vec3 V0 = normalize(cameraPosition - uCenter);
        vec3 Rf = refract(-V0, N, 1./1.33);
        vec2 uv = vec2(.5 - Rf.x*2.4, .5 + Rf.y*2.7);
        vec3 inside = texture2D(tPano, uv).rgb;
        float lens = smoothstep(.25,.92,ndv);
        // seen through cold brew: a deep amber filter, thick (dark) towards the rim
        vec3 filt = inside*vec3(.98,.6,.32)*(.08+.82*lens*lens);
        vec3 col = mix(vec3(.022,.008,.004), filt, uInner*(.35+.65*lens));
        // narrow warm key light from the upper left: tight specular + small soft lobe
        vec3 L = normalize(vec3(-.55,.72,.42));
        vec3 H = normalize(L+V);
        float spec = pow(max(dot(N,H),0.),420.)*4. + pow(max(dot(N,H),0.),60.)*.18;
        vec3 Rr = reflect(-V,N);
        float strip = exp(-pow((Rr.x+.52)/.05,2.))*smoothstep(.2,.7,Rr.y)*.45;
        // warm backlight rim and a thin bright edge
        float rim = fres*(.25+.75*smoothstep(-.4,.5,-dot(N,L)*.4+N.y*.2+.3));
        col += vec3(1.,.86,.66)*(spec+strip) + vec3(.9,.38,.1)*rim*.5;
        float caus = pow(max(dot(-N,L),0.),8.)*.35;
        col += vec3(1.,.5,.15)*caus*lens;
        gl_FragColor = vec4(col*uLight, 1.);
      }`,
  })
}
