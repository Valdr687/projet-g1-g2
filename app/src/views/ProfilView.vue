<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { utilisateur, estAdmin } from '../etat.js'
import { lireQuota, deconnecter, changerMotDePasse, formaterDate, lireDate } from '../api.js'

const router = useRouter()

// Quota de l'utilisateur : { limit, utilisation, reset_date, history: [{ date, utilisation }] }
const quota = ref(null)
const erreur = ref('')

// Changement de mot de passe
const motDePasseActuel = ref('')
const nouveauMotDePasse = ref('')
const confirmationMotDePasse = ref('')
const erreurMotDePasse = ref('')
const succesMotDePasse = ref('')
const enCoursMotDePasse = ref(false)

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

async function mettreAJourMotDePasse() {
  erreurMotDePasse.value = ''
  succesMotDePasse.value = ''
  if (nouveauMotDePasse.value !== confirmationMotDePasse.value) {
    erreurMotDePasse.value = 'Les nouveaux mots de passe ne correspondent pas.'
    return
  }
  enCoursMotDePasse.value = true
  try {
    await changerMotDePasse(motDePasseActuel.value, nouveauMotDePasse.value)
    motDePasseActuel.value = ''
    nouveauMotDePasse.value = ''
    confirmationMotDePasse.value = ''
    succesMotDePasse.value = 'Mot de passe modifié. Vos autres sessions ont été déconnectées.'
  } catch (e) {
    erreurMotDePasse.value = e.message
  } finally {
    enCoursMotDePasse.value = false
  }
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

        <p v-if="erreur" role="alert" class="erreur-message" style="margin-bottom: 24px;">{{ erreur }}</p>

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

        <!-- Changement de mot de passe -->
        <section class="card">
          <h2 class="section-titre">Sécurité</h2>
          <p v-if="erreurMotDePasse" role="alert" class="erreur-message" style="margin-bottom: 16px;">{{ erreurMotDePasse }}</p>
          <p v-if="succesMotDePasse" role="status" class="message-info">{{ succesMotDePasse }}</p>
          <form @submit.prevent="mettreAJourMotDePasse">
            <div class="champ">
              <label for="mdp-actuel">Mot de passe actuel</label>
              <input id="mdp-actuel" v-model="motDePasseActuel" type="password" autocomplete="current-password" required />
            </div>
            <div class="champ-ligne">
              <div class="champ">
                <label for="mdp-nouveau">Nouveau mot de passe</label>
                <input id="mdp-nouveau" v-model="nouveauMotDePasse" type="password" autocomplete="new-password" aria-describedby="aide-mdp-nouveau" minlength="8" maxlength="128" required />
                <span id="aide-mdp-nouveau" class="champ-aide">8 caractères au minimum.</span>
              </div>
              <div class="champ">
                <label for="mdp-confirmation">Confirmer le nouveau mot de passe</label>
                <input id="mdp-confirmation" v-model="confirmationMotDePasse" type="password" autocomplete="new-password" minlength="8" maxlength="128" required />
              </div>
            </div>
            <button type="submit" class="btn-plein etroit" :disabled="enCoursMotDePasse">
              {{ enCoursMotDePasse ? 'Enregistrement...' : 'Changer le mot de passe' }}
            </button>
          </form>
        </section>
      </div>
    </main>
  </div>
</template>
