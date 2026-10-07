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
    <a href="#" @click.prevent="router.push('/')">
      <div class="logo-diamond"></div>
    </a>

    <nav class="sidebar-nav">
      <button class="btn-icon" :class="{ active: route.path === '/' }" title="Nouvelle recherche" @click="router.push('/')">
        <img src="/icons/plus.svg" alt="" />
      </button>
      <button class="btn-icon" :class="{ active: route.path === '/historique' }" title="Historique" @click="router.push('/historique')">
        <img src="/icons/clock.svg" alt="" />
      </button>
      <button class="btn-icon" title="Favoris">
        <img src="/icons/bookmark.svg" alt="" />
      </button>
    </nav>

    <nav class="sidebar-nav bottom">
      <button class="btn-icon" title="Aide">
        <img src="/icons/help.svg" alt="" />
      </button>
      <!-- Administration : visible uniquement pour les administrateurs -->
      <button v-if="estAdmin" class="btn-icon" :class="{ active: route.path === '/admin' }" title="Administration" @click="router.push('/admin')">
        <img src="/icons/settings.svg" alt="" />
      </button>
      <button class="avatar" :class="{ active: route.path === '/profil' }" title="Mon profil" @click="router.push('/profil')">
        {{ initiale }}
      </button>
    </nav>
  </aside>
</template>
