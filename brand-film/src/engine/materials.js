import * as T from 'three'
import { createBottle } from '../brand/bottle.js'
import { createIngredients } from '../brand/ingredients.js'

// All film materials write display-referred colour straight into the scene
// buffers, exactly like the storefront's bottle shader does. The repo's bean,
// hazelnut and ice shaders end in <colorspace_fragment>, which three.js turns
// into a no-op inside render targets; this patch restores the sRGB encode the
// site gets on screen and adds per-scene light controls.
const ENCODE = `
  gl_FragColor.rgb = mix(1.055*pow(max(gl_FragColor.rgb,vec3(0.)),vec3(1./2.4))-.055, gl_FragColor.rgb*12.92, vec3(lessThan(gl_FragColor.rgb,vec3(.0031308))));
  gl_FragColor.rgb = gl_FragColor.rgb*uTint*uDim + uAdd*uDim;
  gl_FragColor.a *= uAlpha;
`
export function lightUniforms() {
  return { uDim: { value: 1 }, uTint: { value: new T.Color(1, 1, 1) }, uAdd: { value: new T.Color(0, 0, 0) }, uAlpha: { value: 1 } }
}

// A per-scene ingredient library whose materials share one set of light uniforms.
export function ingredientLibrary() {
  const lib = createIngredients()
  const light = lightUniforms()
  const patched = new Set()
  const patch = group => {
    group.traverse(o => {
      const m = o.material
      if (!m || patched.has(m)) return
      patched.add(m)
      Object.assign(m.uniforms, light)
      m.onBeforeCompile = s => {
        s.fragmentShader = 'uniform float uDim, uAlpha; uniform vec3 uTint, uAdd;\n' +
          s.fragmentShader.replace('#include <colorspace_fragment>', ENCODE)
      }
      m.customProgramCacheKey = () => 'film-' + m.uuid
      m.needsUpdate = true
    })
    return group
  }
  return {
    light,
    bean: i => patch(lib.bean(i)),
    nut: i => patch(lib.nut(i)),
    ice: i => patch(lib.ice(i)),
    dispose: () => lib.dispose(),
  }
}

// The storefront bottle, unchanged, plus an optional golden light sweep and
// dimmer injected at the very end of its fragment shader.
export function filmBottle(product, art) {
  const b = createBottle(product, art)
  const u = {
    uSweep: { value: -9 }, uSweepWidth: { value: .32 }, uSweepGain: { value: 0 },
    uBDim: { value: 1 }, uBAdd: { value: new T.Color(0, 0, 0) },
  }
  b.group.traverse(o => {
    const m = o.material
    if (!m || !m.isShaderMaterial || !m.uniforms.part) return
    Object.assign(m.uniforms, u)
    m.onBeforeCompile = s => {
      s.fragmentShader = 'uniform float uSweep,uSweepWidth,uSweepGain,uBDim; uniform vec3 uBAdd;\n' +
        s.fragmentShader.replace('gl_FragColor=vec4(col,1.);', `
          float sw = p.x*.55 + p.y*.42 - uSweep;
          float beam = exp(-sw*sw/(uSweepWidth*uSweepWidth));
          float rimf = pow(1.-max(dot(normalize(n),normalize(v)),0.),1.6);
          col += vec3(1.,.78,.46)*beam*uSweepGain*(part==1.?.42:(.55+.9*rimf));
          col = col*uBDim + uBAdd;
          gl_FragColor=vec4(col,1.);`)
    }
    m.customProgramCacheKey = () => 'filmbottle-' + m.uuid
    m.needsUpdate = true
  })
  // Condensation drops: honour the dimmer too.
  b.group.traverse(o => {
    if (o.isInstancedMesh) {
      const m = o.material
      Object.assign(m.uniforms ??= {}, u)
      m.onBeforeCompile = s => {
        s.fragmentShader = 'uniform float uBDim;\n' + s.fragmentShader.replace(/gl_FragColor=vec4\(vec3\(\.04\+a\),\.41\+\.55\*a\);/, 'gl_FragColor=vec4(vec3(.04+a)*uBDim,(.41+.55*a));')
      }
      m.customProgramCacheKey = () => 'filmdrops-' + m.uuid
      m.needsUpdate = true
    }
  })
  return { ...b, u, cap: b.group.getObjectByName('cap') }
}

// Plain textured quad: raw display colour, premultiplied-free alpha.
export function texMaterial(tex, { opacity = 1, color = [1, 1, 1], depthTest = true, depthWrite = false, blending = T.NormalBlending, side = T.FrontSide } = {}) {
  return new T.ShaderMaterial({
    uniforms: { map: { value: tex }, uOpacity: { value: opacity }, uColor: { value: new T.Color(...color) }, uAddC: { value: new T.Color(0, 0, 0) } },
    vertexShader: 'varying vec2 vUv; void main(){vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'uniform sampler2D map; uniform float uOpacity; uniform vec3 uColor, uAddC; varying vec2 vUv; void main(){vec4 c=texture2D(map,vUv); gl_FragColor=vec4(c.rgb*uColor+uAddC, c.a*uOpacity);}',
    transparent: true, depthTest, depthWrite, blending, side,
  })
}

