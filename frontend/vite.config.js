// Builds the storefront scripts into Flask's static folder. Flask serves the page
// (templates/product.html); Vite only bundles src/main.js and its lazy chunks.
import {defineConfig} from 'vite'

export default defineConfig({
  base: '/static/dist/',
  publicDir: 'public',
  build: {
    outDir: '../static/dist',
    emptyOutDir: true,
    rollupOptions: {
      input: 'src/main.js',
      output: {
        entryFileNames: 'app.js',
        chunkFileNames: '[name]-[hash].js',
        assetFileNames: a => a.names?.[0] === 'main.css' ? 'app.css' : '[name]-[hash][extname]',
      },
    },
  },
})
