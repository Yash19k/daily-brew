import * as THREE from 'three'

const tau = Math.PI * 2
const sq = x => x * x

// Shared tileable volume. Sampling in object space keeps the grain attached
// through a complete rotation, including at the poles and the bean's crease.
function grainVolume() {
  const size = 32
  const bytes = new Uint8Array(size ** 3 * 4)
  let state = 43219
  for (let i = 0; i < bytes.length; i++) {
    state = Math.imul(1664525, state) + 1013904223 | 0
    bytes[i] = state >>> 24
  }
  const texture = new THREE.Data3DTexture(bytes, size, size, size)
  texture.format = THREE.RGBAFormat
  texture.wrapS = texture.wrapT = texture.wrapR = THREE.RepeatWrapping
  texture.minFilter = texture.magFilter = THREE.LinearFilter
  texture.needsUpdate = true
  return texture
}

function seedShape(nut, seed) {
  const positions = [], features = [], indices = []
  const rows = nut ? 32 : 42
  const cols = nut ? 56 : 72
  for (let j = 0; j <= rows; j++) {
    const phi = Math.PI * (j / rows - 0.5)
    const h = Math.sin(phi)
    const r = Math.cos(phi)
    const y = h / 2
    for (let i = 0; i < cols; i++) {
      if (i > 0 && (j === 0 || j === rows)) break
      const a = tau * i / cols
      const side = Math.sin(a)
      const front = Math.cos(a)
      const ripple = Math.sin(7 * a + h * 3 + seed) + Math.cos(13 * a - h * 5)
      if (nut) {
        const ribs = Math.sin(19 * a + 0.8 * h) * 0.0035
        const radius = (0.47 - 0.072 * h - 0.107 * Math.max(0, h) ** 3 + ripple * 0.006 + ribs) * r
        const x = side * radius + 0.032 * h * h
        const z = front * radius * 0.95
        const lift = Math.max(0, -h - 0.81) * 0.3
        positions.push(x, y + lift - r * 0.025 + 0.012 * x, z)
        features.push(0, 0, seed)
      } else {
        // Tight loops at the join of the two lobes preserve a crisp, wavy
        // centre split even when the seed is viewed from a shallow angle.
        const sx = side * (0.26 + Math.abs(side) * 0.74)
        const sz = Math.sign(front) * Math.sqrt(1 - sx * sx)
        const profile = r ** 0.88 * (1 + ripple * 0.012)
        const cleft = sx + 0.018 * Math.sin(19 * h + seed) + 0.007 * Math.cos(51 * h)
        const d = sz > 0 ? Math.abs(cleft) : 2
        const depth = 0.11 * Math.exp(-d * 31) + 0.043 * Math.exp(-d * 6)
        const wave = 0.067 * Math.sin(h * 3.65 + 0.52 * seed) + 0.019 * Math.sin(9 * h + seed)
        const x = (0.35 * sx * (1 - h * 0.07) + wave * 0.56) * profile
        const z = (sz * (sz > 0 ? 0.208 : 0.264) - depth + 0.012 * sx) * profile
        positions.push(x, y + 0.042 * x, z)
        features.push(sz > 0 ? cleft : (side < 0 ? -2 : 2), sz, seed)
      }
    }
  }

  const at = (j, i) => j === 0 ? 0 : 1 + (j - 1) * cols + (j === rows ? 0 : i % cols)
  for (let j = 0; j < rows; j++) {
    for (let i = 0; i < cols; i++) {
      const a = at(j, i), b = at(j, i + 1)
      const c = at(j + 1, i), d = at(j + 1, i + 1)
      if (j > 0) indices.push(a, b, c)
      if (j < rows - 1) indices.push(b, d, c)
    }
  }
  const geometry = new THREE.BufferGeometry()
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
  geometry.setAttribute('feature', new THREE.Float32BufferAttribute(features, 3))
  geometry.setIndex(indices)
  geometry.computeVertexNormals()
  return geometry.center()
}

function iceShape(seed) {
  const geo = new THREE.BoxGeometry(2, 2, 2, 16, 16, 16)
  const pos = geo.attributes.position
  const p = new THREE.Vector3()
  const core = new THREE.Vector3()
  const features = []
  for (let i = 0; i < pos.count; i++) {
    p.fromBufferAttribute(pos, i)
    for (let k = 0; k < 3; k++) p.setComponent(k, Math.sin(Math.PI * p.getComponent(k) / 2))
    core.copy(p).clampScalar(-0.73, 0.73)
    p.sub(core).setLength(0.27).add(core)
    const { x, y, z } = p
    const folds = 0.023 * Math.sin(3 * x + 5 * y + seed) * Math.cos(z * 5 - y)
    const dents = 0.008 * Math.sin(x * 7 - y * 8 + 5 * z + seed)
    const hollow = 0.083 * Math.exp(-5 * (sq(x) + sq(y - 0.17)))
    p.multiplyScalar(0.365 * (1 + folds + dents - hollow))
    pos.setXYZ(i, p.x + 0.012 * y * z, p.y * 0.99, p.z)
    features.push(0, 0, seed)
  }
  geo.setAttribute('feature', new THREE.Float32BufferAttribute(features, 3))
  geo.computeVertexNormals()
  return geo
}

