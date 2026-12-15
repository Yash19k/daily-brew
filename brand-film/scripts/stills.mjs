// Render selected frames as stills (FORMAT=png for PNG): node scripts/stills.mjs out-prefix 10 45 70 ...
import {bundle} from '@remotion/bundler'
import {renderStill, selectComposition, openBrowser} from '@remotion/renderer'
import path from 'node:path'
import {createRequire} from 'node:module'
const require = createRequire(import.meta.url)
const [prefix, ...frames] = process.argv.slice(2)
const comp = process.env.COMP || 'Film'
const scale = Number(process.env.SCALE || 1)
const fmt = process.env.FORMAT || 'jpeg'
const webpackOverride = (c) => ({...c, module: {...c.module, rules: [...(c.module?.rules ?? []), {test: /\.m?js$/, resolve: {fullySpecified: false}}]}})
const serveUrl = await bundle({entryPoint: path.resolve('src/index.ts'), webpackOverride, publicDir: path.resolve('public')})
const browser = await openBrowser('chrome', {browserExecutable: '/usr/bin/google-chrome', chromiumOptions: {gl: 'swiftshader'}})
const composition = await selectComposition({serveUrl, id: comp, puppeteerInstance: browser})
for (const f of frames.map(Number)) {
  const t = Date.now()
  await renderStill({composition, serveUrl, frame: f, output: `${prefix}-${String(f).padStart(4, '0')}.${fmt === 'png' ? 'png' : 'jpg'}`, imageFormat: fmt, ...(fmt === 'png' ? {} : {jpegQuality: 88}), puppeteerInstance: browser, scale, browserExecutable: '/usr/bin/google-chrome', chromiumOptions: {gl: 'swiftshader'}})
  console.log('frame', f, Date.now() - t, 'ms')
}
await browser.close({silent: true})
