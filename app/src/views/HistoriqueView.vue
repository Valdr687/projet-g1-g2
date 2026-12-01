<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { listerConversations, supprimerConversation, lireDate, formaterHeure } from '../api.js'

const router = useRouter()

// Les conversations de l'utilisateur, la plus récente d'abord (GET /conversations/)
const conversations = ref([])

const chargement = ref(true)
const erreur = ref('')

// Texte tapé dans le champ de filtre
const filtre = ref('')

// "Tout effacer" demande un second clic de confirmation
const confirmationEffacement = ref(false)

onMounted(async () => {
  try {
    conversations.value = await listerConversations()
  } catch (e) {
    erreur.value = e.message
  }
  chargement.value = false
})

// Titre du groupe auquel appartient une date : "Aujourd'hui", "Hier" ou la date
function titreDuJour(date) {
  const debutDuJour = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
  const ecart = Math.round((debutDuJour(new Date()) - debutDuJour(date)) / 86400000)
  if (ecart === 0) return "Aujourd'hui"
  if (ecart === 1) return 'Hier'
  return date.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
}

// Conversations filtrées puis regroupées par jour de dernière activité
const groupes = computed(() => {
  const recherche = filtre.value.trim().toLowerCase()
  const resultat = []

  for (const conversation of conversations.value) {
    if (recherche && !conversation.name.toLowerCase().includes(recherche)) continue

    const titre = titreDuJour(lireDate(conversation.updated_at))
    let groupe = resultat[resultat.length - 1]
    if (!groupe || groupe.titre !== titre) {
      groupe = { titre, recherches: [] }
      resultat.push(groupe)
    }
    groupe.recherches.push(conversation)
  }
  return resultat
})

async function supprimer(conversation) {
  try {
    await supprimerConversation(conversation.id)
    conversations.value = conversations.value.filter((c) => c.id !== conversation.id)
  } catch (e) {
    erreur.value = e.message
  }
}

async function toutEffacer() {
  if (!confirmationEffacement.value) {
    confirmationEffacement.value = true
    return
  }
  confirmationEffacement.value = false
  for (const conversation of [...conversations.value]) {
    await supprimer(conversation)
  }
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
            <label for="filtre-historique" class="visually-hidden">Filtrer l'historique</label>
            <img src="/icons/search.svg" alt="" style="position: absolute; left: 16px; top: 50%; transform: translateY(-50%); opacity: 0.5; width: 14px; filter: invert(1);" />
            <input
              id="filtre-historique"
              v-model="filtre"
              type="search"
              placeholder="Filtrer l'historique"
              style="background: var(--bg-2); border: 1px solid var(--border-1); border-radius: var(--radius-sm); padding: 8px 16px 8px 40px; color: var(--text-1); width: 240px; font-size: 13px;"
            />
          </search>
          <button v-if="conversations.length" class="btn-ghost" @click="toutEffacer" @blur="confirmationEffacement = false">
            <img src="/icons/trash.svg" alt="" />
            {{ confirmationEffacement ? 'Confirmer la suppression' : 'Tout effacer' }}
          </button>
        </div>
      </header>

      <div class="page-container">
        <header>
          <div class="text-eyebrow">Historique des recherches</div>
          <h1 class="title-large">Vos requêtes passées</h1>
          <div class="meta-info">
            <span class="font-mono">{{ conversations.length }} recherche{{ conversations.length > 1 ? 's' : '' }}</span>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <p v-if="erreur" class="erreur-message" style="margin-bottom: 24px;">{{ erreur }}</p>

        <p v-if="chargement" class="message-vide">Chargement de l'historique...</p>
        <p v-else-if="!conversations.length && !erreur" class="message-vide">
          Aucune recherche pour l'instant.
          <a href="#" @click.prevent="router.push('/')" style="color: var(--accent);">Lancer une recherche</a>.
        </p>
        <p v-else-if="!groupes.length && !erreur" class="message-vide">Aucune recherche ne correspond à ce filtre.</p>

        <section v-for="groupe in groupes" :key="groupe.titre" class="history-group">
          <h2 class="history-group-title">{{ groupe.titre }}</h2>
          <div class="history-list">
            <a
              v-for="recherche in groupe.recherches"
              :key="recherche.id"
              href="#"
              class="history-item"
              @click.prevent="router.push('/rapport/' + recherche.id)"
            >
              <div class="history-icon"><img src="/icons/search.svg" alt="" /></div>
              <div class="history-text">{{ recherche.name }}</div>
              <div class="history-time">{{ formaterHeure(recherche.updated_at) }}</div>
              <button class="btn-icon history-supprimer" title="Supprimer cette recherche" @click.stop.prevent="supprimer(recherche)">
                <img src="/icons/trash.svg" alt="" />
              </button>
            </a>
          </div>
        </section>
      </div>
    </main>
  </div>
</template>
