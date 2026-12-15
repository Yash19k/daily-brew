// Deterministic capture of the real Daily Brew storefront for scene 09.
// The page runs on Playwright's fake clock; every frame advances exactly
// 1/30 s, and all CSS/Web Animations are pinned to that same clock, so the
// flavour change, scroll-linked six-pack and pour play at true speed.
// Usage: node scripts/capture-site.mjs http://127.0.0.1:5000 public/web
import {chromium} from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const [base = 'http://127.0.0.1:5000', outDir = 'public/web'] = process.argv.slice(2)
const DPR = Number(process.env.DPR || 1.5)
const STEP = 1000 / 30
fs.mkdirSync(outDir, {recursive: true})
const browser = await chromium.launch({executablePath: process.env.CHROME || '/usr/bin/google-chrome', args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--hide-scrollbars']})
const lerp = (a, b, t) => a + (b - a) * t
const clamp = (x) => Math.max(0, Math.min(1, x))
const inOut = (t) => (t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2)
const seg = (f, a, b) => inOut(clamp((f - a) / (b - a)))

async function open() {
  const page = await browser.newPage({viewport: {width: 1920, height: 1080}, deviceScaleFactor: DPR})
  await page.addInitScript(() => {
    const seen = new Map()
    window.__sync = (v) => {
      // a quick second click can register as a double-click and select text; never show that
      window.getSelection()?.removeAllRanges()
      for (const a of document.getAnimations()) {
        if (!seen.has(a)) { seen.set(a, v); a.pause() }
        a.currentTime = Math.max(0, v - seen.get(a))
      }
    }
  })
  await page.clock.install({time: new Date('2026-12-15T09:00:00+05:30')})
  await page.goto(base + '/products/classic', {waitUntil: 'networkidle'})
  // fonts, dynamic imports and WebGL set-up resolve in real time; timers in fake time
  for (let i = 0; i < 12; i++) { await page.waitForTimeout(250); await page.clock.runFor(250) }
  await page.waitForFunction(() => document.querySelector('#motion')?.classList.contains('live'))
  return page
}

const ONLY = process.env.TAKES ? process.env.TAKES.split(',') : null
async function take(name, frames, script) {
  if (ONLY && !ONLY.includes(name)) return
  const page = await open()
  const dir = path.join(outDir, name)
  const cdp = await page.context().newCDPSession(page)
  fs.mkdirSync(dir, {recursive: true})
  let v = 0
  const cursor = []
  const state = {x: 1980, y: 1150, down: false}
  for (let f = 0; f < frames; f++) {
    const act = await script(page, f, state)
    await page.evaluate((v) => window.__sync(v), v)
    await page.clock.runFor(STEP); v += STEP
    await page.evaluate((v) => window.__sync(v), v)
    // raw DevTools capture: Playwright's screenshot would wait for a (faked) animation frame
    const {data} = await cdp.send('Page.captureScreenshot', {format: 'jpeg', quality: 90, fromSurface: true})
    fs.writeFileSync(path.join(dir, String(f).padStart(4, '0') + '.jpg'), Buffer.from(data, 'base64'))
    cursor.push({x: Math.round(state.x), y: Math.round(state.y), down: state.down, click: !!act?.click, show: state.show !== false})
    if (f % 30 === 0) console.log(name, f)
  }
  fs.writeFileSync(path.join(dir, 'cursor.json'), JSON.stringify(cursor))
  await page.close()
}

const move = async (page, s, x, y) => { s.x = x; s.y = y; await page.mouse.move(x, y) }
const scrollTo = (page, y) => page.evaluate((y) => window.scrollTo({top: y, behavior: 'instant'}), y)

// Take A (film 1404–1592): hero, drag the bottle, choose Hazelnut, scroll to the pack, add two packs
await take('a', 190, async (page, f, s) => {
  let click = false
  if (f < 14) await move(page, s, lerp(1700, 1080, seg(f, 0, 14)), lerp(1060, 640, seg(f, 0, 14)))
  else if (f < 44) {
    if (f === 14) { await page.mouse.down(); s.down = true }
    await move(page, s, lerp(1080, 700, seg(f, 14, 40)), lerp(640, 610, seg(f, 14, 40)))
    if (f === 40) { await page.mouse.up(); s.down = false }
  } else if (f < 64) await move(page, s, lerp(700, 1752, seg(f, 44, 64)), lerp(610, 866, seg(f, 44, 64)))
  else if (f === 66) { await page.mouse.down(); s.down = true }
  else if (f === 68) { await page.mouse.up(); s.down = false; click = true }
  else if (f > 96 && f < 112) await move(page, s, lerp(1752, 1500, seg(f, 96, 112)), lerp(866, 980, seg(f, 96, 112)))
  if (f >= 112 && f <= 150) await scrollTo(page, Math.round(1080 * seg(f, 112, 150)))
  if (f > 150 && f < 166) await move(page, s, lerp(1500, 1172, seg(f, 150, 166)), lerp(980, 781, seg(f, 150, 166)))
  if (f === 160 || f === 174) { await page.mouse.down(); s.down = true }
  if (f === 162 || f === 176) { await page.mouse.up(); s.down = false; click = true }
  return {click}
})

// Take B: the ingredients section
await take('b', 36, async (page, f, s) => {
  s.show = false
  if (f === 0) { await page.evaluate(() => document.querySelector('[data-id=hazelnut]').click()); await scrollTo(page, 3330); for (let i = 0; i < 6; i++) { await page.waitForTimeout(150); await page.clock.runFor(150) } }
  await scrollTo(page, Math.round(3330 + f * 1.2))
  return {}
})

// Take C: the serving guide with the pour running
await take('c', 36, async (page, f, s) => {
  s.show = false
  if (f === 0) { await page.evaluate(() => document.querySelector('[data-id=hazelnut]').click()); await scrollTo(page, 4342); for (let i = 0; i < 14; i++) { await page.waitForTimeout(150); await page.clock.runFor(250) } }
  await scrollTo(page, Math.round(4342 + f * 1.2))
  return {}
})
await browser.close()
console.log('done')
