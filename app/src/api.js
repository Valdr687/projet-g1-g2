// Client de l'API Vauban AI (backend FastAPI, dossier api/).
//
// Ce fichier regroupe tous les appels réseau du frontend :
// - il conserve les jetons de connexion dans le navigateur ;
// - il ajoute l'en-tête Authorization à chaque appel ;
// - il renouvelle le jeton d'accès quand il a expiré ;
// - il lit le flux SSE de la recherche.
//
// Les routes sont décrites dans docs/Routes.md.

import { utilisateur, instance } from './etat.js'

// Adresse de l'API. Par défaut "/api", que le proxy Vite redirige
// vers http://localhost:8000 (voir vite.config.js).
const URL_API = import.meta.env.VITE_API_URL || '/api'

// Clé sous laquelle les jetons sont conservés dans le navigateur
const CLE_JETONS = 'vauban_jetons'

// Traduction des messages d'erreur renvoyés par l'API
const MESSAGES = {
  'Incorrect username or password': "Nom d'utilisateur ou mot de passe incorrect.",
  'Username or email already exists': "Ce nom d'utilisateur ou cet email est déjà utilisé.",
  'Account pending validation': "Votre compte attend la validation d'un administrateur.",
  'Inactive user': 'Ce compte est désactivé.',
  'Admin access required': 'Cette action est réservée aux administrateurs.',
  'Conversation not found': 'Cette recherche est introuvable.',
  'User not found': 'Utilisateur introuvable.',
  'Cannot delete your own account': 'Vous ne pouvez pas supprimer votre propre compte.',
  'Cannot disable your own account': 'Vous ne pouvez pas désactiver votre propre compte.',
  'Current password is incorrect': 'Le mot de passe actuel est incorrect.',
  'File too large': 'Le fichier est trop volumineux (20 Mo maximum).',
  'Invalid filename': 'Nom de fichier invalide.',
  'Search engine is not connected yet': "Le moteur de recherche n'est pas encore connecté.",
}

// Erreur renvoyée par l'API : `statut` est le code HTTP, `message` est en français
export class ErreurApi extends Error {
  constructor(statut, message) {
    super(message)
    this.name = 'ErreurApi'
    this.statut = statut
  }
}

// ============================================================
// Jetons
// ============================================================

function lireJetons() {
  try {
    return JSON.parse(localStorage.getItem(CLE_JETONS))
  } catch {
    return null
  }
}

function enregistrerJetons(jetons) {
  localStorage.setItem(CLE_JETONS, JSON.stringify({
    acces: jetons.access_token,
    rafraichissement: jetons.refresh_token,
  }))
}

// Vrai si des jetons sont conservés (l'utilisateur s'est connecté)
export function estConnecte() {
  return lireJetons() !== null
}

// Oublie la session côté navigateur
function oublierSession() {
  localStorage.removeItem(CLE_JETONS)
  utilisateur.value = null
}

// Fonction appelée quand la session a expiré et ne peut pas être renouvelée.
// Le routeur y branche la redirection vers la page de connexion.
let surSessionExpiree = () => {}

export function definirSurSessionExpiree(fonction) {
  surSessionExpiree = fonction
}

// Renouvellement du jeton d'accès. L'API remplace le jeton de rafraîchissement
// à chaque renouvellement : si plusieurs appels échouent en même temps,
// ils doivent donc partager un seul renouvellement.
let renouvellementEnCours = null

function renouvelerJetons() {
  if (!renouvellementEnCours) {
    renouvellementEnCours = (async () => {
      const jetons = lireJetons()
      if (!jetons) return false
      const reponse = await fetch(URL_API + '/account/token/refresh', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: jetons.rafraichissement }),
      })
      if (!reponse.ok) return false
      enregistrerJetons(await reponse.json())
      return true
    })()
      .catch(() => false)
      .finally(() => { renouvellementEnCours = null })
  }
  return renouvellementEnCours
}

// ============================================================
// Appels génériques
// ============================================================

