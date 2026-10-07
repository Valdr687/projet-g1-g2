<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { requete, rapport, instance } from '../etat.js'

const router = useRouter()

// Ce que l'utilisateur a tapé dans le champ de recherche
const saisie = ref('')

// Message d'erreur affiché si la saisie est vide
const erreur = ref('')

// Suggestions rapides proposées sous le champ de recherche
const suggestions = [
  "Cabinet d'avocat à Lille",
  'Entreprises agro-alimentaires en Corse',
  'PME industrielles en Occitanie',
]

function lancerRecherche() {
  const texte = saisie.value.trim()
  if (!texte) {
    erreur.value = 'Décrivez les entreprises que vous cherchez.'
    return
  }

  // On efface l'erreur si elle était affichée
  erreur.value = ''

  // On sauvegarde la requête dans l'état partagé et on oublie l'ancien rapport
  requete.value = texte
  rapport.value = null

  // On navigue vers la page de chargement, qui lance la recherche
  router.push('/chargement')
}

function choisirSuggestion(texte) {
  saisie.value = texte
  lancerRecherche()
}
</script>

<template>
  <div class="app-container">
    <BarreLaterale />

    <main class="main-content">
      <div class="glow"></div>

      <header class="topbar">
        <Marque />
        <div class="topbar-actions"></div>
      </header>

      <section class="home-hero">
        <h1 class="home-title">
          <span class="accent">Quelles entreprises cherchez-vous ?</span>
        </h1>
        <p v-if="instance.description" class="home-description">{{ instance.description }}</p>

        <!-- Formulaire de recherche -->
        <form class="search-form home-search" @submit.prevent="lancerRecherche">
          <textarea
            v-model="saisie"
            class="search-input"
            rows="2"
            maxlength="4000"
            placeholder="Ex. cabinets d'avocats en droit des affaires à Lille, plus de 5 collaborateurs..."
            @keydown.enter.exact.prevent="lancerRecherche"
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

        <!-- Suggestions rapides -->
        <div class="home-suggestions">
          <a
            v-for="suggestion in suggestions"
            :key="suggestion"
            class="chip"
            href="#"
            @click.prevent="choisirSuggestion(suggestion)"
          >{{ suggestion }}</a>
        </div>
      </section>
    </main>
  </div>
</template>
