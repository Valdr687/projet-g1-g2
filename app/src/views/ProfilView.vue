<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { utilisateur, estAdmin } from '../etat.js'
import { lireQuota, deconnecter, formaterDate, lireDate } from '../api.js'

const router = useRouter()

// Quota de l'utilisateur : { limit, utilisation, reset_date, history: [{ date, utilisation }] }
const quota = ref(null)
const erreur = ref('')

onMounted(async () => {
  try {
    quota.value = await lireQuota()
  } catch (e) {
    erreur.value = e.message
  }
})

// Part du quota consommée, en pourcentage (pour la jauge)
const pourcentage = computed(() => {
  if (!quota.value) return 0
  return Math.min(100, Math.round((quota.value.utilisation / quota.value.limit) * 100))
})

// Plus forte consommation journalière : elle donne l'échelle des barres de l'historique
const maximumJournalier = computed(() => {
  if (!quota.value) return 1
  return Math.max(1, ...quota.value.history.map((jour) => jour.utilisation))
})

function jourCourt(date) {
  return lireDate(date).toLocaleDateString('fr-FR', { day: 'numeric', month: 'short' })
}

async function seDeconnecter() {
  await deconnecter()
  router.push('/connexion')
}
</script>

<template>
  <div class="app-container">
    <BarreLaterale />

    <main class="main-content">
      <header class="topbar">
        <Marque />
        <div class="topbar-actions">
          <button class="btn-ghost" @click="seDeconnecter">
            <img src="/icons/stop.svg" alt="" /> Se déconnecter
          </button>
        </div>
      </header>

      <div v-if="utilisateur" class="page-container">
        <header>
          <div class="text-eyebrow">Mon profil</div>
          <h1 class="title-large">{{ utilisateur.name }} {{ utilisateur.surname }}</h1>
          <div class="meta-info">
            <span class="font-mono">{{ utilisateur.username }}</span>
            <span class="meta-dot"></span>
            <span>{{ utilisateur.email }}</span>
            <template v-if="estAdmin">
              <span class="meta-dot"></span>
              <span class="badge">Administrateur</span>
            </template>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <p v-if="erreur" class="erreur-message" style="margin-bottom: 24px;">{{ erreur }}</p>

        <template v-if="quota">
          <!-- Quota de la période en cours -->
          <section class="card">
            <h2 class="section-titre">Quota de recherches</h2>
            <div class="jauge-chiffres">
              <span class="jauge-valeur">{{ quota.utilisation }}</span>
              <span>sur {{ quota.limit }} recherches</span>
            </div>
            <div class="jauge">
              <div class="jauge-barre" :class="{ pleine: pourcentage >= 100 }" :style="{ width: pourcentage + '%' }"></div>
            </div>
            <p class="section-aide">Remise à zéro le {{ formaterDate(quota.reset_date) }}.</p>
          </section>

          <!-- Historique de consommation par jour -->
          <section class="card">
            <h2 class="section-titre">Historique de consommation</h2>
            <p v-if="!quota.history.length" class="section-aide">Aucune recherche enregistrée pour l'instant.</p>
            <div v-else class="histogramme">
              <div v-for="jour in quota.history" :key="jour.date" class="histogramme-ligne">
                <span class="histogramme-jour">{{ jourCourt(jour.date) }}</span>
                <div class="histogramme-piste">
                  <div class="histogramme-barre" :style="{ width: (jour.utilisation / maximumJournalier) * 100 + '%' }"></div>
                </div>
                <span class="histogramme-valeur font-mono">{{ jour.utilisation }}</span>
              </div>
            </div>
          </section>
        </template>
      </div>
    </main>
  </div>
</template>
