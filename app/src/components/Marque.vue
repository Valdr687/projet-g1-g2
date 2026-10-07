<script setup>
// Nom et icône de l'instance, affichés en haut de chaque page.
// Les valeurs viennent de GET /config (voir etat.js).
import { instance } from '../etat.js'
</script>

<template>
  <div class="brand">
    <img v-if="instance.icone" class="brand-icone" :src="instance.icone" alt="" />
    {{ instance.nom }}
  </div>
</template>
