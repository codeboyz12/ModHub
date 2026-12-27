import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  build: {
    // Safari and iOS before 16.4 skip media range syntax such as `(width>=768px)`.
    cssTarget: ['chrome111', 'edge111', 'firefox114', 'safari16', 'ios16'],
  },
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
  },
})

