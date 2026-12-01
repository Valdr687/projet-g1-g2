<script setup>
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import Marque from '../components/Marque.vue'
import { instance } from '../etat.js'
import { connecter } from '../api.js'

const router = useRouter()
const route = useRoute()

const nomUtilisateur = ref('')
const motDePasse = ref('')
const erreur = ref('')
const enCours = ref(false)

async function seConnecter() {
  erreur.value = ''
  enCours.value = true
  try {
    await connecter(nomUtilisateur.value.trim(), motDePasse.value)
    // Retour à la page demandée avant la connexion, sinon à l'accueil
    const suite = typeof route.query.suite === 'string' && route.query.suite.startsWith('/') ? route.query.suite : '/'
    router.push(suite)
  } catch (e) {
    erreur.value = e.message
  } finally {
    enCours.value = false
  }
}
</script>

<template>
  <main class="auth-page">
    <section class="auth-carte">
      <Marque />
      <h1 class="auth-titre">Connexion</h1>
      <p v-if="instance.description" class="auth-description">{{ instance.description }}</p>

      <!-- Message affiché après une inscription réussie -->
      <p v-if="route.query.inscrit === 'attente'" role="status" class="message-info">
        Votre compte est créé. Il doit être validé par un administrateur avant votre première connexion.
      </p>

      <form @submit.prevent="seConnecter">
        <div class="champ">
          <label for="nom-utilisateur">Nom d'utilisateur</label>
          <input id="nom-utilisateur" v-model="nomUtilisateur" type="text" autocomplete="username" required />
        </div>
        <div class="champ">
          <label for="mot-de-passe">Mot de passe</label>
          <input id="mot-de-passe" v-model="motDePasse" type="password" autocomplete="current-password" required />
        </div>

        <p v-if="erreur" role="alert" class="erreur-message">{{ erreur }}</p>

        <button type="submit" class="btn-plein" :disabled="enCours">
          {{ enCours ? 'Connexion...' : 'Se connecter' }}
        </button>
      </form>

      <p class="auth-lien">
        Pas encore de compte ?
        <a href="#" @click.prevent="router.push('/inscription')">Créer un compte</a>
      </p>
    </section>
  </main>
</template>
