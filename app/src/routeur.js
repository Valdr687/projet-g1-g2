// Routes du frontend et protection des pages.
//
// - meta.publique : page accessible sans être connecté (connexion, inscription)
// - meta.admin    : page réservée aux administrateurs
// Toutes les autres pages demandent d'être connecté.

import { createRouter, createWebHashHistory } from 'vue-router'
import { utilisateur, estAdmin } from './etat.js'
import { estConnecte, chargerProfil, definirSurSessionExpiree } from './api.js'

import AccueilView from './views/AccueilView.vue'
import ChargementView from './views/ChargementView.vue'
import RapportView from './views/RapportView.vue'
import HistoriqueView from './views/HistoriqueView.vue'
import ConnexionView from './views/ConnexionView.vue'
import InscriptionView from './views/InscriptionView.vue'
import ProfilView from './views/ProfilView.vue'
import AdminView from './views/AdminView.vue'
import FavorisView from './views/FavorisView.vue'
import AideView from './views/AideView.vue'

const routeur = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', component: AccueilView },
    { path: '/chargement', component: ChargementView },
    { path: '/rapport/:id?', component: RapportView },
    { path: '/historique', component: HistoriqueView },
    { path: '/favoris', component: FavorisView },
    { path: '/aide', component: AideView },
    { path: '/profil', component: ProfilView },
    { path: '/admin', component: AdminView, meta: { admin: true } },
    { path: '/connexion', component: ConnexionView, meta: { publique: true } },
    { path: '/inscription', component: InscriptionView, meta: { publique: true } },
  ]
})

routeur.beforeEach(async (vers) => {
  // Pages publiques : inutile d'y rester quand on est déjà connecté
  if (vers.meta.publique) {
    return estConnecte() ? '/' : true
  }

  // Pages protégées : sans jeton, on envoie vers la connexion
  // en retenant la page demandée pour y revenir ensuite
  if (!estConnecte()) {
    return { path: '/connexion', query: { suite: vers.fullPath } }
  }

  // Le profil est chargé une fois, au premier accès à une page protégée
  if (!utilisateur.value) {
    try {
      await chargerProfil()
    } catch {
      // Session expirée : la redirection vers la connexion est déjà faite.
      // API injoignable : on laisse passer, la page affichera l'erreur.
      if (!estConnecte()) return false
    }
  }

  if (vers.meta.admin && !estAdmin.value) return '/'
  return true
})

// Quand la session ne peut plus être renouvelée, retour à la connexion
definirSurSessionExpiree(() => {
  routeur.push('/connexion')
})

export default routeur
