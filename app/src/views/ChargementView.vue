<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { requete, rapport, piecesJointes } from '../etat.js'
import { ErreurApi, creerConversation, supprimerConversation, suivreRecherche } from '../api.js'

const router = useRouter()

// --- Chronomètre affiché dans le header ---
const tempsEcoule = ref('0.0 s')

// --- Statut de la connexion à la base de données ---
const connexionStatut = ref('connexion en cours...')

// --- Étapes du pipeline RAG ---
// Toutes en attente au départ : le backend nous dit quand chacune est terminée
const etapes = ref([
  { titre: 'Analyse de la requête et extraction des intentions',   meta: '-', statut: '' },
  { titre: 'Pré-filtrage sur les données structurées (60 Go)',     meta: '-', statut: '' },
  { titre: 'Recherche sémantique vectorielle — Qdrant (BGE-M3)',  meta: '-', statut: '' },
  { titre: 'Re-ranking sur descriptions complètes (Juge)',         meta: '-', statut: '' },
  { titre: 'Rédaction de la synthèse et vérification des sources', meta: '-', statut: '' },
])

// --- Contenu du prompt RAG (reçu du backend après l'étape 3) ---
const promptRAG = ref('')
const afficherPromptRAG = ref(false)

// --- Message d'erreur si le backend répond avec une erreur ---
const erreurMessage = ref('')

// Permet d'interrompre le flux si l'utilisateur quitte la page
let controleur = null
let intervalChrono = null

// Gestionnaires des événements SSE envoyés par le backend
const gestionnaires = {
  // Connexion à la base de données établie
  connexion(donnees) {
    connexionStatut.value = '✓ Connectée en ' + donnees.temps
  },

  // Une étape du pipeline est terminée
  etape(donnees) {
    const index = donnees.num - 1 // num va de 1 à 5, index de 0 à 4

    etapes.value[index].statut = 'fait'
    etapes.value[index].meta   = donnees.meta

    // Activer la prochaine étape si elle existe
    if (index + 1 < etapes.value.length) {
      etapes.value[index + 1].statut = 'actif'
    }
  },

  // Le prompt RAG est prêt à être affiché
  prompt_rag(donnees) {
    promptRAG.value         = donnees.contenu
    afficherPromptRAG.value = true
  },

  // Rapport final reçu → rediriger vers la page rapport
  rapport(donnees) {
    // Stocker les données dans l'état partagé pour que RapportView puisse les lire
    rapport.value = donnees
    router.push('/rapport/' + donnees.conversation_id)
  },

  // Erreur renvoyée par le backend pendant la recherche
  erreur(donnees) {
    erreurMessage.value = donnees.message
  },
}

onMounted(async () => {
  // Accès direct à la page sans requête (rechargement par exemple) : retour à l'accueil
  if (!requete.value) {
    router.replace('/')
    return
  }

  // Démarrer le chronomètre
  const t0 = performance.now()
  intervalChrono = setInterval(() => {
    const secondes = (performance.now() - t0) / 1000
    tempsEcoule.value = secondes.toFixed(1) + ' s'
  }, 100)

  // Activer la première étape dès le lancement
  etapes.value[0].statut = 'actif'

  controleur = new AbortController()
  let conversation = null
  const piecesJointesIds = piecesJointes.value.map((doc) => doc.id)
  try {
    // Chaque recherche a sa propre conversation côté API
    conversation = await creerConversation()
    await suivreRecherche(conversation.id, requete.value, gestionnaires, controleur.signal, piecesJointesIds)
    piecesJointes.value = []

    // Le flux s'est terminé sans rapport ni message d'erreur
    if (!rapport.value && !erreurMessage.value) {
      erreurMessage.value = "La recherche s'est interrompue avant la fin."
    }
  } catch (erreur) {
    // AbortError : l'utilisateur a quitté la page, rien à afficher
    if (erreur instanceof ErreurApi) {
      erreurMessage.value = erreur.message
      // La question a été refusée (quota épuisé par exemple) :
      // on ne laisse pas de conversation vide dans l'historique
      if (conversation) supprimerConversation(conversation.id).catch(() => {})
    } else if (erreur.name !== 'AbortError') {
      erreurMessage.value = "La connexion avec l'API a été coupée pendant la recherche."
    }
  }
  clearInterval(intervalChrono)
})

// Nettoyage : si l'utilisateur quitte la page avant la fin, on coupe le flux
onUnmounted(() => {
  if (controleur) controleur.abort()
  clearInterval(intervalChrono)
})
</script>

