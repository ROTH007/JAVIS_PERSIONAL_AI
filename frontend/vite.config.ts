import { readFileSync } from 'node:fs'

import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

// The assistant's name lives in one place, shared with the backend.
const appConfig = readFileSync(new URL('../config/app.yaml', import.meta.url), 'utf8')
const appName = /^name:[ \t]*([A-Za-z0-9][A-Za-z0-9 _-]*?)[ \t]*\r?$/m.exec(appConfig)?.[1]
if (!appName) throw new Error('config/app.yaml needs a line like "name: JAVIS"')

export default defineConfig({
  plugins: [
    vue(),
    tailwindcss(),
    { name: 'app-name', transformIndexHtml: (html) => html.replace('%APP_NAME%', appName) },
  ],
  define: { __APP_NAME__: JSON.stringify(appName) },
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy: {
      // changeOrigin keeps the Host header local, which the backend requires.
      '/api': { target: 'http://127.0.0.1:5000', changeOrigin: true },
    },
  },
  // Three.js (the HUD) is ~530 kB and loads on demand, after the first paint.
  build: { chunkSizeWarningLimit: 600 },
  test: { environment: 'jsdom', setupFiles: ['tests/setup.ts'] },
})
