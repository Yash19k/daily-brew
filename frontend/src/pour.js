import * as THREE from 'three'
import { createBottle } from './bottle.js'
import { createIngredients } from './ingredients.js'
import './pour.css'

const { clamp, lerp, smoothstep } = THREE.MathUtils
const floor = -2.96
const glassX = -1.22
const duration = 10.5
const start = [0, 3.4, 8.15]
const still = [1.4, 6.3, duration]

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

function makeScene(canvas, product) {
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'low-power' })
  const camera = new THREE.OrthographicCamera(-3.5,3.5,3.5,-3.5,.1,40)
  const scene = new THREE.Scene()
  const key = new THREE.DirectionalLight(0xffe1bd, 2.3)
  key.position.set(-4,5,4)
  scene.add(new THREE.HemisphereLight(0xfff6eb,0xc48055,1.7),key)
  const bottle = createBottle(product)
  scene.add(bottle.group)
  const cap = bottle.group.getObjectByName('cap')
  const glass = new THREE.Group()
  glass.position.set(glassX,floor,0)
  scene.add(glass)

  const uniforms = {
    t: { value: 0 }, fill: { value: 0 }, agitation: { value: 0 },
    roast: { value: +(product.id === 'hazelnut') },
    mouth: { value: new THREE.Vector3() }, span: { value: new THREE.Vector2() },
    targetY: { value: 0 },
  }
  const meshes = []
  function layer(geometry, vertexShader, fragmentShader, order, extra = {}) {
    const material = new THREE.ShaderMaterial({
      uniforms: { ...uniforms, ...extra }, vertexShader, fragmentShader,
      transparent: true, depthWrite: false,
    })
    const mesh = new THREE.Mesh(geometry,material)
    mesh.renderOrder = order
    meshes.push(mesh)
    glass.add(mesh)
    return mesh
  }

  const shadowGeo = new THREE.PlaneGeometry(4.5,4.5)
  function shadow(x, z, scale) {
    const mesh = layer(shadowGeo,
      'varying vec2 v; void main(){v=uv-.5; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
      `varying vec2 v;
       void main(){
         float d = length(v);
         float a = .81*(1.-smoothstep(.14,.25,d)) + .25*exp(-21.*d*d);
         gl_FragColor = vec4(.05,.017,.008,min(a,.94));
       }`, -5)
    mesh.rotation.x = -Math.PI/2
    mesh.position.set(x,0,z)
    mesh.scale.setScalar(scale)
    return mesh
  }
  shadow(0,0,1.04)
  const bottleShadow = shadow(2.34,-.22,.75)

  const shell = tumblerGeometry()
  for (const sign of [-1,1]) {
    layer(shell, surfaceShader + `
      void main(){
        p = position;
        n = normalMatrix*normal;
        gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.);
      }`, crystalFragment, sign*5, { sideSign: { value: sign } })
  }
  const ingredients = createIngredients()
  const cubes = Array.from({ length: 5 }, (_,i) => {
    const cube = ingredients.ice(i)
    cube.children[0].material.depthWrite = true
    cube.scale.setScalar(i===4 ? .89 : .97)
    glass.add(cube)
    return cube
  })
  const rings = [new THREE.Vector2(0,0),new THREE.Vector2(1,0),new THREE.Vector2(1,.99),new THREE.Vector2(1,.999)]
  for (let i = 52; i >= 0; i--) rings.push(new THREE.Vector2(i/52,1))
  const drink = layer(new THREE.LatheGeometry(rings,96),drinkVertex,drinkFragment,2)
  drink.material.depthWrite = true
  const stream = layer(new THREE.CylinderGeometry(1,1,1,20,64),streamVertex,streamFragment,3)
  stream.frustumCulled = false

  const splash = new THREE.InstancedMesh(
    new THREE.SphereGeometry(1,8,6), new THREE.MeshBasicMaterial({ color: 0xe49743 }), 34)
  splash.frustumCulled = false
  glass.add(splash)
  const particle = new THREE.Object3D()
  let width = 1, height = 1
  function resize() {
    width = canvas.clientWidth || 1
    height = canvas.clientHeight || 1
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, width < 500 ? 2 : 1.5))
    renderer.setSize(width,height,false)
    const h = Math.max(6.95,6.55*height/width)
    camera.top = h/2
    camera.right = camera.top*width/height
    camera.bottom = -camera.top
    camera.left = -camera.right
  }

  function render(t) {
    const lift = smoothstep(t,1.1,2.6)
    const tilt = smoothstep(t,1.56,2.65)
    const leave = smoothstep(t,7.93,9.7)
    const zoom = smoothstep(t,8.4,duration)
    const pour = smoothstep(t,2.65,2.96)*(1-smoothstep(t,7.55,8.02))
    const fill = 1.64*clamp((t-2.98)/4.98,0,1)
    uniforms.t.value = t
    uniforms.fill.value = fill
    uniforms.agitation.value = pour
    drink.visible = fill > .001
    if (cap) cap.visible = t < 1.1
    bottleShadow.visible = lift < .04
    bottle.group.position.set(1.12-.16*lift+5.65*leave, floor+2+2.61*lift-.42*leave, -.22*(1-lift))
    bottle.group.rotation.set(0, .11-.11*tilt, 2.04*tilt + .026*pour*Math.sin(t*2.5) - 1.64*leave)
    // Position the liquid just inside the lower edge of the bottle mouth.
    uniforms.mouth.value.set(-.15,1.925,0).applyQuaternion(bottle.group.quaternion)
      .add(bottle.group.position).sub(glass.position)
    uniforms.span.value.set(clamp((t-7.74)/.26,0,1),clamp((t-2.65)/.32,0,1))
    uniforms.targetY.value = .22+fill
    stream.visible = t>2.65 && t<8
    splash.visible = t>2.98 && t<8.02
    if (splash.visible) {
      for (let i=0;i<splash.count;i++) {
        const phase = (t*3.3+i*.387)%1
        const r = .09 + phase*(.22+.26*Math.cos(i*2)**2)
        const size = (.011+.025*Math.sin(i)**2)*pour
        particle.position.set(r*Math.sin(i*7), .22+fill+phase*(1-phase)*(.42+.5*Math.cos(i)**2), r*Math.cos(i*7))
        particle.scale.set(size,size*(1+phase),size)
        particle.updateMatrix()
        splash.setMatrixAt(i,particle.matrix)
      }
      splash.instanceMatrix.needsUpdate = true
    }
    cubes.forEach((cube,i) => {
      const a = i*Math.PI/2 + .56
      const drop = clamp((t-i*.272)/.63,0,1)
      const bounce = clamp((t-i*.272-.63)/.26,0,1)
      const radius = i===4 ? .055 : .527
      const rock = Math.sin(t*4+i)*pour
      const float = Math.max(i===4 ? 1.46 : .71, .226+fill+(i===4 ? .095 : -.118))
      cube.visible = t >= i*.272
      cube.position.set(
        radius*Math.cos(a)+.034*rock,
        lerp(5.65,float,drop*drop)+.78*bounce*(1-bounce)+.04*rock,
        radius*Math.sin(a))
      cube.rotation.set(.11*rock-.3*i, (1-drop)*2+i*.67, .5*rock+.32*i+(1-drop)*3)
    })
    const x = lerp(.24,glassX,zoom), y = lerp(0,floor+1.18,zoom)
    camera.zoom = 1 + zoom*.96
    camera.position.set(x,y+3.1,17)
    camera.lookAt(x,y,0)
    camera.updateProjectionMatrix()
    renderer.render(scene,camera)
  }
  return {
    render, resize,
    update(product) {
      bottle.setProduct(product)
      uniforms.roast.value = +(product.id === 'hazelnut')
    },
    dispose() {
      bottle.dispose()
      ingredients.dispose()
      for (const mesh of meshes) mesh.material.dispose()
      for (const geometry of new Set(meshes.map(mesh => mesh.geometry))) geometry.dispose()
      splash.geometry.dispose()
      splash.material.dispose()
      splash.dispose()
      renderer.dispose()
    },
  }
}

