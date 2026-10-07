import { createApp } from 'vue'
import { createRouter, createWebHashHistory } from 'vue-router'
import App from './App.vue'
import './style/main.css'

import AccueilView from './views/AccueilView.vue'
import ChargementView from './views/ChargementView.vue'
import RapportView from './views/RapportView.vue'
import HistoriqueView from './views/HistoriqueView.vue'

const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', component: AccueilView },
    { path: '/chargement', component: ChargementView },
    { path: '/rapport', component: RapportView },
    { path: '/historique', component: HistoriqueView },
  ]
})

createApp(App).use(router).mount('#app')
