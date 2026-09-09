<?php
// ============================================================
// FIXTURE — "Cabinet d'avocat à Lille"
//
// Une fixture (ou "jeu de données de test") contient des données
// pré-définies qui simulent exactement ce que le vrai pipeline
// RAG produirait. Elle permet de démontrer l'application sans
// avoir besoin des vraies API (LLM, Qdrant).
//
// Cette fixture est activée quand l'utilisateur tape "test".
// ============================================================

// --- Données pré-définies : les entreprises retournées par Qdrant ---
$FIXTURE_ENTREPRISES = [
    [
        'rang'        => '01',
        'pertinence'  => '0,94',
        'nom'         => 'Delsol Avocats',
        'siren'       => '418 256 391',
        'siret'       => '418 256 391 00057',
        'localisation'=> '27 rue de Roubaix, 59000 Lille',
        'description' => "Cabinet d'affaires indépendant fondé en 1998, présent à Lyon, Paris et Lille. "
                       . "Le bureau lillois (12 collaborateurs) accompagne PME et ETI sur les opérations "
                       . "de croissance externe, le contentieux des affaires et la fiscalité. "
                       . "Spécialités déclarées : M&A, restructurations, droit social, propriété intellectuelle.",
        'sources'     => [
            ['num' => 1, 'label' => 'Annuaire CNB',  'domaine' => 'cnb.fr'],
            ['num' => 2, 'label' => 'Fiche Pappers', 'domaine' => 'pappers.fr'],
            ['num' => 3, 'label' => 'INSEE Sirene',  'domaine' => 'sirene.insee.fr'],
            ['num' => 4, 'label' => 'Site officiel', 'domaine' => 'delsolavocats.com'],
        ],
    ],
    [
        'rang'        => '02',
        'pertinence'  => '0,91',
        'nom'         => 'Cabinet Verley & Associés',
        'siren'       => '504 871 220',
        'siret'       => '504 871 220 00018',
        'localisation'=> '105 boulevard de la Liberté, 59800 Lille',
        'description' => "Structure indépendante créée en 2008 par d'anciens associés du barreau de Lille, "
                       . "spécialisée en droit social et droit du travail (côté employeur et salarié). "
                       . "Effectif : 8 avocats et 3 juristes. Le cabinet intervient également en contentieux "
                       . "prud'homal et en accompagnement à la négociation collective.",
        'sources'     => [
            ['num' => 5, 'label' => 'Ordre Avocats Lille', 'domaine' => 'barreau-lille.fr'],
            ['num' => 6, 'label' => 'Fiche Pappers',       'domaine' => 'pappers.fr'],
            ['num' => 7, 'label' => 'Société.com',          'domaine' => 'societe.com'],
        ],
    ],
    [
        'rang'        => '03',
        'pertinence'  => '0,88',
        'nom'         => 'Fidal – Bureau de Lille',
        'siren'       => '335 480 980',
        'siret'       => '335 480 980 00412',
        'localisation'=> '11 avenue du Peuple Belge, 59800 Lille',
        'description' => "Bureau régional du premier cabinet d'avocats d'affaires français (+ de 1 300 avocats). "
                       . "L'équipe lilloise (25 avocats) couvre l'ensemble du droit des affaires : fiscal, social, "
                       . "immobilier, contentieux. Intervient aussi bien pour des grands groupes que pour des ETI "
                       . "et des collectivités territoriales.",
        'sources'     => [
            ['num' => 8,  'label' => 'Site Fidal',    'domaine' => 'fidal.com'],
            ['num' => 9,  'label' => 'Fiche Pappers', 'domaine' => 'pappers.fr'],
            ['num' => 10, 'label' => 'INSEE Sirene',  'domaine' => 'sirene.insee.fr'],
        ],
    ],
];

// --- Données pré-définies : la synthèse générée par le LLM ---
$FIXTURE_SYNTHESE = "3 cabinets d'avocats correspondent à votre requête sur la métropole lilloise. "
    . "Les structures recensées exercent principalement en droit des affaires, droit social et droit fiscal, "
    . "avec des effectifs allant de 8 à 25 collaborateurs. "
    . "Un cabinet appartient à un réseau national (Fidal) ; les deux autres sont des structures indépendantes locales. "
    . "Le périmètre est limité au département du Nord (59) — aucun cabinet hors zone n'a été retenu.";