// Construit le message d'erreur en français à partir de la réponse de l'API
async function lireErreur(reponse) {
  let detail = null
  try {
    detail = (await reponse.json()).detail
  } catch {
    // Réponse sans JSON : on garde le message par défaut
  }

  if (typeof detail === 'string') {
    if (MESSAGES[detail]) return MESSAGES[detail]
    if (detail.startsWith('Quota exceeded')) {
      const date = detail.split(' ').pop()
      return 'Votre quota de recherches est épuisé. Il sera remis à zéro le ' + formaterDate(date) + '.'
    }
  }
  if (reponse.status === 422) return 'Certains champs sont invalides.'
  if (reponse.status === 429) return 'Trop de tentatives. Réessayez dans une minute.'
  if (reponse.status >= 500) return "L'API a rencontré une erreur. Réessayez plus tard."
  return typeof detail === 'string' ? detail : 'La requête a échoué (code ' + reponse.status + ').'
}

// Envoie une requête à l'API et renvoie la réponse brute.
// options : { methode, corps (objet envoyé en JSON), formulaire (objet envoyé
// en formulaire), fichier (FormData), authentifie (true par défaut), signal }
async function envoyer(chemin, options = {}) {
  const { methode = 'GET', corps, formulaire, fichier, authentifie = true, signal } = options

  const construire = () => {
    const entetes = {}
    let contenu
    if (fichier !== undefined) {
      contenu = fichier
    } else if (corps !== undefined) {
      entetes['Content-Type'] = 'application/json'
      contenu = JSON.stringify(corps)
    } else if (formulaire !== undefined) {
      contenu = new URLSearchParams(formulaire)
    }
    if (authentifie) {
      const jetons = lireJetons()
      if (jetons) entetes['Authorization'] = 'Bearer ' + jetons.acces
    }
    return { method: methode, headers: entetes, body: contenu, signal }
  }

  let reponse
  try {
    reponse = await fetch(URL_API + chemin, construire())
    // Jeton d'accès expiré : on le renouvelle une fois puis on rejoue l'appel
    if (reponse.status === 401 && authentifie) {
      if (await renouvelerJetons()) {
        reponse = await fetch(URL_API + chemin, construire())
      } else {
        oublierSession()
        surSessionExpiree()
        throw new ErreurApi(401, 'Votre session a expiré. Reconnectez-vous.')
      }
    }
  } catch (erreur) {
    if (erreur instanceof ErreurApi || erreur.name === 'AbortError') throw erreur
    throw new ErreurApi(0, "Impossible de joindre l'API. Vérifiez qu'elle est lancée.")
  }

  if (!reponse.ok) throw new ErreurApi(reponse.status, await lireErreur(reponse))
  return reponse
}

// Envoie une requête à l'API et renvoie le JSON de la réponse
async function appeler(chemin, options) {
  const reponse = await envoyer(chemin, options)
  return reponse.json()
}

// ============================================================
// Compte
// ============================================================

// Crée un compte. Renvoie le profil créé (validated vaut false si le compte
// doit encore être validé par un administrateur).
export function inscrire(compte) {
  return appeler('/account/users/create', { methode: 'POST', corps: compte, authentifie: false })
}

// Connecte l'utilisateur puis charge son profil
export async function connecter(nomUtilisateur, motDePasse) {
  // /account/login attend un formulaire, pas du JSON
  const jetons = await appeler('/account/login', {
    methode: 'POST',
    formulaire: { username: nomUtilisateur, password: motDePasse },
    authentifie: false,
  })
  enregistrerJetons(jetons)
  try {
    await chargerProfil()
  } catch (erreur) {
    oublierSession()
    throw erreur
  }
}

// Déconnecte l'utilisateur (révoque le jeton de rafraîchissement côté API)
export async function deconnecter() {
  const jetons = lireJetons()
  try {
    if (jetons) {
      await envoyer('/account/logout', {
        methode: 'POST',
        corps: { refresh_token: jetons.rafraichissement },
      })
    }
  } catch {
    // Même si l'API ne répond pas, on oublie la session côté navigateur
  }
  oublierSession()
}

// Charge le profil de l'utilisateur connecté dans l'état partagé
export async function chargerProfil() {
  utilisateur.value = await appeler('/account/users/me')
  return utilisateur.value
}

export function lireQuota() {
  return appeler('/account/quota')
}

export function changerMotDePasse(motDePasseActuel, nouveauMotDePasse) {
  return appeler('/account/change-password', {
    methode: 'POST',
    corps: {
      current_password: motDePasseActuel,
      new_password: nouveauMotDePasse,
    },
  })
}

// ============================================================
// Documents
// ============================================================

export function televerserDocument(fichier) {
  const formulaire = new FormData()
  formulaire.append('file', fichier)
  return appeler('/documents/upload', { methode: 'POST', fichier: formulaire })
}