export function colorMaterial(hex, { opacity = 1, transparent = false, side = T.FrontSide } = {}) {
  const c = new T.Color(hex)
  return new T.ShaderMaterial({
    uniforms: { uColor: { value: c }, uOpacity: { value: opacity } },
    vertexShader: 'void main(){gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'uniform vec3 uColor; uniform float uOpacity; void main(){gl_FragColor=vec4(uColor,uOpacity);}',
    transparent, side,
  })
}

// Simple lit material for the brewing machine's solid parts: soft key from the
// upper left, warm bounce, rim. Display-space output.
export function solidMaterial(hex, { gloss = .25, rim = .25, side = T.FrontSide, flat = false } = {}) {
  return new T.ShaderMaterial({
    uniforms: { uColor: { value: new T.Color(hex) }, uGloss: { value: gloss }, uRim: { value: rim }, uDim: { value: 1 } },
    vertexShader: `varying vec3 vN, vV, vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vec4 mv=viewMatrix*w; vV=-mv.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*mv; }`,
    fragmentShader: `uniform vec3 uColor; uniform float uGloss,uRim,uDim; varying vec3 vN,vV,vW;
      void main(){
        vec3 N=normalize(vN); ${flat ? 'N=normalize(cross(dFdx(vW),dFdy(vW)));' : ''}
        vec3 V=normalize(cameraPosition-vW);
        vec3 L=normalize(vec3(-.55,.8,.45));
        float d=max(dot(N,L),0.);
        float wrap=.5+.5*dot(N,L);
        float spec=pow(max(dot(N,normalize(L+V)),0.),40.)*uGloss;
        float r=pow(1.-max(dot(N,V),0.),3.)*uRim;
        vec3 c=uColor*(.42+.48*wrap+.22*d) + vec3(1.,.93,.82)*spec + vec3(1.,.82,.6)*r;
        c+= vec3(.06,.03,.0)*(1.-N.y)*.5;
        gl_FragColor=vec4(c*uDim,1.);
      }`,
    side,
  })
}

// Glossy cold brew liquid: deep amber translucency, warm rim, crisp highlights.
export function liquidMaterial({ opacity = 1 } = {}) {
  return new T.ShaderMaterial({
    uniforms: { uT: { value: 0 }, uOpacity: { value: opacity }, uDim: { value: 1 }, uReveal: { value: 1 }, uTail: { value: 0 } },
    vertexShader: `varying vec3 vN, vW; varying vec2 vUv; void main(){ vUv=uv; vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `uniform float uT,uOpacity,uDim,uReveal,uTail; varying vec3 vN,vW; varying vec2 vUv;
      void main(){
        if(vUv.x>uReveal || vUv.x<uTail) discard;
        vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-vW);
        float f=pow(1.-abs(dot(N,V)),2.2);
        vec3 R=reflect(-V,N);
        float strip=exp(-pow((R.x+.55)/.12,2.))+.7*exp(-pow((R.y-.7)/.1,2.));
        float key=pow(max(dot(N,normalize(normalize(vec3(-.5,.8,.5))+V)),0.),70.);
        vec3 deep=vec3(.11,.035,.012), amber=vec3(.72,.25,.05);
        vec3 c=mix(deep,amber,f*.9+.08*sin(vUv.x*40.-uT*6.)*f);
        c+=vec3(1.,.9,.75)*(strip*.55+key*1.2);
        gl_FragColor=vec4(c*uDim, uOpacity);
      }`,
    transparent: opacity < 1,
  })
}

// Clear glass: fresnel edges and bright streaks, see-through centre.
export function glassMaterial({ tint = [1, .97, .92], strength = 1 } = {}) {
  return new T.ShaderMaterial({
    uniforms: { uTint: { value: new T.Color(...tint) }, uStrength: { value: strength } },
    vertexShader: `varying vec3 vN, vW; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vN=normalize(mat3(modelMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `uniform vec3 uTint; uniform float uStrength; varying vec3 vN,vW;
      void main(){
        vec3 N=normalize(vN); vec3 V=normalize(cameraPosition-vW);
        if(dot(N,V)<0.) N=-N;
        float f=pow(1.-abs(dot(N,V)),2.6);
        vec3 R=reflect(-V,N);
        float strips=exp(-pow((R.x+.62)/.05,2.))*.7+exp(-pow((R.x-.78)/.035,2.))*.45;
        float a=clamp(.04+.75*f+.8*strips,0.,.95)*uStrength;
        gl_FragColor=vec4(uTint*(.82+.18*f)+strips*.2,a);
      }`,
    transparent: true, depthWrite: false, side: T.DoubleSide,
  })
}
