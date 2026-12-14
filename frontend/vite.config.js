// Builds the storefront scripts into Flask's static folder. Flask serves the page
// (templates/product.html); Vite only bundles src/main.js and its lazy chunks, plus
// src/chat.js, a separate entry the page loads only when CHAT_ENABLED=yes (ADR-056).
import {defineConfig} from 'vite'
import {createHash} from 'node:crypto'
import {readFileSync, readdirSync} from 'node:fs'

// Fingerprint of everything the bundle is built from. test_storefront.py recomputes it,
// so a source edit without `npm run build` fails the offline suite.
const walk = dir => readdirSync(dir, {withFileTypes: true})
  .flatMap(e => e.isDirectory() ? walk(`${dir}/${e.name}`) : [`${dir}/${e.name}`])
export function sourceHash() {
  const hash = createHash('sha256')
  for (const path of ['package-lock.json', 'vite.config.js', ...walk('src'), ...walk('public')].sort()) {
    hash.update(path + '\n' + readFileSync(path, 'utf8').replace(/\r/g, '') + '\n')
  }
  return hash.digest('hex')
}
const stamp = {
  name: 'build-stamp',
  generateBundle() {
    this.emitFile({type: 'asset', fileName: 'build-stamp.json', source: JSON.stringify({sources: sourceHash()}) + '\n'})
  },
}

export default defineConfig({
  base: '/static/dist/',
  publicDir: 'public',
  plugins: [stamp],
  build: {
    outDir: '../static/dist',
    emptyOutDir: true,
    rollupOptions: {
      input: {main: 'src/main.js', chat: 'src/chat.js'},
      output: {
        entryFileNames: c => c.name === 'chat' ? 'chat.js' : 'app.js',
        chunkFileNames: '[name]-[hash].js',
        assetFileNames: a => ({'main.css': 'app.css', 'chat.css': 'chat.css'})[a.names?.[0]] ?? '[name]-[hash][extname]',
      },
    },
  },
})