const varyings = `
  varying vec3 obj, norm, eye, point, shape, objectRay;
`
const vertexShader = varyings + `
  attribute vec3 feature;
  void main() {
    vec4 mv = modelViewMatrix * vec4(position, 1.);
    point = mv.xyz;
    eye = isOrthographic ? vec3(0., 0., 1.) : -mv.xyz;
    objectRay = -eye * normalMatrix;
    norm = normalMatrix * normal;
    obj = position;
    shape = feature;
    gl_Position = projectionMatrix * mv;
  }
`

const surface = varyings + `
  uniform highp sampler3D field;

  vec4 grain(vec3 p) {
    return texture(field, (p + vec3(shape.z * 3.19)) / 32.) - 0.5;
  }

  // Differentiate local relief in view space using the object's projected
  // scale, so a close-up and a tiny seed have the same surface roughness.
  vec3 embossed(vec3 n, float height) {
    vec3 dx = dFdx(point), dy = dFdy(point);
    vec3 s = cross(dy, n), t = cross(n, dx);
    float det = dot(dx, s);
    float units = length(norm);
    vec3 gradient = dFdx(height) * s + dFdy(height) * t;
    return normalize(n - gradient * sign(det) / max(abs(det) * units, 1e-10));
  }

  vec3 srgbToLinear(vec3 c) {
    return pow(max(vec3(0.), c + .055) / 1.055, vec3(2.4));
  }
`

const shell = surface + `
  void main() {
    vec4 cloudy = grain(obj * 6.);
    vec4 mid = grain(obj * 23. + cloudy.xyz * .75);
    vec4 fine = grain(obj * 84.);
    vec3 n = normalize(norm);
    vec3 v = normalize(eye);
    vec3 l = normalize(vec3(-.67, .84, .55));
    vec3 r = normalize(vec3(1., .2, -.42));
    float patina = .46 * cloudy.x + .4 * mid.x + .32 * fine.x;
    float relief = .0085 * cloudy.z + .0048 * mid.y + .0025 * fine.y;

    #ifdef NUT
      vec3 fibres = vec3(obj.x - .02 * obj.y, obj.y * .14, obj.z);
      vec4 stripes = grain(42. * fibres + .54 * cloudy.xyz);
      vec4 thin = grain(131. * fibres + cloudy.xyz);
      float cut = smoothstep(.21, .45, stripes.g + thin.z * .35);
      relief += .0026 * stripes.r - .002 * cut;
      float crown = smoothstep(.24, .29, -obj.y + .26 * obj.z + .032 * mid.z + cloudy.x * .044);
      vec3 bark = mix(vec3(.39, .151, .052), vec3(.97, .61, .31),
                       .54 + patina * .47 + .55 * stripes.x + .3 * thin.x - .32 * cut);
      vec3 husk = vec3(.94, .746, .494) + (.53 * mid.w + fine.z) * .18;
      float pale = smoothstep(.19, .49, obj.y + .07 * stripes.x + .04 * mid.r);
      vec3 colour = mix(bark, husk, max(crown, pale * .9));
      float occlusion = 1.;
      float gloss = mix(.24, .095, crown);
    #else
      float d = shape.y > 0. ? abs(shape.x) : 1.;
      float crease = 1. - smoothstep(.005, .099, d + .02 * mid.x);
      float occlusion = 1. - .41 * exp(-12. * d) - .52 * crease;
      vec3 colour = mix(vec3(.19,.062,.026), vec3(.68,.32,.13),
                        .52 + patina * 1.3 + .16 * cloudy.w + .07 * fine.w);
      float parchment = smoothstep(.01,.068,d) * (1. - smoothstep(.068,.16,d));
      float flecks = smoothstep(-.04,.29, mid.z + .5 * fine.y + .1 * cloudy.z);
      colour = mix(colour, vec3(.85,.57,.29), parchment * (.14 + .77 * flecks));
      relief += .005 * mid.r + .0027 * fine.z;
      float gloss = .33 + .22 * cloudy.x;
    #endif

    n = embossed(n, relief);
    float diffuse = max(0., dot(n, l) * .68 + .32);
    float edge = pow(clamp(1. - dot(v, n), 0., 1.), 3.);
    float key = max(0., dot(n, normalize(l + v)));
    float fill = max(0., dot(n, normalize(r + v)));
    float sheen = gloss * (.5 * pow(key, 12.) + .72 * pow(key, 78.) + .87 * pow(fill, 40.));
    vec3 warm = vec3(1., .827, .68);
    vec3 c = colour * (.36 + .73 * diffuse + .1 * n.y);
    c += warm * (.19 * edge + .23 * pow(max(dot(r, n), 0.), 4.));
    c += sheen * vec3(1., .925, .84);
    gl_FragColor = vec4(srgbToLinear(c * occlusion), 1.);
    #include <colorspace_fragment>
  }
`

