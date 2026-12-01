<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { requete, rapport, piecesJointes, instance } from '../etat.js'
import { televerserDocument, supprimerDocument } from '../api.js'

const router = useRouter()
const route = useRoute()

// Ce que l'utilisateur a tapé dans le champ de recherche
const saisie = ref('')

// Message d'erreur affiché si la saisie est vide ou si un envoi échoue
const erreur = ref('')

// Téléversement en cours d'une pièce jointe
const champFichier = ref(null)
const televersement = ref(false)

// Panneau de filtres de recherche
const afficherFiltres = ref(false)
const filtres = reactive({
  localisation: '',
  secteur: '',
  effectif: '',
})

const nombreFiltresActifs = computed(() =>
  [filtres.localisation, filtres.secteur, filtres.effectif].filter((v) => v.trim()).length
)

// Suggestions rapides proposées sous le champ de recherche
const suggestions = [
  "Cabinet d'avocat à Lille",
  'Entreprises agro-alimentaires en Corse',
  'PME industrielles en Occitanie',
]

onMounted(() => {
  // Pré-remplissage depuis le bouton "Affiner" d'un rapport
  if (typeof route.query.q === 'string' && route.query.q.trim()) {
    saisie.value = route.query.q.trim()
  }
})

function formaterTaille(octets) {
  if (octets < 1024) return octets + ' o'
  if (octets < 1024 * 1024) return (octets / 1024).toFixed(1) + ' Ko'
  return (octets / (1024 * 1024)).toFixed(1) + ' Mo'
}

function ouvrirSelecteurFichier() {
  champFichier.value?.click()
}

async function surSelectionFichiers(evenement) {
  const fichiers = Array.from(evenement.target.files || [])
  evenement.target.value = ''
  if (!fichiers.length) return

  erreur.value = ''
  televersement.value = true
  try {
    for (const fichier of fichiers) {
      const doc = await televerserDocument(fichier)
      piecesJointes.value = [...piecesJointes.value, doc]
    }
  } catch (e) {
    erreur.value = e.message
  } finally {
    televersement.value = false
  }
}

async function retirerPieceJointe(doc) {
  erreur.value = ''
  try {
    await supprimerDocument(doc.id)
    piecesJointes.value = piecesJointes.value.filter((item) => item.id !== doc.id)
  } catch (e) {
    erreur.value = e.message
  }
}

function reinitialiserFiltres() {
  filtres.localisation = ''
  filtres.secteur = ''
  filtres.effectif = ''
}

function construireRequete(texte) {
  const morceaux = [texte]
  if (filtres.localisation.trim()) morceaux.push('localisation : ' + filtres.localisation.trim())
  if (filtres.secteur.trim()) morceaux.push('secteur : ' + filtres.secteur.trim())
  if (filtres.effectif.trim()) morceaux.push('effectif : ' + filtres.effectif.trim())
  return morceaux.join(' — ')
}

function lancerRecherche() {
  const texte = saisie.value.trim()
  if (!texte) {
    erreur.value = 'Décrivez les entreprises que vous cherchez.'
    return
  }

  // On efface l'erreur si elle était affichée
  erreur.value = ''

  // On sauvegarde la requête dans l'état partagé et on oublie l'ancien rapport
  requete.value = construireRequete(texte)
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
        <search class="home-search">
          <form class="search-form" @submit.prevent="lancerRecherche">
            <label for="requete-recherche" class="visually-hidden">Décrire les entreprises recherchées</label>
            <textarea
              id="requete-recherche"
              v-model="saisie"
              name="q"
              class="search-input"
              rows="2"
              maxlength="4000"
              placeholder="Ex. cabinets d'avocats en droit des affaires à Lille, plus de 5 collaborateurs..."
              @keydown.enter.exact.prevent="lancerRecherche"
            ></textarea>

          <!-- Pièces jointes ajoutées -->
          <div v-if="piecesJointes.length" class="attachments-list">
            <span v-for="doc in piecesJointes" :key="doc.id" class="attachment-chip">
              <img src="/icons/document.svg" alt="" />
              <span class="attachment-name">{{ doc.name }}</span>
              <span class="attachment-size">{{ formaterTaille(doc.size) }}</span>
              <button
                type="button"
                class="attachment-remove"
                title="Retirer cette pièce jointe"
                @click="retirerPieceJointe(doc)"
              >×</button>
            </span>
          </div>

          <!-- Panneau de filtres -->
          <div v-if="afficherFiltres" class="filters-panel">
            <div class="filters-grid">
              <div class="champ">
                <label for="filtre-localisation">Localisation</label>
                <input
                  id="filtre-localisation"
                  v-model="filtres.localisation"
                  type="text"
                  placeholder="Ex. Lille, Nord (59)..."
                />
              </div>
              <div class="champ">
                <label for="filtre-secteur">Secteur / NAF</label>
                <input
                  id="filtre-secteur"
                  v-model="filtres.secteur"
                  type="text"
                  placeholder="Ex. Droit, Agroalimentaire..."
                />
              </div>
              <div class="champ">
                <label for="filtre-effectif">Effectif</label>
                <input
                  id="filtre-effectif"
                  v-model="filtres.effectif"
                  type="text"
                  placeholder="Ex. 10+ salariés, PME..."
                />
              </div>
            </div>
            <div v-if="nombreFiltresActifs" class="filters-actions">
              <button type="button" class="btn-action" @click="reinitialiserFiltres">
                Réinitialiser les filtres
              </button>
            </div>
          </div>

          <!-- Message d'erreur -->
          <p v-if="erreur" role="alert" class="erreur-message">{{ erreur }}</p>

          <input
            ref="champFichier"
            type="file"
            multiple
            hidden
            @change="surSelectionFichiers"
          />

          <div class="search-toolbar">
            <div class="topbar-actions">
              <button
                type="button"
                class="btn-ghost"
                :disabled="televersement"
                @click="ouvrirSelecteurFichier"
              >
                <img src="/icons/plus.svg" alt="" />
                {{ televersement ? 'Envoi...' : 'Joindre' }}
              </button>
              <button
                type="button"
                class="btn-ghost"
                :class="{ active: afficherFiltres || nombreFiltresActifs > 0 }"
                :aria-expanded="afficherFiltres"
                @click="afficherFiltres = !afficherFiltres"
              >
                <img src="/icons/filter.svg" alt="" />
                Filtres<template v-if="nombreFiltresActifs"> ({{ nombreFiltresActifs }})</template>
              </button>
            </div>
            <button type="submit" class="btn-primary" title="Rechercher">
              <img src="/icons/arrow-right.svg" alt="" />
            </button>
          </div>
          </form>
        </search>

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