const artwork = `<svg class="pour-fallback" viewBox="0 0 500 500" aria-hidden="true" fill="none">
  <defs>
    <linearGradient id="coffee" x2="1" y2="0">
      <stop stop-color="#95320b"/><stop offset=".14" stop-color="#230e05"/>
      <stop offset=".56" stop-color="#481807"/><stop offset="1" stop-color="#170903"/>
    </linearGradient>
  </defs>
  <g transform="translate(210 157) rotate(-64)">
    <path fill="url(#coffee)" stroke="#f2b268" stroke-width="2"
      d="M-20 0v-43q0-12-15-22t-15-26v-173q0-12 12-12h76q12 0 12 12v173q0 16-15 26t-15 22V0Z"/>
    <path fill="#ffedce" d="M-50-244H50v144H-50z"/>
    <text transform="rotate(180)" y="151" fill="#39170c" text-anchor="middle" font-family="var(--display)" font-size="34">DAILY<tspan x="0" dy="37">BREW</tspan></text>
  </g>
  <path stroke="url(#coffee)" stroke-width="14" d="M209 155Q154 180 154 335"/>
  <ellipse cx="154" cy="443" rx="101" ry="11" fill="#130606" opacity=".64"/>
  <path fill="url(#coffee)" d="M79 325h150l-8 99H87Z"/>
  <ellipse cx="154" cy="325" rx="75" ry="15" fill="#a54a1a"/>
  <g fill="#fff1cc" fill-opacity=".46" stroke="#fff1cc" stroke-width="2">
    <rect x="100" y="296" width="42" height="42" rx="9" transform="rotate(-26 121 317)"/>
    <rect x="164" y="292" width="48" height="48" rx="9" transform="rotate(27 188 316)"/>
  </g>
  <g stroke="#fff1cc" stroke-width="3">
    <path d="M72 277l10 154q2 16 72 16t72-16l10-154"/>
    <ellipse cx="154" cy="277" rx="82" ry="15"/>
    <path d="M88 295l7 117M221 295l-7 117M85 420q69 22 138 0" opacity=".6"/>
  </g>
</svg>`

