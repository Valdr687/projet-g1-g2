<script setup>
import { useRouter, useRoute } from 'vue-router'

const router = useRouter()
const route = useRoute()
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
      <button class="btn-icon" title="Paramètres">
        <img src="/icons/settings.svg" alt="" />
      </button>
      <div class="avatar">Y</div>
    </nav>
  </aside>
</template>
