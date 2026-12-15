// Small deterministic helpers shared by every scene. No Math.random anywhere:
// every value is a pure function of the frame, so any frame renders identically.
export const FPS = 30
export const BPM = 120
export const BEAT = 60 / BPM // 0.5 s

export const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x))
export const lerp = (a, b, t) => a + (b - a) * t
export const inv = (a, b, x) => clamp((x - a) / (b - a))
export const smooth = (a, b, x) => { const t = inv(a, b, x); return t * t * (3 - 2 * t) }
export const smoother = (a, b, x) => { const t = inv(a, b, x); return t * t * t * (t * (t * 6 - 15) + 10) }

// Easing curves (t in 0..1)
export const ease = {
  inCubic: t => t * t * t,
  outCubic: t => 1 - (1 - t) ** 3,
  inOutCubic: t => (t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2),
  outQuart: t => 1 - (1 - t) ** 4,
  inQuart: t => t ** 4,
  outExpo: t => (t >= 1 ? 1 : 1 - 2 ** (-10 * t)),
  inExpo: t => (t <= 0 ? 0 : 2 ** (10 * t - 10)),
  inOutExpo: t => t <= 0 ? 0 : t >= 1 ? 1 : t < .5 ? 2 ** (20 * t - 10) / 2 : (2 - 2 ** (-20 * t + 10)) / 2,
  outBack: (t, s = 1.70158) => 1 + (s + 1) * (t - 1) ** 3 + s * (t - 1) ** 2,
  inOutSine: t => -(Math.cos(Math.PI * t) - 1) / 2,
}
// Eased progress of x across [a,b]
export const ramp = (a, b, x, f = ease.inOutCubic) => f(inv(a, b, x))

// Damped spring step response: 0 -> 1 with controllable overshoot.
export function spring(t, { freq = 2.2, damp = .42 } = {}) {
  if (t <= 0) return 0
  const w = 2 * Math.PI * freq
  const z = damp
  if (z >= 1) return 1 - Math.exp(-w * t) * (1 + w * t)
  const wd = w * Math.sqrt(1 - z * z)
  return 1 - Math.exp(-z * w * t) * (Math.cos(wd * t) + (z * w / wd) * Math.sin(wd * t))
}

// Seeded PRNG (same LCG family the site uses in artwork.js)
export function rng(seed = 1) {
  let s = seed >>> 0
  return () => ((s = (Math.imul(1664525, s) + 1013904223) >>> 0) / 4294967296)
}
export const hash = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x) }

export const TAU = Math.PI * 2
