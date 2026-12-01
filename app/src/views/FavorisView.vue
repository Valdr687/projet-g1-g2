<script setup>
import { ref, computed } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { favoris, basculerFavori, viderFavoris } from '../etat.js'

const router = useRouter()

const filtre = ref('')
const confirmationEffacement = ref(false)

const favorisFiltres = computed(() => {
  const recherche = filtre.value.trim().toLowerCase()
  if (!recherche) return favoris.value
  return favoris.value.filter(
    (e) =>
      e.nom.toLowerCase().includes(recherche) ||
      (e.localisation && e.localisation.toLowerCase().includes(recherche)) ||
      (e.siren && e.siren.toLowerCase().includes(recherche))
  )
})

function toutEffacer() {
  if (!confirmationEffacement.value) {
    confirmationEffacement.value = true
    return
  }
  confirmationEffacement.value = false
  viderFavoris()
}

function rechercherSimilaire(entreprise) {
  router.push({ path: '/', query: { q: entreprise.nom } })
}

function urlSource(domaine) {
  if (!domaine) return '#'
  return domaine.startsWith('http://') || domaine.startsWith('https://') ? domaine : 'https://' + domaine
}
</script>

<template>
  <div class="app-container">
    <BarreLaterale />

    <main class="main-content">
      <header class="topbar">
        <Marque />
        <div class="topbar-actions">
          <search style="position: relative;">
            <label for="filtre-favoris" class="visually-hidden">Filtrer les favoris</label>
            <img src="/icons/search.svg" alt="" style="position: absolute; left: 16px; top: 50%; transform: translateY(-50%); opacity: 0.5; width: 14px; filter: invert(1);" />
            <input
              id="filtre-favoris"
              v-model="filtre"
              type="search"
              placeholder="Filtrer les favoris"
              style="background: var(--bg-2); border: 1px solid var(--border-1); border-radius: var(--radius-sm); padding: 8px 16px 8px 40px; color: var(--text-1); width: 240px; font-size: 13px;"
            />
          </search>
          <button v-if="favoris.length" class="btn-ghost" @click="toutEffacer" @blur="confirmationEffacement = false">
            <img src="/icons/trash.svg" alt="" />
            {{ confirmationEffacement ? 'Confirmer la suppression' : 'Tout effacer' }}
          </button>
        </div>
      </header>

      <div class="page-container">
        <header>
          <div class="text-eyebrow">Favoris</div>
          <h1 class="title-large">Entreprises sauvegardées</h1>
          <div class="meta-info">
            <span class="font-mono">{{ favoris.length }} entreprise{{ favoris.length > 1 ? 's' : '' }}</span>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <p v-if="!favoris.length" class="message-vide">
          Aucune entreprise sauvegardée pour l'instant.
          <a href="#" @click.prevent="router.push('/')" style="color: var(--accent);">Lancer une recherche</a>.
        </p>
        <p v-else-if="!favorisFiltres.length" class="message-vide">
          Aucune entreprise ne correspond à ce filtre.
        </p>

        <div v-else>
          <article v-for="entreprise in favorisFiltres" :key="entreprise.siren" class="card">
            <header class="card-header">
              <div>
                <div class="card-rank">Pertinence {{ entreprise.pertinence }}</div>
                <h3 class="card-title">{{ entreprise.nom }}</h3>
              </div>
              <div class="topbar-actions">
                <button class="btn-action" @click="rechercherSimilaire(entreprise)">Rechercher</button>
                <button class="btn-icon active" title="Retirer des favoris" @click="basculerFavori(entreprise)">
                  <img src="/icons/bookmark.svg" alt="" />
                </button>
              </div>
            </header>

            <dl class="card-meta">
              <div><dt>SIREN</dt><dd>{{ entreprise.siren }}</dd></div>
              <div><dt>SIRET (siège)</dt><dd>{{ entreprise.siret }}</dd></div>
              <div><dt>Localisation</dt><dd>{{ entreprise.localisation }}</dd></div>
            </dl>

            <p class="card-desc">{{ entreprise.description }}</p>

            <div v-if="entreprise.sources?.length" class="sources-box">
              <div class="sources-title">
                <img src="/icons/document.svg" alt="" /> Sources — {{ entreprise.sources.length }}
              </div>
              <div class="sources-list">
                <a
                  v-for="source in entreprise.sources"
                  :key="source.num"
                  class="source-pill"
                  :href="urlSource(source.domaine)"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  <span class="source-num">{{ source.num }}</span>
                  {{ source.label }}
                  <span class="source-domain">{{ source.domaine }}</span>
                </a>
              </div>
            </div>
          </article>
        </div>
      </div>
    </main>
  </div>
</template>
