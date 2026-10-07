import { createApp, watchEffect } from 'vue'
import App from './App.vue'
import routeur from './routeur.js'
import { instance } from './etat.js'
import { chargerInstance } from './api.js'
import './style/main.css'

// Le titre de l'onglet et son icône suivent la configuration de l'instance
watchEffect(() => {
  document.title = instance.nom

  if (instance.icone) {
    let lien = document.querySelector('link[rel="icon"]')
    if (!lien) {
      lien = document.createElement('link')
      lien.rel = 'icon'
      document.head.appendChild(lien)
    }
    lien.href = instance.icone
  }
})

// Si l'API ne répond pas, on garde le nom par défaut
chargerInstance().catch(() => {})

createApp(App).use(routeur).mount('#app')
