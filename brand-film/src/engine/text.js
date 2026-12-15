import * as T from 'three'
import { texMaterial } from './materials.js'

// Real font rendering for every word in the film: text is set with the brand
// fonts on a 2D canvas, then used as a texture in 3D so it can sit inside the
// scenes (behind liquid, in front of hills, casting shadows).
const cache = new Map()

export function textCanvas(text, {
  font = 'Anton', weight = 400, size = 200, italic = false, color = '#291710',
  tracking = 0, scaleY = 1, pad = .18, lines = null, lineHeight = 1, align = 'center',
  blur = 0, stroke = 0, strokeColor = null, res = 1,
} = {}) {
  const key = JSON.stringify(arguments)
  if (cache.has(key)) return cache.get(key)
  const rows = lines ?? [text]
  const s = size * res
  const c = document.createElement('canvas')
  const g = c.getContext('2d')
  const fontStr = `${italic ? 'italic ' : ''}${weight} ${s}px ${font.includes(' ') ? `"${font}"` : font}`
  g.font = fontStr
  g.letterSpacing = tracking * res + 'px'
  const widths = rows.map(r => g.measureText(r).width)
  const m = g.measureText('HÁgy')
  const ascent = Math.max(m.actualBoundingBoxAscent, s * .75)
  const descent = Math.max(m.actualBoundingBoxDescent, s * .2)
  const lh = s * lineHeight
  const padPx = Math.ceil(s * pad) + blur * 3 * res
  const width = Math.ceil(Math.max(...widths) + padPx * 2)
  const height = Math.ceil(((rows.length - 1) * lh + ascent + descent) * scaleY + padPx * 2)
  c.width = width
  c.height = height
  g.font = fontStr
  g.letterSpacing = tracking * res + 'px'
  g.textBaseline = 'alphabetic'
  g.fillStyle = color
  if (blur) g.filter = `blur(${blur * res}px)`
  rows.forEach((r, i) => {
    const x = align === 'center' ? (width - widths[i]) / 2 : align === 'left' ? padPx : width - padPx - widths[i]
    g.save()
    g.translate(0, padPx)
    g.scale(1, scaleY)
    const y = ascent + i * lh
    if (stroke) { g.lineWidth = stroke * res; g.strokeStyle = strokeColor || color; g.strokeText(r, x, y) }
    g.fillText(r, x, y)
    g.restore()
  })
  const out = { canvas: c, width: width / res, height: height / res, pad: padPx / res, ascent: ascent / res * scaleY }
  cache.set(key, out)
  return out
}

export function canvasTexture(canvas) {
  const t = new T.CanvasTexture(canvas)
  t.colorSpace = T.NoColorSpace
  t.anisotropy = 4
  t.minFilter = T.LinearMipmapLinearFilter
  t.generateMipmaps = true
  return t
}

// A text plane sized so that `size` CSS px of type covers `unit * size` world units.
export function textMesh(text, opts = {}, unit = 1) {
  const tc = textCanvas(text, opts)
  const tex = canvasTexture(tc.canvas)
  const geo = new T.PlaneGeometry(tc.width * unit, tc.height * unit)
  const mat = texMaterial(tex, { depthWrite: false, ...(opts.material || {}) })
  const mesh = new T.Mesh(geo, mat)
  mesh.userData = { w: tc.width * unit, h: tc.height * unit, tc }
  return mesh
}

// Faux-extruded lettering: a stack of offset planes, darkening towards the back.
export function extrudedText(text, opts = {}, unit = 1, { depth = .4, layers = 14, side = '#120805', face = null } = {}) {
  const group = new T.Group()
  const faceC = textCanvas(text, opts)
  const sideC = textCanvas(text, { ...opts, color: side })
  const faceT = canvasTexture(faceC.canvas), sideT = canvasTexture(sideC.canvas)
  const geo = new T.PlaneGeometry(faceC.width * unit, faceC.height * unit)
  for (let i = layers; i >= 0; i--) {
    const k = i / layers
    const mat = texMaterial(i === 0 ? faceT : sideT, { depthWrite: false })
    if (i) mat.uniforms.uColor.value.setScalar(1 - .45 * k)
    const m = new T.Mesh(geo, mat)
    m.position.z = -depth * k
    m.renderOrder = -i
    group.add(m)
  }
  group.userData = { w: faceC.width * unit, h: faceC.height * unit, face: group.children[group.children.length - 1] }
  return group
}