const glass = surface + `
  float glint(float x, float width) {
    return 1. - smoothstep(width * .35, width, abs(x));
  }

  void main() {
    vec4 warp = grain(obj * 5.);
    vec4 haze = grain(obj * 14.);
    vec4 crystal = grain(obj * 47.);
    vec3 n = embossed(normalize(norm), .011 * warp.y + .003 * haze.z + .0014 * crystal.y);
    vec3 view = normalize(eye);
    vec3 reflected = reflect(-view, n);
    float rim = pow(clamp(1. - dot(n, view), 0., 1.), 2.1);
    float strip = glint(reflected.x + .74, .17) + glint(reflected.y - .78, .15);
    float dark = glint(reflected.x - .87, .14) + glint(reflected.y + .86, .19);

    // Refract through the entrance face, then intersect the three rear
    // slabs. Close pairs of intersections catch light at a submerged edge.
    vec3 p = obj / .365;
    vec3 face = normalize(p - clamp(p, -.7, .7));
    vec3 ray = refract(normalize(objectRay), face, .752);
    ray = normalize(ray + .063 * warp.xyz + .029 * haze.xyz);
    vec3 distanceToBack = (vec3(1.) - p * sign(ray)) / max(abs(ray), vec3(.001));
    float depth = max(0., min(min(distanceToBack.x, distanceToBack.y), distanceToBack.z));
    vec3 exitPoint = p + depth * ray;
    vec3 b = abs(exitPoint);
    float join = max(max(min(b.x,b.y), min(b.x,b.z)), min(b.y,b.z));
    float backEdge = smoothstep(.73, .97, join + .081 * haze.x);
    float border = glint(join - .795 + .048 * haze.y, .041);

    vec3 local = p + .51 * depth * ray;
    vec4 faults = grain(local * 3.4);
    vec4 facets = grain(exitPoint * 2.8);
    float vein = local.y - .48 * local.x + .29 * local.z + .16 * faults.r;
    float splits = glint(vein + .24, .04) + glint(vein + .44 * local.x - .47, .021);
    splits += glint(local.z + .26 * local.x - .36 + .09 * facets.g, .032);
    float bubbles = smoothstep(.26, .49, crystal.r + .27 * faults.r);
    float frost = smoothstep(-.04, .39, faults.b + facets.r * .38 + .38 * crystal.w);
    float diffuse = .5 + .5 * dot(n, normalize(vec3(-.47,.88,.24)));
    vec3 silver = vec3(.64,.631,.603);
    vec3 c = mix(silver, vec3(.993,.996,1.), diffuse);
    c += .15 * facets.r + .096 * haze.w + .068 * crystal.b;
    c -= vec3(.36,.32,.28) * (backEdge * (.78 + .66 * facets.w) + dark * .57);
    c = mix(c, vec3(1.), clamp(frost * .53 + bubbles + splits * .69 + border * .43, 0., 1.));
    c += .46 * strip + .23 * rim;
    c -= .26 * smoothstep(.46, .99, rim);
    float opacity = clamp(.42 + .5 * (backEdge + rim + strip + dark + splits + bubbles + frost), .0, .97);
    gl_FragColor = vec4(srgbToLinear(c), opacity);
    #include <colorspace_fragment>
  }
`

export function createIngredients() {
  const field = grainVolume()
  const options = { vertexShader, uniforms: { field: { value: field } } }
  const materials = {
    bean: new THREE.ShaderMaterial({ ...options, fragmentShader: shell }),
    nut: new THREE.ShaderMaterial({ ...options, fragmentShader: shell, defines: { NUT: 1 } }),
    ice: new THREE.ShaderMaterial({ ...options, fragmentShader: glass, transparent: true, depthWrite: false }),
  }
  const geometries = new Map()
  function factory(type) {
    return (seed = 1) => {
      const variant = Math.abs(Math.floor(seed)) % 3
      const id = type + variant
      if (!geometries.has(id)) {
        geometries.set(id, type === 'ice' ? iceShape(variant) : seedShape(type === 'nut', variant))
      }
      const group = new THREE.Group()
      const mesh = new THREE.Mesh(geometries.get(id), materials[type])
      if (type === 'ice') mesh.rotation.set(.29, -.36, .08)
      group.add(mesh)
      return group
    }
  }

  return {
    bean: factory('bean'),
    nut: factory('nut'),
    ice: factory('ice'),
    dispose() {
      for (const geo of geometries.values()) geo.dispose()
      geometries.clear()
      for (const material of Object.values(materials)) material.dispose()
      field.dispose()
    },
  }
}

