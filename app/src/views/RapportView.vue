<script setup>
import { ref, computed, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { lireConversation, formaterDate, formaterHeure } from '../api.js'

// Rapport reçu pendant le chargement : il permet d'afficher la page
// tout de suite, sans attendre la réponse de l'API.
import { rapport as rapportRecu, estFavori, basculerFavori } from '../etat.js'

const router = useRouter()
const route = useRoute()

// Le rapport affiché : { synthese: "...", entreprises: [...] }
const rapport = ref(null)

// Titre (la question posée) et date du rapport
const titre = ref('')
const date = ref('')

const chargement = ref(false)
const erreur = ref('')

// Confirmation temporaire pour le bouton Partager
const partageCopie = ref(false)
let timerPartage = null

// Tri des entreprises : 'pertinence-desc' | 'pertinence-asc' | 'nom'
const modeTri = ref('pertinence-desc')
const LABELS_TRI = {
  'pertinence-desc': 'Pertinence ↓',
  'pertinence-asc': 'Pertinence ↑',
  nom: 'Nom A–Z',
}

// Mode d'affichage : 'liste' | 'grille'
const modeVue = ref('liste')

function lireScore(valeur) {
  return Number.parseFloat(String(valeur ?? '0').replace(',', '.')) || 0
}

const entreprisesTriees = computed(() => {
  if (!rapport.value?.entreprises) return []
  const liste = [...rapport.value.entreprises]
  if (modeTri.value === 'pertinence-asc') {
    return liste.sort((a, b) => lireScore(a.pertinence) - lireScore(b.pertinence))
  }
  if (modeTri.value === 'nom') {
    return liste.sort((a, b) => a.nom.localeCompare(b.nom, 'fr'))
  }
  return liste.sort((a, b) => lireScore(b.pertinence) - lireScore(a.pertinence))
})

function changerTri() {
  const ordre = ['pertinence-desc', 'pertinence-asc', 'nom']
  modeTri.value = ordre[(ordre.indexOf(modeTri.value) + 1) % ordre.length]
}

function basculerVue() {
  modeVue.value = modeVue.value === 'liste' ? 'grille' : 'liste'
}

function affinerRecherche() {
  router.push({ path: '/', query: titre.value ? { q: titre.value } : {} })
}

async function partagerRapport() {
  try {
    await navigator.clipboard.writeText(window.location.href)
    partageCopie.value = true
    clearTimeout(timerPartage)
    timerPartage = setTimeout(() => {
      partageCopie.value = false
    }, 2500)
  } catch {
    erreur.value = 'Impossible de copier le lien dans le presse-papiers.'
  }
}

function exporterRapport() {
  if (!rapport.value) return
  const lignes = [
    `# ${titre.value || 'Rapport Vauban AI'}`,
    date.value ? `\n*Généré le ${date.value}*` : '',
    '\n## Synthèse\n',
    rapport.value.synthese,
    '\n## Entreprises identifiées\n',
  ]
  for (const entreprise of entreprisesTriees.value) {
    lignes.push(`### ${entreprise.rang}. ${entreprise.nom} (pertinence ${entreprise.pertinence})`)
    lignes.push(`- **SIREN** : ${entreprise.siren}`)
    lignes.push(`- **SIRET (siège)** : ${entreprise.siret}`)
    lignes.push(`- **Localisation** : ${entreprise.localisation}`)
    lignes.push(`\n${entreprise.description}\n`)
    if (entreprise.sources?.length) {
      const refs = entreprise.sources.map((s) => `${s.label} (${s.domaine})`).join(', ')
      lignes.push(`*Sources : ${refs}*\n`)
    }
  }
  const blob = new Blob([lignes.join('\n')], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const slug = (titre.value || 'rapport')
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 50)
  const lien = document.createElement('a')
  lien.href = url
  lien.download = `vauban-${slug || 'rapport'}.md`
  lien.click()
  URL.revokeObjectURL(url)
}

function urlSource(domaine) {
  if (!domaine) return '#'
  return domaine.startsWith('http://') || domaine.startsWith('https://') ? domaine : 'https://' + domaine
}

// Charge le rapport de la conversation indiquée dans l'adresse (/rapport/<id>)
async function chargerRapport(id) {
  rapport.value = null
  titre.value = ''
  date.value = ''
  erreur.value = ''
  if (!id) return

  // Rapport tout juste reçu par ChargementView
  if (rapportRecu.value && rapportRecu.value.conversation_id === id) {
    rapport.value = rapportRecu.value
  }

  chargement.value = true
  try {
    const conversation = await lireConversation(id)
    titre.value = conversation.name

    // Le rapport est porté par la dernière réponse de la conversation
    const reponses = conversation.messages.filter((message) => message.report)
    const derniere = reponses[reponses.length - 1]
    if (derniere) {
      rapport.value = derniere.report
      date.value = formaterDate(derniere.timestamp) + ' · ' + formaterHeure(derniere.timestamp)
    }
  } catch (e) {
    erreur.value = e.message
  }
  chargement.value = false
}

watch(() => route.params.id, chargerRapport, { immediate: true })
</script>

<template>
  <div class="app-container">
    <BarreLaterale />

    <main class="main-content">
      <header class="topbar">
        <Marque />
        <div v-if="rapport" class="topbar-actions">
          <button class="btn-ghost" @click="exporterRapport">
            <img src="/icons/download.svg" alt="" /> Exporter
          </button>
          <button class="btn-ghost" :class="{ active: partageCopie }" @click="partagerRapport">
            <img src="/icons/share.svg" alt="" /> {{ partageCopie ? 'Lien copié' : 'Partager' }}
          </button>
        </div>
      </header>

      <!-- Pas de rapport à afficher (chargement, erreur ou accès direct à /rapport) -->
      <div v-if="!rapport" class="page-container">
        <p style="color: var(--text-3); text-align: center; margin-top: 80px;">
          <template v-if="chargement">Chargement du rapport...</template>
          <template v-else>
            {{ erreur || 'Aucun rapport disponible.' }}
            <a href="#" @click.prevent="router.push('/')" style="color: var(--accent);">Lancer une recherche</a>.
          </template>
        </p>
      </div>

      <!-- Rapport complet (données reçues du backend) -->
      <div v-else class="page-container">

        <!-- En-tête du rapport -->
        <header>
          <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 16px;">
            <div>
              <div class="text-eyebrow">Rapport<template v-if="date"> · {{ date }}</template></div>
              <h1 class="title-large">{{ titre }}</h1>
              <div class="meta-info">
                <span class="font-mono">{{ rapport.entreprises.length }} résultats</span>
              </div>
            </div>
            <button class="btn-ghost" @click="affinerRecherche">
              <img src="/icons/tag.svg" alt="" /> Affiner
            </button>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <p v-if="erreur" role="alert" class="erreur-message" style="margin-bottom: 24px;">{{ erreur }}</p>

        <!-- Synthèse générée par le LLM (texte reçu du backend) -->
        <section class="synthesis-box">
          <div class="synthesis-label">
            <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <polygon points="12 2 15.09 8.26 22 9.27 17 14.14 18.18 21.02 12 17.77 5.82 21.02 7 14.14 2 9.27 8.91 8.26 12 2"></polygon>
            </svg>
            Synthèse Vauban AI
          </div>
          <p>{{ rapport.synthese }}</p>
        </section>

        <!-- En-tête de la liste -->
        <div class="results-header">
          <h2>Entreprises identifiées <span>· {{ rapport.entreprises.length }}</span></h2>
          <div class="topbar-actions">
            <button class="btn-ghost" @click="changerTri">
              <img src="/icons/sort.svg" alt="" /> {{ LABELS_TRI[modeTri] }}
            </button>
            <button class="btn-ghost" :class="{ active: modeVue === 'grille' }" :aria-pressed="modeVue === 'grille'" @click="basculerVue">
              <img src="/icons/grid.svg" alt="" /> {{ modeVue === 'grille' ? 'Liste' : 'Grille' }}
            </button>
          </div>
        </div>

        <!-- Liste ou grille des entreprises reçues du backend -->
        <div :class="{ 'results-grid': modeVue === 'grille' }">
          <article v-for="entreprise in entreprisesTriees" :key="entreprise.siren" class="card">
            <header class="card-header">
              <div>
                <div class="card-rank">N° {{ entreprise.rang }} · pertinence {{ entreprise.pertinence }}</div>
                <h3 class="card-title">{{ entreprise.nom }}</h3>
              </div>
              <button
                class="btn-icon"
                :class="{ active: estFavori(entreprise.siren) }"
                :aria-pressed="estFavori(entreprise.siren)"
                :title="estFavori(entreprise.siren) ? 'Retirer des favoris' : 'Sauvegarder'"
                @click="basculerFavori(entreprise)"
              >
                <img src="/icons/bookmark.svg" alt="" />
              </button>
            </header>

            <dl class="card-meta">
              <div><dt>SIREN</dt><dd>{{ entreprise.siren }}</dd></div>
              <div><dt>SIRET (siège)</dt><dd>{{ entreprise.siret }}</dd></div>
              <div><dt>Localisation</dt><dd>{{ entreprise.localisation }}</dd></div>
            </dl>

            <p class="card-desc">{{ entreprise.description }}</p>

            <div class="sources-box">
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
