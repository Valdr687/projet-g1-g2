<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import Marque from '../components/Marque.vue'
import { inscrire, connecter } from '../api.js'

const router = useRouter()

const prenom = ref('')
const nom = ref('')
const nomUtilisateur = ref('')
const email = ref('')
const motDePasse = ref('')
const erreur = ref('')
const enCours = ref(false)

async function creerCompte() {
  erreur.value = ''
  enCours.value = true
  try {
    const compte = await inscrire({
      name: prenom.value.trim(),
      surname: nom.value.trim(),
      username: nomUtilisateur.value.trim(),
      email: email.value.trim(),
      password: motDePasse.value,
    })

    if (compte.validated) {
      // Compte utilisable tout de suite : on connecte l'utilisateur
      await connecter(compte.username, motDePasse.value)
      router.push('/')
    } else {
      // Compte en attente de validation par un administrateur
      router.push({ path: '/connexion', query: { inscrit: 'attente' } })
    }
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
      <h1 class="auth-titre">Créer un compte</h1>

      <form @submit.prevent="creerCompte">
        <div class="champ-ligne">
          <div class="champ">
            <label for="prenom">Prénom</label>
            <input id="prenom" v-model="prenom" type="text" autocomplete="given-name" maxlength="100" required />
          </div>
          <div class="champ">
            <label for="nom">Nom</label>
            <input id="nom" v-model="nom" type="text" autocomplete="family-name" maxlength="100" required />
          </div>
        </div>
        <div class="champ">
          <label for="nom-utilisateur">Nom d'utilisateur</label>
          <input id="nom-utilisateur" v-model="nomUtilisateur" type="text" autocomplete="username" aria-describedby="aide-username" minlength="3" maxlength="32" required />
          <span id="aide-username" class="champ-aide">Entre 3 et 32 caractères. Il sert à vous connecter.</span>
        </div>
        <div class="champ">
          <label for="email">Email</label>
          <input id="email" v-model="email" type="email" autocomplete="email" required />
        </div>
        <div class="champ">
          <label for="mot-de-passe">Mot de passe</label>
          <input id="mot-de-passe" v-model="motDePasse" type="password" autocomplete="new-password" aria-describedby="aide-mdp" minlength="8" maxlength="128" required />
          <span id="aide-mdp" class="champ-aide">8 caractères au minimum.</span>
        </div>

        <p v-if="erreur" role="alert" class="erreur-message">{{ erreur }}</p>

        <button type="submit" class="btn-plein" :disabled="enCours">
          {{ enCours ? 'Création...' : 'Créer mon compte' }}
        </button>
      </form>

      <p class="auth-lien">
        Déjà un compte ?
        <a href="#" @click.prevent="router.push('/connexion')">Se connecter</a>
      </p>
    </section>
  </main>
</template>
