import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

// El portal consume la API del Servicio de Generacion Curricular (FastAPI) en :8000.
// El proxy evita CORS en desarrollo y reproduce el enrutamiento del API Gateway.
export default defineConfig({
  plugins: [react()],
  // `vite preview` sirve la compilación para la revisión con expertos y reutiliza el proxy de `server`.
  // El Quick Tunnel de Cloudflare llega con un nombre de trycloudflare.com (PLAN-expert-review-deployment).
  preview: {
    port: 4173,
    strictPort: true,
    allowedHosts: ['.trycloudflare.com'],
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    css: false,
    restoreMocks: true,
  },
})
