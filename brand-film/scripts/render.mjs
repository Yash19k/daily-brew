// Renders the film in scene-sized chunks with identical encoder settings, so a
// changed scene can be re-rendered alone and the chunks joined without
// re-encoding. Usage:
//   node scripts/render.mjs                 # all chunks of the 60 s film
//   node scripts/render.mjs 3 7             # only chunks 3 and 7
//   SCALE=2 node scripts/render.mjs         # 3840 x 2160 (needs a capable machine)
import {bundle} from '@remotion/bundler'
import {renderMedia, selectComposition} from '@remotion/renderer'
import path from 'node:path'
import fs from 'node:fs'

const CHUNKS = [[0, 123], [124, 275], [276, 455], [456, 605], [606, 779], [780, 995], [996, 1171], [1172, 1323], [1324, 1661], [1662, 1799]]
const only = process.argv.slice(2).map(Number)
const scale = Number(process.env.SCALE || 1)
const comp = process.env.COMP || 'Film'
const out = process.env.OUT || 'renders/chunks'
fs.mkdirSync(out, {recursive: true})
const webpackOverride = (c) => ({...c, module: {...c.module, rules: [...(c.module?.rules ?? []), {test: /\.m?js$/, resolve: {fullySpecified: false}}]}})
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts'), webpackOverride, publicDir: path.resolve('public')})
const chromium = {gl: 'swiftshader'}
const composition = await selectComposition({serveUrl, id: comp, browserExecutable: process.env.CHROME || '/usr/bin/google-chrome', chromiumOptions: chromium})
const list = (process.env.RANGES ? JSON.parse(process.env.RANGES) : CHUNKS)
for (const [i, [a, b]] of list.entries()) {
  if (only.length && !only.includes(i)) continue
  const file = path.join(out, `${comp}-${String(i).padStart(2, '0')}.mp4`)
  const tmp = file.replace(/\.mp4$/, '.part.mp4')
  const t0 = Date.now()
  await renderMedia({
    composition, serveUrl, codec: 'h264', outputLocation: tmp, frameRange: [a, b], scale,
    crf: 16, pixelFormat: 'yuv420p', x264Preset: 'medium', imageFormat: 'jpeg', jpegQuality: 94,
    concurrency: Number(process.env.CONCURRENCY || 2), muted: true, enforceAudioTrack: false,
    browserExecutable: process.env.CHROME || '/usr/bin/google-chrome', chromiumOptions: chromium,
    onProgress: ({renderedFrames}) => { if (renderedFrames % 30 === 0) process.stdout.write(`  chunk ${i}: ${renderedFrames}/${b - a + 1}\r`) },
  })
  fs.renameSync(tmp, file)
  console.log(`chunk ${i} [${a}-${b}] ${((Date.now() - t0) / 1000).toFixed(0)} s`)
}