const icons = {
  pause: '<path d="M7 4v16M17 4v16" stroke-width="4"/>',
  play: '<path d="M5 3v18l15-9Z" fill="currentColor"/>',
  replay: '<path d="M4 4v6h6M4 10a8.5 8.5 0 1 1 1 7"/>',
}
function control(icon,text) {
  return `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">${icons[icon]}</svg>${text}`
}

export function mountPour(element, product) {
  element.setAttribute('aria-labelledby','pour-title')
  element.innerHTML = `<div class="pour-copy">
    <p class="pour-eyebrow">Serving guide</p>
    <h2 id="pour-title" class="pour-title">The perfect <br>pour<span>.</span></h2>
    <ol class="pour-list"></ol>
    <div class="pour-controls" data-pending>
      <button type="button"></button>
      <button type="button">${control('replay','Replay')}</button>
    </div>
  </div><div class="pour-stage" role="img" aria-label="Cold brew pouring over ice in a short glass">
    ${artwork}<canvas hidden></canvas>
  </div>`
  const stage = element.querySelector('.pour-stage')
  const fallback = stage.querySelector('svg')
  const canvas = stage.querySelector('canvas')
  const list = element.querySelector('.pour-list')
  const controls = element.querySelector('.pour-controls')
  const [toggle,replay] = controls.querySelectorAll('button')
  const reduced = matchMedia('(prefers-reduced-motion: reduce)')
  const events = new AbortController()
  const { signal } = events
  let model, visible = false, frame = 0, previous = 0, failed = false
  let time = reduced.matches ? still[1] : 0, playing = !reduced.matches
  let step = -1
  function showStep(i) {
    if (step === i) return
    step = i
    Array.from(list.children).forEach((li,j) => {
      const row = li.firstElementChild
      if (i === j && !failed) row.setAttribute('aria-current','step')
      else row.removeAttribute('aria-current')
    })
  }
  function update(productData) {
    product = productData
    element.dataset.flavour = product.id
    list.replaceChildren(...product.steps.map(({title,text},i) => {
      const li = document.createElement('li')
      const row = document.createElement(failed ? 'div' : 'button')
      if (!failed) row.type = 'button'
      row.className = 'pour-row'
      row.innerHTML = `<span class="pour-index">0${i+1}</span><span><span class="pour-step-title"></span><span class="pour-details"></span></span>`
      row.querySelector('.pour-step-title').textContent = title
      row.querySelector('.pour-details').textContent = text
      if (!failed) row.addEventListener('click',() => seek(i))
      li.append(row)
      return li
    }))
    step = -1
    model?.update(product)
    draw()
  }
  function draw() {
    showStep(time<2.1 ? 0 : time<8.12 ? 1 : 2)
    model?.render(time)
  }
  function run(now) {
    frame = 0
    if (previous) time = Math.min(duration,time+Math.min(.08,(now-previous)/1000))
    previous = now
    draw()
    if (time === duration) { playing = false; sync() }
    else frame = requestAnimationFrame(run)
  }
  function sync() {
    cancelAnimationFrame(frame)
    previous = 0
    if (failed) return
    controls.hidden = reduced.matches
    controls.toggleAttribute('data-pending',!model)
    toggle.disabled = time === duration
    toggle.innerHTML = playing ? control('pause','Pause') : control('play','Play')
    if (model && playing && visible && !document.hidden) frame = requestAnimationFrame(run)
  }
  function seek(i) {
    playing = !reduced.matches
    time = playing ? start[i] : still[i]
    draw()
    sync()
  }
  function useFallback() {
    failed = true
    sync()
    controls.hidden = canvas.hidden = true
    fallback.removeAttribute('hidden')
    model?.dispose()
    model = null
    update(product)
  }
  function resize() {
    if (!model || failed) return
    model.resize()
    draw()
  }
  function init() {
    if (model || failed) return
    try {
      canvas.hidden = false
      if (!canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'})) return useFallback()
      model = makeScene(canvas,product)
      resize()
      fallback.setAttribute('hidden','')
    } catch (error) {
      console.warn('Serving illustration in use.',error)
      useFallback()
    }
  }
  update(product)
  const observer = new IntersectionObserver(([entry]) => {
    visible = entry.intersectionRatio >= .24
    if (entry.isIntersecting) init()
    sync()
  },{threshold: [0,.24]})
  observer.observe(stage)
  const sizing = new ResizeObserver(resize)
  sizing.observe(stage)
  canvas.addEventListener('webglcontextlost',useFallback,{signal})
  document.addEventListener('visibilitychange',sync,{signal})
  reduced.addEventListener('change',() => seek(1),{signal})
  toggle.addEventListener('click',() => { playing = !playing; sync() },{signal})
  replay.addEventListener('click',() => seek(0),{signal})
  return {
    update,
    dispose() {
      events.abort()
      observer.disconnect()
      sizing.disconnect()
      cancelAnimationFrame(frame)
      model?.dispose()
      element.replaceChildren()
    },
  }
}

