<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import { requete, rapport } from '../etat.js'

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

// Référence vers la connexion SSE (pour pouvoir la fermer proprement)
let sourceSSE = null
let intervalChrono = null

onMounted(() => {
  // Démarrer le chronomètre
  const t0 = performance.now()
  intervalChrono = setInterval(() => {
    const secondes = (performance.now() - t0) / 1000
    tempsEcoule.value = secondes.toFixed(1) + ' s'
  }, 100)

  // Ouvrir la connexion SSE vers le backend PHP
  // Le proxy Vite redirige /api/* vers http://localhost:3000
  sourceSSE = new EventSource('/api/recherche.php?requete=' + encodeURIComponent(requete.value))

  // --- Événement : connexion à la base de données établie ---
  sourceSSE.addEventListener('connexion', (evenement) => {
    const donnees = JSON.parse(evenement.data)
    connexionStatut.value = '✓ Connectée en ' + donnees.temps
  })

  // --- Événement : une étape du pipeline est terminée ---
  sourceSSE.addEventListener('etape', (evenement) => {
    const donnees = JSON.parse(evenement.data)
    const index = donnees.num - 1 // num va de 1 à 5, index de 0 à 4

    // Marquer l'étape précédente comme "en attente active" d'abord,
    // puis la marquer comme terminée et activer la suivante
    etapes.value[index].statut = 'fait'
    etapes.value[index].meta   = donnees.meta

    // Activer la prochaine étape si elle existe
    if (index + 1 < etapes.value.length) {
      etapes.value[index + 1].statut = 'actif'
    }
  })

  // --- Événement : le prompt RAG est prêt à être affiché ---
  sourceSSE.addEventListener('prompt_rag', (evenement) => {
    const donnees = JSON.parse(evenement.data)
    promptRAG.value        = donnees.contenu
    afficherPromptRAG.value = true
  })

  // --- Événement : rapport final reçu → rediriger vers la page rapport ---
  sourceSSE.addEventListener('rapport', (evenement) => {
    const donnees = JSON.parse(evenement.data)

    // Stocker les données dans l'état partagé pour que RapportView puisse les lire
    rapport.value = donnees

    // Fermer la connexion SSE proprement
    sourceSSE.close()
    clearInterval(intervalChrono)

    // Naviguer vers la page de rapport
    router.push('/rapport')
  })

  // --- Événement : erreur renvoyée par le backend ---
  sourceSSE.addEventListener('erreur', (evenement) => {
    const donnees = JSON.parse(evenement.data)
    erreurMessage.value = donnees.message
    sourceSSE.close()
    clearInterval(intervalChrono)
  })

  // Activer la première étape dès l'ouverture de la connexion
  etapes.value[0].statut = 'actif'
})

// Nettoyage : si l'utilisateur quitte la page avant la fin, on ferme la connexion
onUnmounted(() => {
  if (sourceSSE) sourceSSE.close()
  clearInterval(intervalChrono)
})
</script>

<template>
  <div class="app-container" style="height: 100vh; overflow: hidden;">
    <BarreLaterale />

    <main class="main-content" style="overflow-y: auto;">
      <header class="topbar">
        <div class="brand">Vauban<span>·AI</span></div>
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
          <h1 class="title-large">Cabinet d'avocat à Lille</h1>
          <div class="meta-info">
            <span>France · Hauts-de-France · Lille</span>
            <span class="meta-dot"></span>
            <span>Modèle <i>vauban-rag-v1</i></span>
            <span class="meta-dot"></span>
            <span class="font-mono" style="color: var(--accent);">{{ tempsEcoule }}</span>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <!-- Message d'erreur (si le backend renvoie une erreur) -->
        <p v-if="erreurMessage" class="erreur-message" style="font-size: 15px; margin-bottom: 24px;">
          {{ erreurMessage }}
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
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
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