// --- Template du prompt envoyé au LLM (étape 3 → étape 5) ---
$FIXTURE_PROMPT_RAG = <<<'PROMPT'
=== PROMPT ENVOYÉ AU LLM (vauban-rag-v1) ===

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
    {
      "siren": "418256391",
      "nom": "Delsol Avocats",
      "naf": "6910Z — Activités juridiques",
      "ville": "Lille (59)",
      "effectif": "10-19 salariés",
      "score_vectoriel": 0.94
    },
    {
      "siren": "504871220",
      "nom": "Cabinet Verley & Associés",
      "naf": "6910Z — Activités juridiques",
      "ville": "Lille (59)",
      "effectif": "6-9 salariés",
      "score_vectoriel": 0.91
    },
    {
      "siren": "335480980",
      "nom": "Fidal – Bureau de Lille",
      "naf": "6910Z — Activités juridiques",
      "ville": "Lille (59)",
      "effectif": "20-49 salariés",
      "score_vectoriel": 0.88
    }
  ]

INSTRUCTION :
  1. Rédige une synthèse en français (3-5 phrases) qui décrit l'ensemble des résultats.
  2. Retourne la liste ordonnée par score de pertinence décroissant.
  3. Pour chaque entreprise, génère une description factuelle de 2-3 phrases.
  4. Réponds uniquement en JSON valide avec la structure suivante :
     {
       "synthese": "...",
       "resultats": [ { "rang": 1, "siren": "...", "nom": "...", "description": "..." }, ... ]
     }

=== FIN DU PROMPT ===
PROMPT;


// ============================================================
// FONCTION PRINCIPALE — Exécuter la fixture pas à pas
// Chaque étape envoie un événement SSE et attend un délai
// pour simuler le temps de traitement réel.
// ============================================================
function executerFixture(): void
{
    global $FIXTURE_ENTREPRISES, $FIXTURE_SYNTHESE, $FIXTURE_PROMPT_RAG;

    // Étape 0 : connexion à la base de données (simulée)
    sleep(1); // 0.6s → arrondi à 1s (sleep() prend des entiers en PHP)
    envoyerEvenement('connexion', [
        'statut' => 'ok',
        'temps'  => '0.3 s',
    ]);

    // Étape 1 : le LLM analyse et reformule la requête utilisateur
    sleep(1);
    envoyerEvenement('etape', [
        'num'    => 1,
        'statut' => 'fait',
        'meta'   => '0.8 s',
    ]);

    // Étape 2 : pré-filtrage dans la base structurée (60 Go de données INSEE)
    sleep(1);
    envoyerEvenement('etape', [
        'num'    => 2,
        'statut' => 'fait',
        'meta'   => '1.0 s · 312 candidats',
    ]);

    // Étape 3 : recherche vectorielle dans Qdrant avec embeddings BGE-M3
    sleep(1);
    envoyerEvenement('etape', [
        'num'    => 3,
        'statut' => 'fait',
        'meta'   => '1.0 s · 3 résultats retenus',
    ]);

    // Après l'étape 3 : on envoie le prompt RAG au navigateur pour l'afficher
    envoyerEvenement('prompt_rag', [
        'contenu' => $FIXTURE_PROMPT_RAG,
    ]);

    // Étape 4 : re-ranking des résultats par un LLM "juge"
    sleep(1);
    envoyerEvenement('etape', [
        'num'    => 4,
        'statut' => 'fait',
        'meta'   => '0.8 s',
    ]);

    // Étape 5 : le LLM rédige la synthèse finale et vérifie les sources
    sleep(1);
    envoyerEvenement('etape', [
        'num'    => 5,
        'statut' => 'fait',
        'meta'   => '0.6 s',
    ]);

    // Dernier événement : on envoie le rapport complet au navigateur
    // Le frontend va le stocker et rediriger vers la page rapport.
    envoyerEvenement('rapport', [
        'synthese'    => $FIXTURE_SYNTHESE,
        'entreprises' => $FIXTURE_ENTREPRISES,
    ]);
}