export function supprimerDocument(id) {
  return appeler('/documents/' + id, { methode: 'DELETE' })
}

// ============================================================
// Instance
// ============================================================

// Charge le nom, la description et l'icône de l'instance dans l'état partagé
export async function chargerInstance() {
  const config = await appeler('/config', { authentifie: false })
  instance.nom = config.name
  instance.description = config.description
  instance.icone = config.icon
}

// ============================================================
// Conversations et recherche
// ============================================================

export function listerConversations() {
  return appeler('/conversations/')
}

export function creerConversation() {
  return appeler('/conversations/', { methode: 'POST', corps: {} })
}

export function lireConversation(id) {
  return appeler('/conversations/' + id)
}

export function supprimerConversation(id) {
  return appeler('/conversations/' + id, { methode: 'DELETE' })
}

// Envoie une question dans une conversation et suit la recherche en temps réel.
// `gestionnaires` associe un nom d'événement SSE (connexion, etape, prompt_rag,
// rapport, erreur) à la fonction qui reçoit ses données.
// La promesse se termine quand le flux est fini.
export async function suivreRecherche(conversationId, contenu, gestionnaires, signal, piecesJointesIds = []) {
  const reponse = await envoyer('/conversations/' + conversationId + '/messages/stream', {
    methode: 'POST',
    corps: { content: contenu, attachments_ids: piecesJointesIds },
    signal,
  })

  // Un événement SSE est un bloc de lignes terminé par une ligne vide :
  //   event: nom
  //   data: {"cle": "valeur"}
  const lecteur = reponse.body.getReader()
  const decodeur = new TextDecoder()
  let tampon = ''

  const traiterBloc = (bloc) => {
    let nom = 'message'
    let donnees = ''
    for (const ligne of bloc.split('\n')) {
      if (ligne.startsWith('event: ')) nom = ligne.slice(7)
      if (ligne.startsWith('data: ')) donnees += ligne.slice(6)
    }
    if (donnees && gestionnaires[nom]) gestionnaires[nom](JSON.parse(donnees))
  }

  while (true) {
    const { done: termine, value: morceau } = await lecteur.read()
    tampon += (termine ? decodeur.decode() : decodeur.decode(morceau, { stream: true })).replace(/\r\n/g, '\n')

    const blocs = tampon.split('\n\n')
    tampon = blocs.pop() // le dernier bloc est peut-être incomplet
    for (const bloc of blocs) traiterBloc(bloc)
    if (termine) {
      if (tampon.trim()) traiterBloc(tampon)
      break
    }
  }
}

// ============================================================
// Administration
// ============================================================

export function listerUtilisateurs() {
  return appeler('/account/users/?limit=100')
}

export function validerUtilisateur(id) {
  return appeler('/account/users/' + id + '/validate', { methode: 'POST' })
}

export function modifierUtilisateur(id, changements) {
  return appeler('/account/users/' + id, { methode: 'PATCH', corps: changements })
}

export function supprimerUtilisateur(id) {
  return appeler('/account/users/' + id, { methode: 'DELETE' })
}

export function ajouterAuGroupe(id, groupeId) {
  return appeler('/account/users/' + id + '/groups/' + groupeId, { methode: 'POST' })
}

export function reinitialiserQuota(id) {
  return appeler('/account/users/' + id + '/quota/reset', { methode: 'POST' })
}

export function lirePlanQuota() {
  return appeler('/admin/quotas')
}

export function modifierPlanQuota(plan) {
  return appeler('/admin/quotas', { methode: 'PATCH', corps: plan })
}

export async function modifierInstance(config) {
  const resultat = await appeler('/admin/config', { methode: 'PATCH', corps: config })
  instance.nom = resultat.name
  instance.description = resultat.description
  instance.icone = resultat.icon
  return resultat
}

// ============================================================
// Dates
// ============================================================

// L'API renvoie des dates en UTC sans fuseau ("2026-10-07T14:03:00").
// On ajoute le "Z" pour que le navigateur les convertisse en heure locale.
export function lireDate(texte) {
  return new Date(texte.includes('T') ? texte + 'Z' : texte + 'T00:00:00')
}

// "7 octobre 2026"
export function formaterDate(texte) {
  return lireDate(texte).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' })
}

// "14:03"
export function formaterHeure(texte) {
  return lireDate(texte).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' })
}
