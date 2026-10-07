<?php
// ============================================================
// CONFIGURATION — Vauban AI Backend
// Ce fichier contient toutes les constantes de configuration.
// En production, remplacer les valeurs MODÈLE par les vraies.
// ============================================================

// --- Endpoints et clés API (modèles — à remplacer en production) ---
define('LLM_ENDPOINT',    'https://api.vauban.ai/v1/llm');
define('LLM_API_KEY',     'vbn_XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX');   // [MODÈLE]
define('QDRANT_ENDPOINT', 'https://api.vauban.ai/v1/qdrant');
define('QDRANT_API_KEY',  'qdrant_XXXXXXXXXXXXXXXXXXXXXXXXXX');       // [MODÈLE]

// --- Mot-clé qui active les données de démo (fixture) ---
define('FIXTURE_KEYWORD', 'avocats lille');

// ============================================================
// FONCTION HELPER — Envoyer un événement SSE au navigateur
// ============================================================
// SSE (Server-Sent Events) : format standard pour envoyer des
// données en temps réel du serveur vers le navigateur.
// Chaque événement ressemble à :
//   event: nom_evenement
//   data: {"cle": "valeur"}
//   (ligne vide pour terminer l'événement)
//
function envoyerEvenement(string $type, array $donnees): void
{
    echo "event: {$type}\n";
    echo "data: " . json_encode($donnees, JSON_UNESCAPED_UNICODE) . "\n\n";

    // ob_flush() vide le tampon PHP, flush() envoie au navigateur immédiatement
    // Sans ces deux appels, le navigateur attendrait la fin du script.
    ob_flush();
    flush();
}
