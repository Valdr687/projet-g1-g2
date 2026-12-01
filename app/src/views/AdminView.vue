<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import BarreLaterale from '../components/BarreLaterale.vue'
import Marque from '../components/Marque.vue'
import { utilisateur, instance } from '../etat.js'
import {
  chargerInstance,
  listerUtilisateurs,
  validerUtilisateur,
  modifierUtilisateur,
  supprimerUtilisateur,
  ajouterAuGroupe,
  reinitialiserQuota,
  lirePlanQuota,
  modifierPlanQuota,
  modifierInstance,
} from '../api.js'

// Identifiant du groupe "admin" côté API
const GROUPE_ADMIN = 2

// Tous les utilisateurs (GET /account/users/)
const utilisateurs = ref([])

// Formulaire du plan de quota commun à tous les utilisateurs
const plan = reactive({ limite: 100, jours: 30 })

// Formulaire de la configuration de l'instance
const config = reactive({ nom: '', description: '', icone: '' })

// Messages affichés en haut de la page
const erreur = ref('')
const succes = ref('')

// Identifiant de l'utilisateur dont la suppression attend une confirmation
const suppressionAConfirmer = ref(null)

// Comptes qui attendent la validation d'un administrateur
const enAttente = computed(() => utilisateurs.value.filter((u) => !u.validated))

// Comptes déjà validés
const valides = computed(() => utilisateurs.value.filter((u) => u.validated))

onMounted(async () => {
  await executer(async () => {
    await chargerInstance()
    config.nom = instance.nom
    config.description = instance.description
    config.icone = instance.icone
    utilisateurs.value = await listerUtilisateurs()
    const planActuel = await lirePlanQuota()
    plan.limite = planActuel.limit
    plan.jours = planActuel.reset_days
  })
})

// Lance une action et affiche son résultat (message de succès ou d'erreur)
async function executer(action, messageSucces = '') {
  erreur.value = ''
  succes.value = ''
  try {
    await action()
    succes.value = messageSucces
  } catch (e) {
    erreur.value = e.message
  }
}

function estAdministrateur(compte) {
  return compte.groups.some((groupe) => groupe.id === GROUPE_ADMIN)
}

// Remplace un utilisateur de la liste par sa version à jour
function remplacer(compte) {
  utilisateurs.value = utilisateurs.value.map((u) => (u.id === compte.id ? compte : u))
}

function valider(compte) {
  return executer(async () => {
    remplacer(await validerUtilisateur(compte.id))
  }, 'Le compte de ' + compte.username + ' est validé.')
}

function basculerActivation(compte) {
  return executer(async () => {
    remplacer(await modifierUtilisateur(compte.id, { disabled: !compte.disabled }))
  }, compte.disabled ? 'Compte réactivé.' : 'Compte désactivé.')
}

function rendreAdministrateur(compte) {
  return executer(async () => {
    remplacer(await ajouterAuGroupe(compte.id, GROUPE_ADMIN))
  }, compte.username + ' est maintenant administrateur.')
}

function remettreQuotaAZero(compte) {
  return executer(async () => {
    await reinitialiserQuota(compte.id)
  }, 'Le quota de ' + compte.username + ' est remis à zéro.')
}

function supprimer(compte) {
  // Premier clic : demande de confirmation. Second clic : suppression.
  if (suppressionAConfirmer.value !== compte.id) {
    suppressionAConfirmer.value = compte.id
    return
  }
  suppressionAConfirmer.value = null
  return executer(async () => {
    await supprimerUtilisateur(compte.id)
    utilisateurs.value = utilisateurs.value.filter((u) => u.id !== compte.id)
  }, 'Le compte de ' + compte.username + ' est supprimé.')
}

function enregistrerPlan() {
  return executer(async () => {
    await modifierPlanQuota({ limit: plan.limite, reset_days: plan.jours })
  }, 'Le plan de quota est enregistré.')
}

