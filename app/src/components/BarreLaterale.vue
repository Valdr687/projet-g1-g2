<script setup>
import { computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { utilisateur, estAdmin } from '../etat.js'

const router = useRouter()
const route = useRoute()

// Initiale affichée dans l'avatar (prénom de l'utilisateur connecté)
const initiale = computed(() => {
  if (!utilisateur.value) return '?'
  return utilisateur.value.name.charAt(0).toUpperCase()
})
</script>

<template>
  <aside class="sidebar">
    <a href="#" aria-label="Accueil" @click.prevent="router.push('/')">
      <div class="logo-diamond" aria-hidden="true"></div>
    </a>

    <nav class="sidebar-nav" aria-label="Principale">
      <button class="btn-icon" :class="{ active: route.path === '/' }" :aria-current="route.path === '/' ? 'page' : undefined" title="Nouvelle recherche" @click="router.push('/')">
        <img src="/icons/plus.svg" alt="" />
      </button>
      <button class="btn-icon" :class="{ active: route.path === '/historique' }" :aria-current="route.path === '/historique' ? 'page' : undefined" title="Historique" @click="router.push('/historique')">
        <img src="/icons/clock.svg" alt="" />
      </button>
      <button class="btn-icon" :class="{ active: route.path === '/favoris' }" :aria-current="route.path === '/favoris' ? 'page' : undefined" title="Favoris" @click="router.push('/favoris')">
        <img src="/icons/bookmark.svg" alt="" />
      </button>
    </nav>

    <nav class="sidebar-nav bottom" aria-label="Compte et aide">
      <button class="btn-icon" :class="{ active: route.path === '/aide' }" :aria-current="route.path === '/aide' ? 'page' : undefined" title="Aide" @click="router.push('/aide')">
        <img src="/icons/help.svg" alt="" />
      </button>
      <!-- Administration : visible uniquement pour les administrateurs -->
      <button v-if="estAdmin" class="btn-icon" :class="{ active: route.path === '/admin' }" :aria-current="route.path === '/admin' ? 'page' : undefined" title="Administration" @click="router.push('/admin')">
        <img src="/icons/settings.svg" alt="" />
      </button>
      <button class="avatar" :class="{ active: route.path === '/profil' }" :aria-current="route.path === '/profil' ? 'page' : undefined" title="Mon profil" aria-label="Mon profil" @click="router.push('/profil')">
        {{ initiale }}
      </button>
    </nav>
  </aside>
</template>