<template>
  <div class="app-container" style="height: 100vh; overflow: hidden;">
    <BarreLaterale />

    <main class="main-content" style="overflow-y: auto;">
      <header class="topbar">
        <Marque />
        <div class="topbar-actions">
          <button class="btn-ghost" @click="router.push('/')">
            <img src="/icons/stop.svg" alt="" />
            Annuler
          </button>
        </div>
      </header>

      <div class="page-container">

        <!-- En-tête de la recherche -->
        <header>
          <div class="text-eyebrow">Requête en cours</div>
          <h1 class="title-large">{{ requete }}</h1>
          <div class="meta-info">
            <span>Modèle <span class="font-mono">vauban-rag-v1</span></span>
            <span class="meta-dot"></span>
            <span class="font-mono" style="color: var(--accent);">{{ tempsEcoule }}</span>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <!-- Message d'erreur (si le backend renvoie une erreur) -->
        <p v-if="erreurMessage" role="alert" class="erreur-message" style="font-size: 15px; margin-bottom: 24px;">
          {{ erreurMessage }}
          <a href="#" @click.prevent="router.push('/')" style="color: var(--accent);">Revenir à l'accueil</a>
        </p>

        <!-- Section 1 : Connexion à la base de données -->
        <div class="connexion-box">
          <div class="connexion-titre">
            <img src="/icons/settings.svg" alt="" />
            Connexion à la base de données
          </div>
          <div class="connexion-ligne">
            <span class="connexion-cle">Endpoint</span>
            <span class="connexion-val font-mono">https://api.vauban.ai/v1/qdrant</span>
            <span class="connexion-badge">MODÈLE</span>
          </div>
          <div class="connexion-ligne">
            <span class="connexion-cle">API Key</span>
            <span class="connexion-val font-mono">vbn_••••••••••••••••••••••••••••XXXX</span>
            <span class="connexion-badge">MODÈLE</span>
          </div>
          <div class="connexion-ligne">
            <span class="connexion-cle">Statut</span>
            <span
              class="connexion-val"
              :style="{ color: connexionStatut.startsWith('✓') ? 'var(--accent)' : 'var(--text-3)' }"
            >
              {{ connexionStatut }}
            </span>
          </div>
        </div>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <!-- Section 2 : Étapes du pipeline RAG (mises à jour en temps réel via SSE) -->
        <section class="rag-steps">
          <div
            v-for="(etape, i) in etapes"
            :key="i"
            class="step-item"
            :class="{ 'is-done': etape.statut === 'fait', 'is-active': etape.statut === 'actif' }"
          >
            <div class="step-indicator"></div>
            <div class="step-content">
              <div class="step-title">{{ etape.titre }}</div>
              <div class="step-meta">{{ etape.statut === 'actif' ? 'en cours...' : etape.meta }}</div>
            </div>
          </div>
        </section>

        <!-- Section 3 : Template du prompt RAG (apparaît après l'étape 3) -->
        <div v-if="afficherPromptRAG" class="rag-prompt-box">
          <div class="rag-prompt-titre">
            <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <polyline points="16 18 22 12 16 6"></polyline>
              <polyline points="8 6 2 12 8 18"></polyline>
            </svg>
            Contexte envoyé au LLM · vauban-rag-v1
          </div>
          <pre class="rag-prompt-contenu">{{ promptRAG }}</pre>
        </div>

        <!-- Squelettes de résultats (pendant l'attente, avant le panel RAG) -->
        <section v-if="!afficherPromptRAG">
          <div class="results-header">
            <h2>Résultats préliminaires <span>—</span></h2>
          </div>
          <div class="skeleton-card">
            <div class="skeleton-line w-30"></div>
            <div class="skeleton-line h-title w-50"></div>
            <div class="skeleton-line w-90"></div>
            <div class="skeleton-line w-80"></div>
            <div class="skeleton-line w-50"></div>
          </div>
          <div class="skeleton-card">
            <div class="skeleton-line w-30"></div>
            <div class="skeleton-line h-title w-50"></div>
            <div class="skeleton-line w-90"></div>
            <div class="skeleton-line w-80"></div>
          </div>
          <div class="skeleton-card" style="opacity: 0.5;">
            <div class="skeleton-line w-30"></div>
            <div class="skeleton-line h-title w-50"></div>
            <div class="skeleton-line w-80"></div>
          </div>
        </section>

      </div>
    </main>
  </div>
</template>