function enregistrerConfig() {
  return executer(async () => {
    await modifierInstance({ name: config.nom, description: config.description, icon: config.icone })
  }, 'La configuration est enregistrée.')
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

      <div class="page-container">
        <header>
          <div class="text-eyebrow">Administration</div>
          <h1 class="title-large">Gestion de l'instance</h1>
          <div class="meta-info">
            <span class="font-mono">{{ utilisateurs.length }} utilisateur{{ utilisateurs.length > 1 ? 's' : '' }}</span>
            <span class="meta-dot"></span>
            <span>{{ enAttente.length }} en attente de validation</span>
          </div>
        </header>

        <hr style="border: none; border-top: 1px solid var(--border-1); margin: 32px 0;" />

        <p v-if="erreur" role="alert" class="erreur-message" style="margin-bottom: 24px;">{{ erreur }}</p>
        <p v-if="succes" role="status" class="message-info">{{ succes }}</p>

        <!-- Comptes en attente de validation -->
        <section v-if="enAttente.length" class="card">
          <h2 class="section-titre">Comptes en attente de validation</h2>
          <div v-for="compte in enAttente" :key="compte.id" class="ligne-compte">
            <div class="ligne-compte-identite">
              <div class="ligne-compte-nom">{{ compte.name }} {{ compte.surname }}</div>
              <div class="ligne-compte-detail">{{ compte.username }} · {{ compte.email }}</div>
            </div>
            <div class="ligne-compte-actions">
              <button class="btn-action" @click="valider(compte)">Valider</button>
              <button class="btn-action danger" @click="supprimer(compte)" @blur="suppressionAConfirmer = null">
                {{ suppressionAConfirmer === compte.id ? 'Confirmer' : 'Refuser' }}
              </button>
            </div>
          </div>
        </section>

        <!-- Utilisateurs -->
        <section class="card">
          <h2 class="section-titre">Utilisateurs</h2>
          <div v-for="compte in valides" :key="compte.id" class="ligne-compte">
            <div class="ligne-compte-identite">
              <div class="ligne-compte-nom">
                {{ compte.name }} {{ compte.surname }}
                <span v-if="estAdministrateur(compte)" class="badge">Administrateur</span>
                <span v-if="compte.disabled" class="badge gris">Désactivé</span>
              </div>
              <div class="ligne-compte-detail">{{ compte.username }} · {{ compte.email }}</div>
            </div>
            <div class="ligne-compte-actions">
              <button class="btn-action" @click="remettreQuotaAZero(compte)">Remettre le quota à zéro</button>
              <button v-if="!estAdministrateur(compte)" class="btn-action" @click="rendreAdministrateur(compte)">Rendre administrateur</button>
              <!-- On ne peut ni se désactiver ni se supprimer soi-même -->
              <template v-if="utilisateur && compte.id !== utilisateur.id">
                <button class="btn-action" @click="basculerActivation(compte)">
                  {{ compte.disabled ? 'Réactiver' : 'Désactiver' }}
                </button>
                <button class="btn-action danger" @click="supprimer(compte)" @blur="suppressionAConfirmer = null">
                  {{ suppressionAConfirmer === compte.id ? 'Confirmer' : 'Supprimer' }}
                </button>
              </template>
            </div>
          </div>
        </section>

        <!-- Plan de quota -->
        <section class="card">
          <h2 class="section-titre">Plan de quota</h2>
          <p class="section-aide">
            Le plan est commun à tous les utilisateurs. La nouvelle limite s'applique tout de suite,
            la nouvelle durée à partir de la prochaine remise à zéro de chacun.
          </p>
          <form @submit.prevent="enregistrerPlan">
            <div class="champ-ligne">
              <div class="champ">
                <label for="plan-limite">Recherches par période</label>
                <input id="plan-limite" v-model.number="plan.limite" type="number" min="1" required />
              </div>
              <div class="champ">
                <label for="plan-jours">Durée d'une période (jours)</label>
                <input id="plan-jours" v-model.number="plan.jours" type="number" min="1" required />
              </div>
            </div>
            <button type="submit" class="btn-plein etroit">Enregistrer le plan</button>
          </form>
        </section>

        <!-- Configuration de l'instance -->
        <section class="card">
          <h2 class="section-titre">Configuration de l'instance</h2>
          <form @submit.prevent="enregistrerConfig">
            <div class="champ">
              <label for="config-nom">Nom</label>
              <input id="config-nom" v-model="config.nom" type="text" maxlength="100" required />
            </div>
            <div class="champ">
              <label for="config-description">Description</label>
              <input id="config-description" v-model="config.description" type="text" maxlength="500" />
            </div>
            <div class="champ">
              <label for="config-icone">Icône (chemin ou adresse)</label>
              <input id="config-icone" v-model="config.icone" type="text" maxlength="255" />
            </div>
            <button type="submit" class="btn-plein etroit">Enregistrer la configuration</button>
          </form>
        </section>
      </div>
    </main>
  </div>
</template>
