<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import { requete } from '../etat.js'

const router = useRouter()

// Ce que l'utilisateur a tapé dans le champ de recherche
const saisie = ref('')

// Message d'erreur affiché si la saisie n'est pas "test"
const erreur = ref('')

function lancerRecherche() {
  // Vérification : seule la requête "avocats lille" est acceptée pour la démo
  if (saisie.value.trim().toLowerCase() !== 'avocats lille') {
    erreur.value = 'Mode démo : tapez "avocats Lille" pour lancer une recherche exemple.'
    return
  }

  // On efface l'erreur si elle était affichée
  erreur.value = ''

  // On sauvegarde la requête dans l'état partagé
  requete.value = saisie.value.trim()

  // On navigue vers la page de chargement
  router.push('/chargement')
}
</script>

<template>
  <div class="app-container">
    <BarreLaterale />

    <main class="main-content">
      <div class="glow"></div>

      <header class="topbar">
        <div class="brand">Vauban<span>·AI</span></div>
        <div class="topbar-actions"></div>
      </header>

      <section class="home-hero">
        <h1 class="home-title">
          <span class="accent">Quelles entreprises cherchez-vous ?</span>
        </h1>

        <!-- Formulaire de recherche -->
        <form class="search-form home-search" @submit.prevent="lancerRecherche">
          <textarea
            v-model="saisie"
            class="search-input"
            rows="2"
            placeholder="Ex. cabinets d'avocats en droit des affaires à Lille, plus de 5 collaborateurs..."
          ></textarea>

          <!-- Message d'erreur -->
          <p v-if="erreur" class="erreur-message">{{ erreur }}</p>

          <div class="search-toolbar">
            <div class="topbar-actions">
              <button type="button" class="btn-ghost">
                <img src="/icons/plus.svg" alt="" />
                Joindre
              </button>
              <button type="button" class="btn-ghost">
                <img src="/icons/filter.svg" alt="" />
                Filtres
              </button>
            </div>
            <button type="submit" class="btn-primary" title="Rechercher">
              <img src="/icons/arrow-right.svg" alt="" />
            </button>
          </div>
        </form>

        <!-- Suggestions rapides (elles lancent aussi le workflow démo) -->
        <div class="home-suggestions">
          <a class="chip" href="#" @click.prevent="saisie = 'avocats Lille'; lancerRecherche()">Cabinet d'avocat à Lille</a>
          <a class="chip" href="#" @click.prevent="saisie = 'avocats Lille'; lancerRecherche()">Entreprises agro-alimentaires en Corse</a>
          <a class="chip" href="#" @click.prevent="saisie = 'avocats Lille'; lancerRecherche()">PME industrielles en Occitanie</a>
        </div>
      </section>
    </main>
  </div>
</template>
