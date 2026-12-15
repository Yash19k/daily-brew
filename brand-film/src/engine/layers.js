import * as T from 'three'
import { texMaterial } from './materials.js'

// Screen-space 2D layers drawn with an orthographic camera in CSS pixels
// (origin top-left), used for backgrounds, website layers and flat graphics.
export function screenLayer(W, H) {
  const scene = new T.Scene()
  const camera = new T.OrthographicCamera(0, W, 0, -H, -1000, 1000) // y down via negative coords
  return { scene, camera }
}

// A quad covering [x,y,w,h] in CSS px, sampling a sub-rectangle of `tex`
// given in the texture's own CSS-px space (texW x texH).
export function quad(tex, { x = 0, y = 0, w, h, sub = null, texW = 1920, texH = 1080, opacity = 1, z = 0, color = [1, 1, 1] } = {}) {
  const geo = new T.PlaneGeometry(1, 1)
  geo.translate(.5, -.5, 0)
  const mat = texMaterial(tex, { opacity, color, depthTest: false })
  const mesh = new T.Mesh(geo, mat)
  mesh.position.set(x, -y, z)
  mesh.scale.set(w, h, 1)
  if (sub) {
    const [sx, sy, sw, sh] = sub
    const uv = geo.attributes.uv
    for (let i = 0; i < uv.count; i++) {
      const u = uv.getX(i), v = uv.getY(i)
      uv.setXY(i, (sx + u * sw) / texW, 1 - (sy + (1 - v) * sh) / texH)
    }
    uv.needsUpdate = true
  }
  mesh.userData.base = { x, y, w, h }
  return mesh
}

// Place a quad by its centre and scale relative to its base rectangle.
export function placeQuad(mesh, { dx = 0, dy = 0, s = 1, sx = 1, sy = 1, rot = 0, opacity } = {}) {
  const { x, y, w, h } = mesh.userData.base
  const cx = x + w / 2, cy = y + h / 2
  const ww = w * s * sx, hh = h * s * sy
  mesh.scale.set(ww, hh, 1)
  mesh.rotation.z = rot
  // geometry is anchored top-left; rotate about centre
  const ox = -ww / 2, oy = hh / 2
  const c = Math.cos(rot), sn = Math.sin(rot)
  mesh.position.set(cx + dx + ox * c - oy * sn, -(cy + dy) + ox * sn + oy * c, mesh.position.z)
  if (opacity !== undefined) mesh.material.uniforms.uOpacity.value = opacity
}

// Full-screen shader quad helper
export function shaderQuad(W, H, fragmentShader, uniforms = {}, { transparent = false, z = -500 } = {}) {
  const geo = new T.PlaneGeometry(1, 1)
  geo.translate(.5, -.5, 0)
  const mat = new T.ShaderMaterial({
    uniforms: { uRes: { value: new T.Vector2(W, H) }, ...uniforms },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=vec2(uv.x,1.-uv.y); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader, transparent, depthTest: false, depthWrite: false,
  })
  const mesh = new T.Mesh(geo, mat)
  mesh.scale.set(W, H, 1)
  mesh.position.z = z
  return mesh
}

export const NOISE_GLSL = `
float h21(vec2 p){ p=fract(p*vec2(123.34,456.21)); p+=dot(p,p+45.32); return fract(p.x*p.y); }
float h31(vec3 p){ p=fract(p*.1031); p+=dot(p,p.zyx+31.32); return fract((p.x+p.y)*p.z); }
float vnoise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y); }
float vnoise3(vec3 p){ vec3 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(mix(h31(i),h31(i+vec3(1,0,0)),f.x),mix(h31(i+vec3(0,1,0)),h31(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(h31(i+vec3(0,0,1)),h31(i+vec3(1,0,1)),f.x),mix(h31(i+vec3(0,1,1)),h31(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec2 p){ float a=.5,s=0.; for(int i=0;i<5;i++){ s+=a*vnoise(p); p=mat2(1.6,1.2,-1.2,1.6)*p; a*=.5; } return s; }
float fbm3(vec3 p){ float a=.5,s=0.; for(int i=0;i<4;i++){ s+=a*vnoise3(p); p*=2.02; a*=.5; } return s; }
`
