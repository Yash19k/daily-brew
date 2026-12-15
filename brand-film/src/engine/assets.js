import * as T from 'three'
import { staticFile } from 'remotion'
import { labelArt } from '../brand/artwork.js'
import classicJson from '../brand/products/classic.json'
import hazelnutJson from '../brand/products/hazelnut.json'

// Same shape the storefront script receives from Flask (app.py page_product()).
const toPage = p => ({
  id: p.slug, flavour: p.flavour, name: p.name, description: p.description,
  price: p.price_inr, mrp: p.mrp_inr, packSize: p.pack_count, volumeMl: p.unit_ml,
  notes: p.tasting_notes, ingredients: p.ingredients,
})
export const PRODUCTS = { classic: toPage(classicJson), hazelnut: toPage(hazelnutJson) }

export const PALETTE = {
  espresso: '#291710', chocolate: '#411F12', cream: '#F8EFDF', orange: '#C84317',
  caramel: '#EDC695', hazel: '#90340C', gold: '#F4AA55',
}
export const col = hex => new T.Color(hex) // ShaderMaterials here read these as raw display values

const images = new Map()
export function loadImage(path) {
  if (!images.has(path)) {
    images.set(path, new Promise((resolve, reject) => {
      const img = new Image()
      img.onload = () => resolve(img)
      img.onerror = () => reject(new Error('Could not load ' + path))
      img.src = staticFile(path)
    }))
  }
  return images.get(path)
}

export const FONTS = ['100px Anton', '700 100px Caveat', '400 100px "Fraunces Variable"', 'italic 470 100px "Fraunces Variable"',
  '570 100px "Fraunces Variable"', '400 100px "DM Sans Variable"', '700 100px "DM Sans Variable"',
  '100px "Arial Black"', '100px Arial']

// Everything a scene might need, loaded once per browser tab.
export async function loadAssets(dpr) {
  await Promise.all(FONTS.map(f => document.fonts.load(f)))
  await document.fonts.ready
  const suffix = dpr > 1.4 ? '@2x' : '@1x'
  const layerNames = ['bg', 'h1', 'header', 'hand', 'motto', 'select', 'micro']
  const site = {}
  for (const flavour of ['classic', 'hazelnut']) {
    site[flavour] = {}
    await Promise.all(layerNames.map(async n => {
      const img = await loadImage(`site/${flavour}-${n}${suffix}.png`)
      const tex = new T.Texture(img)
      tex.needsUpdate = true
      tex.colorSpace = T.NoColorSpace
      tex.minFilter = T.LinearFilter
      tex.generateMipmaps = false
      site[flavour][n] = tex
    }))
  }
  const sunImg = await loadImage('sun.svg')
  // sun.svg has a viewBox but no intrinsic size: rasterize it for WebGL
  const sunCanvas = document.createElement('canvas'); sunCanvas.width = 512; sunCanvas.height = 464
  sunCanvas.getContext('2d').drawImage(sunImg, 0, 0, 512, 464)
  const sunTex = new T.CanvasTexture(sunCanvas); sunTex.colorSpace = T.NoColorSpace
  const labels = { classic: labelArt(PRODUCTS.classic), hazelnut: labelArt(PRODUCTS.hazelnut) }
  return { site, labels, sunImg, sunTex }
}
