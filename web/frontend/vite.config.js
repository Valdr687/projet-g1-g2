import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],

  server: {
    // Proxy : redirige les appels /api/* vers le serveur PHP (Docker, port 3000)
    // Sans cela, le navigateur bloquerait les requêtes (ports différents = CORS)
    proxy: {
      '/api': 'http://localhost:3000'
    }
  }
})
