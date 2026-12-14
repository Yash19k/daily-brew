import './inside.css'

export function mountInside(product) {
  const section = document.getElementById('ingredients')
  const motion = matchMedia('(prefers-reduced-motion: reduce)')
  const events = new AbortController()
  const options = { signal: events.signal }
  section.innerHTML = `
    <p class="in-eyebrow"></p>
    <h2>Inside <em>the</em> bottle<span>.</span></h2>
    <div class="in-stage">
      <div class="in-ripples" aria-hidden="true"></div>
      <div class="in-objects" aria-hidden="true"></div>
      <canvas aria-hidden="true"></canvas>
      <ol></ol>
    </div>`
  const stage = section.querySelector('.in-stage')
  const canvas = stage.querySelector('canvas')
  const objects = stage.querySelector('.in-objects')
  const list = stage.querySelector('ol')
  let active = false, started = false, lost = false, frame = 0
  let renderer, camera, library, scene
  let pieces = []
  let mouseX = 0, mouseY = 0, dx = 0, dy = 0

  function render(time) {
    frame = 0
    if (!active || document.hidden || !renderer || lost) return
    const t = motion.matches ? 0 : time * .001
    dx += (mouseX - dx) * .065
    dy += (mouseY - dy) * .065
    for (const [i, piece] of pieces.entries()) {
      const { mesh, x, y, size, angle } = piece
      const phase = t * .73 + i * 1.57
      const weight = motion.matches ? 0 : size
      mesh.position.set(x + dx * weight * .057, y + weight * (.033 * Math.sin(phase) - dy * .055), i)
      mesh.rotation.set(.16 * Math.sin(phase) + dy * .18, .29 * Math.cos(phase) + dx * .32, angle + .055 * Math.sin(phase))
    }
    renderer.render(scene, camera)
    stage.classList.add('in-ready')
    if (!motion.matches) frame = requestAnimationFrame(render)
  }

  function refresh() {
    cancelAnimationFrame(frame)
    frame = requestAnimationFrame(render)
  }

  function layout() {
    if (!renderer) return
    const w = stage.clientWidth, h = stage.clientHeight
    if (!w || !h) return
    renderer.setSize(w, h, false)
    Object.assign(camera, { left: 0, right: w, top: h, bottom: 0 })
    camera.updateProjectionMatrix()
    for (const piece of pieces) {
      const { anchor, mesh } = piece
      piece.x = anchor.offsetLeft
      piece.y = h - anchor.offsetTop
      piece.size = anchor.offsetWidth
      mesh.scale.setScalar(piece.size)
    }
    refresh()
  }

  function compose() {
    if (!scene) return
    scene.clear()
    pieces = Array.from(objects.children, (anchor, i) => {
      const mesh = library[anchor.dataset.model](i)
      scene.add(mesh)
      return { mesh, anchor, angle: Number(anchor.dataset.angle) }
    })
    layout()
  }

  async function start() {
    started = true
    try {
      const [THREE, { createIngredients }] = await Promise.all([import('three'), import('./ingredients.js')])
      if (events.signal.aborted) return
      const context = canvas.getContext('webgl2', { alpha: true, antialias: true })
      if (!context) return
      renderer = new THREE.WebGLRenderer({ canvas, context, alpha: true, antialias: true })
      renderer.setPixelRatio(Math.min(devicePixelRatio, stage.clientWidth < 680 ? 1.65 : 1.35))
      camera = new THREE.OrthographicCamera(0, 1, 1, 0, .1, 5000)
      camera.position.z = 2000
      scene = new THREE.Scene()
      library = createIngredients()
      compose()
    } catch {
      stage.classList.remove('in-ready')
    }
  }

  function update(next) {
    const count = next.ingredients.length
    stage.dataset.count = count
    section.querySelector('.in-eyebrow').textContent = `${next.flavour} cold brew  /  ${next.volumeMl} ml`
    list.innerHTML = next.ingredients.map((name, i) => `
      <li><span class="in-leader" aria-hidden="true"></span>
        <small aria-hidden="true">0${i + 1}</small>
        <h3>${name}</h3>
        ${next.ingredientNotes?.[i] ? `<p>${next.ingredientNotes[i]}</p>` : ''}
      </li>`).join('')
    const models = [['ice', -.3], ['bean', -.67], [count > 2 ? 'nut' : 'bean', .57], ['bean', 1.05], ['ice', .36]]
    objects.innerHTML = models.map(([type, angle]) =>
      `<i data-model="${type}" data-angle="${angle}" style="--angle:${-angle}rad"></i>`).join('')
    compose()
  }

  const observer = new IntersectionObserver(([entry]) => {
    active = entry.isIntersecting
    if (active && !started) start()
    refresh()
  }, { rootMargin: '130px 0px' })
  const resize = new ResizeObserver(layout)
  observer.observe(stage)
  resize.observe(stage)
  document.addEventListener('visibilitychange', refresh, options)
  motion.addEventListener('change', refresh, options)
  canvas.addEventListener('webglcontextlost', () => {
    lost = true
    stage.classList.remove('in-ready')
  }, options)
  canvas.addEventListener('webglcontextrestored', () => {
    lost = false
    refresh()
  }, options)
  stage.addEventListener('pointermove', e => {
    if (motion.matches || e.pointerType === 'touch') return
    const rect = stage.getBoundingClientRect()
    mouseX = (e.clientX - rect.left) * 2 / rect.width - 1
    mouseY = (e.clientY - rect.top) * 2 / rect.height - 1
  }, options)
  stage.addEventListener('pointerleave', () => { mouseX = mouseY = 0 }, options)
  update(product)
  return {
    update,
    dispose() {
      observer.disconnect()
      resize.disconnect()
      events.abort()
      cancelAnimationFrame(frame)
      library?.dispose()
      renderer?.dispose()
      section.replaceChildren()
    },
  }
}
