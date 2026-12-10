import tailwindcss from '@tailwindcss/vite'
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [vue(), tailwindcss()],
  server: {
    host: '127.0.0.1',
    port: 5173,
    proxy: {
      // changeOrigin keeps the Host header local, which the backend requires.
      '/api': { target: 'http://127.0.0.1:5000', changeOrigin: true },
    },
  },
  test: { environment: 'jsdom' },
})
