// ============================================================
// SERVEUR DE DÉVELOPPEMENT — Node.js
//
// Ce fichier sert uniquement pour le développement local
// quand Docker/PHP ne sont pas disponibles.
//
// Il reproduit exactement ce que le backend PHP ferait :
// - Reçoit GET /api/recherche.php?requete=test
// - Envoie un flux SSE avec les étapes du pipeline RAG
// - Envoie le rapport final en dernier événement
//
// En production : ce fichier est remplacé par PHP/Apache (Docker).
//
// Lancement : node dev-server.js   (depuis le dossier web/)
// ============================================================

const http = require('http')
const url  = require('url')

const PORT = 3000

// --- Données de la fixture "test" ---
// Identiques à ce qui est dans web/web/api/fixtures/cabinet-avocat-lille.php
const FIXTURE_ENTREPRISES = [
  {
    rang: '01', pertinence: '0,94',
    nom: 'Delsol Avocats',
    siren: '418 256 391', siret: '418 256 391 00057',
    localisation: '27 rue de Roubaix, 59000 Lille',
    description: "Cabinet d'affaires indépendant fondé en 1998, présent à Lyon, Paris et Lille. Le bureau lillois (12 collaborateurs) accompagne PME et ETI sur les opérations de croissance externe, le contentieux des affaires et la fiscalité. Spécialités déclarées : M&A, restructurations, droit social, propriété intellectuelle.",
    sources: [
      { num: 1, label: 'Annuaire CNB',  domaine: 'cnb.fr' },
      { num: 2, label: 'Fiche Pappers', domaine: 'pappers.fr' },
      { num: 3, label: 'INSEE Sirene',  domaine: 'sirene.insee.fr' },
      { num: 4, label: 'Site officiel', domaine: 'delsolavocats.com' },
    ],
  },
  {
    rang: '02', pertinence: '0,91',
    nom: 'Cabinet Verley & Associés',
    siren: '504 871 220', siret: '504 871 220 00018',
    localisation: '105 boulevard de la Liberté, 59800 Lille',
    description: "Structure indépendante créée en 2008 par d'anciens associés du barreau de Lille, spécialisée en droit social et droit du travail (côté employeur et salarié). Effectif : 8 avocats et 3 juristes. Le cabinet intervient également en contentieux prud'homal et en accompagnement à la négociation collective.",
    sources: [
      { num: 5, label: 'Ordre Avocats Lille', domaine: 'barreau-lille.fr' },
      { num: 6, label: 'Fiche Pappers',       domaine: 'pappers.fr' },
      { num: 7, label: 'Société.com',          domaine: 'societe.com' },
    ],
  },
  {
    rang: '03', pertinence: '0,88',
    nom: 'Fidal – Bureau de Lille',
    siren: '335 480 980', siret: '335 480 980 00412',
    localisation: '11 avenue du Peuple Belge, 59800 Lille',
    description: "Bureau régional du premier cabinet d'avocats d'affaires français (+ de 1 300 avocats). L'équipe lilloise (25 avocats) couvre l'ensemble du droit des affaires : fiscal, social, immobilier, contentieux. Intervient aussi bien pour des grands groupes que pour des ETI et des collectivités territoriales.",
    sources: [
      { num: 8,  label: 'Site Fidal',    domaine: 'fidal.com' },
      { num: 9,  label: 'Fiche Pappers', domaine: 'pappers.fr' },
      { num: 10, label: 'INSEE Sirene',  domaine: 'sirene.insee.fr' },
    ],
  },
]

const FIXTURE_SYNTHESE = "3 cabinets d'avocats correspondent à votre requête sur la métropole lilloise. Les structures recensées exercent principalement en droit des affaires, droit social et droit fiscal, avec des effectifs allant de 8 à 25 collaborateurs. Un cabinet appartient à un réseau national (Fidal) ; les deux autres sont des structures indépendantes locales. Le périmètre est limité au département du Nord (59) — aucun cabinet hors zone n'a été retenu."

