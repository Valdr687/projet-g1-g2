// Fichier d'état partagé entre les pages.
// On stocke ici les données qui doivent être accessibles
// depuis plusieurs vues (accueil, chargement, rapport, profil...).

import { ref, computed, reactive } from 'vue'

// La requête tapée par l'utilisateur
export const requete = ref('')

// Pièces jointes téléversées pour la prochaine recherche : [{ id, name, size }]
export const piecesJointes = ref([])

// Le rapport final reçu du backend via SSE.
// Contient : { synthese: "...", entreprises: [...], conversation_id: "..." }
// null tant que le backend n'a pas encore répondu.
export const rapport = ref(null)

// Entreprises sauvegardées en favoris (conservées dans le navigateur)
const CLE_FAVORIS = 'vauban_favoris'

function chargerFavoris() {
  try {
    const brut = JSON.parse(localStorage.getItem(CLE_FAVORIS))
    return Array.isArray(brut) ? brut : []
  } catch {
    return []
  }
}

export const favoris = ref(chargerFavoris())

function enregistrerFavoris() {
  localStorage.setItem(CLE_FAVORIS, JSON.stringify(favoris.value))
}

export function estFavori(siren) {
  return favoris.value.some((entreprise) => entreprise.siren === siren)
}

export function basculerFavori(entreprise) {
  if (estFavori(entreprise.siren)) {
    favoris.value = favoris.value.filter((item) => item.siren !== entreprise.siren)
  } else {
    favoris.value = [entreprise, ...favoris.value]
  }
  enregistrerFavoris()
}

export function viderFavoris() {
  favoris.value = []
  enregistrerFavoris()
}

// Le profil de l'utilisateur connecté (réponse de GET /account/users/me).
// null tant que personne n'est connecté ou que le profil n'est pas chargé.
export const utilisateur = ref(null)

// Identifiant du groupe "admin" côté API
const GROUPE_ADMIN = 2

// Vrai si l'utilisateur connecté appartient au groupe admin
export const estAdmin = computed(() => {
  if (!utilisateur.value) return false
  return utilisateur.value.groups.some((groupe) => groupe.id === GROUPE_ADMIN)
})

// Nom, description et icône de l'instance (réponse de GET /config).
// Les valeurs ci-dessous servent tant que l'API n'a pas répondu.
export const instance = reactive({
  nom: 'Vauban AI',
  description: '',
  icone: '',
})
