<script setup>
import { ref, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { lireConversation, formaterDate, formaterHeure } from '../api.js'

// Rapport reçu pendant le chargement : il permet d'afficher la page
// tout de suite, sans attendre la réponse de l'API.
import { rapport as rapportRecu } from '../etat.js'

const router = useRouter()
const route = useRoute()

// Le rapport affiché : { synthese: "...", entreprises: [...] }
const rapport = ref(null)

// Titre (la question posée) et date du rapport
const titre = ref('')
const date = ref('')

const chargement = ref(false)
const erreur = ref('')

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
        <div class="topbar-actions">
          <button class="btn-ghost">
            <img src="/icons/download.svg" alt="" /> Exporter
          </button>
          <button class="btn-ghost">
            <img src="/icons/share.svg" alt="" /> Partager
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
          <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div>
              <div class="text-eyebrow">Rapport<template v-if="date"> · {{ date }}</template></div>
              <h1 class="title-large">{{ titre }}</h1>
              <div class="meta-info">
                <span class="font-mono">{{ rapport.entreprises.length }} résultats</span>
              </div>
            </div>
            <button class="btn-ghost">
              <img src="/icons/tag.svg" alt="" /> Affiner
            </button>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <!-- Synthèse générée par le LLM (texte reçu du backend) -->
        <section class="synthesis-box">
          <div class="synthesis-label">
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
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
            <button class="btn-ghost"><img src="/icons/sort.svg" alt="" /> Trier</button>
            <button class="btn-ghost"><img src="/icons/grid.svg" alt="" /> Vue</button>
          </div>
        </div>

        <!-- Liste des entreprises reçues du backend -->
        <div>
          <article v-for="entreprise in rapport.entreprises" :key="entreprise.siren" class="card">
            <header class="card-header">
              <div>
                <div class="card-rank">N° {{ entreprise.rang }} · pertinence {{ entreprise.pertinence }}</div>
                <h3 class="card-title">{{ entreprise.nom }}</h3>
              </div>
              <button class="btn-icon" title="Sauvegarder">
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
                <a v-for="source in entreprise.sources" :key="source.num" class="source-pill" href="#" @click.prevent>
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