const FIXTURE_PROMPT_RAG = `=== PROMPT ENVOYÉ AU LLM (vauban-rag-v1) ===

SYSTÈME :
  Tu es Vauban AI, un assistant spécialisé dans l'analyse d'entreprises françaises.
  Tu reçois des fiches d'entreprises issues d'une base de données officielle (INSEE, INPI)
  enrichies par une recherche vectorielle sémantique (Qdrant, BGE-M3).
  Ton rôle est de produire un rapport structuré, factuel et sourcé.
  Ne fabrique aucune information. Si une donnée est absente, indique-le.

REQUÊTE REFORMULÉE PAR LE LLM (étape 1) :
  "cabinet d'avocat à Lille, Nord (59), France — activité 6910Z"

RÉSULTATS QDRANT — 3 fiches récupérées sur 312 candidats (étape 3) :
  [
    { "siren": "418256391", "nom": "Delsol Avocats",           "naf": "6910Z", "ville": "Lille (59)", "score_vectoriel": 0.94 },
    { "siren": "504871220", "nom": "Cabinet Verley & Associés","naf": "6910Z", "ville": "Lille (59)", "score_vectoriel": 0.91 },
    { "siren": "335480980", "nom": "Fidal – Bureau de Lille",  "naf": "6910Z", "ville": "Lille (59)", "score_vectoriel": 0.88 }
  ]

INSTRUCTION :
  1. Rédige une synthèse en français (3-5 phrases) qui décrit l'ensemble des résultats.
  2. Retourne la liste ordonnée par score de pertinence décroissant.
  3. Pour chaque entreprise, génère une description factuelle de 2-3 phrases.
  4. Réponds uniquement en JSON valide.

=== FIN DU PROMPT ===`

// --- Fonction utilitaire : envoyer un événement SSE ---
function envoyerEvenement(res, type, donnees) {
  res.write(`event: ${type}\n`)
  res.write(`data: ${JSON.stringify(donnees)}\n\n`)
}

// --- Fonction utilitaire : attendre N millisecondes ---
function attendre(ms) {
  return new Promise(resolve => setTimeout(resolve, ms))
}

// --- Pipeline de la fixture (async pour pouvoir utiliser await) ---
async function executerFixture(res) {
  await attendre(1200)
  envoyerEvenement(res, 'connexion', { statut: 'ok', temps: '0.8 s' })

  await attendre(2000)
  envoyerEvenement(res, 'etape', { num: 1, statut: 'fait', meta: '1.8 s' })

  await attendre(2500)
  envoyerEvenement(res, 'etape', { num: 2, statut: 'fait', meta: '2.3 s · 312 candidats' })

  await attendre(2500)
  envoyerEvenement(res, 'etape', { num: 3, statut: 'fait', meta: '2.2 s · 3 résultats retenus' })
  envoyerEvenement(res, 'prompt_rag', { contenu: FIXTURE_PROMPT_RAG })

  await attendre(2000)
  envoyerEvenement(res, 'etape', { num: 4, statut: 'fait', meta: '1.9 s' })

  await attendre(1800)
  envoyerEvenement(res, 'etape', { num: 5, statut: 'fait', meta: '1.6 s' })

  envoyerEvenement(res, 'rapport', {
    synthese:    FIXTURE_SYNTHESE,
    entreprises: FIXTURE_ENTREPRISES,
  })

  res.end()
}

// --- Serveur HTTP ---
const serveur = http.createServer((req, res) => {
  const parsedUrl = url.parse(req.url, true)

  // Gérer uniquement /api/recherche.php
  if (parsedUrl.pathname !== '/api/recherche.php') {
    res.writeHead(404)
    res.end('Non trouvé')
    return
  }

  // Headers SSE
  res.writeHead(200, {
    'Content-Type':                'text/event-stream; charset=utf-8',
    'Cache-Control':               'no-cache',
    'Access-Control-Allow-Origin': '*',
    'Connection':                  'keep-alive',
  })

  const requete = (parsedUrl.query.requete || '').trim().toLowerCase()

  if (requete === 'avocats lille') {
    executerFixture(res)
  } else {
    envoyerEvenement(res, 'erreur', { message: 'Mode démo : tapez "avocats Lille" pour lancer une recherche exemple.' })
    res.end()
  }
})

serveur.listen(PORT, () => {
  console.log(`✓ Serveur de développement démarré sur http://localhost:${PORT}`)
  console.log(`  → API disponible : http://localhost:${PORT}/api/recherche.php?requete=test`)
  console.log(`  → Lancer Vite dans web/frontend/ : npm run dev`)
})
