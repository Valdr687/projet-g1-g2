// Fichier d'état partagé entre les pages.
// On stocke ici les données qui doivent être accessibles
// depuis plusieurs vues (accueil, chargement, rapport).

import { ref } from 'vue'

// La requête tapée par l'utilisateur (ex: "test")
export const requete = ref('')

// Le rapport final reçu du backend via SSE.
// Contient : { synthese: "...", entreprises: [...] }
// null tant que le backend n'a pas encore répondu.
export const rapport = ref(null)
