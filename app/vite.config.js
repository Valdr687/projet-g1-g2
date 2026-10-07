import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],

  server: {
    // Proxy : redirige les appels /api/* vers l'API FastAPI (port 8000)
    // en retirant le préfixe /api, que l'API ne connaît pas.
    // Le navigateur ne parle ainsi qu'à une seule origine (pas de CORS).
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
        rewrite: (chemin) => chemin.replace(/^\/api/, ''),
      }
    }
  }
})
