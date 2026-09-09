<?php
// ============================================================
// RECHERCHE — Point d'entrée de l'API Vauban AI
//
// Ce fichier reçoit la requête de l'utilisateur et ouvre
// un flux SSE (Server-Sent Events) vers le navigateur.
// Le navigateur reste connecté et reçoit les étapes du
// pipeline RAG en temps réel, une par une.
//
// Appel : GET /api/recherche.php?requete=test
// ============================================================

require_once __DIR__ . '/config.php';

// --- 1. En-têtes HTTP obligatoires pour SSE ---
// Ces en-têtes indiquent au navigateur que c'est un flux SSE
// et non une simple réponse HTTP classique.
header('Content-Type: text/event-stream; charset=utf-8');
header('Cache-Control: no-cache');
header('X-Accel-Buffering: no'); // Désactive la mise en tampon Nginx si présent
header('Access-Control-Allow-Origin: *'); // Autorise le navigateur sur un port différent

// --- 2. Désactiver le tampon de sortie PHP ---
// Par défaut PHP accumule la sortie avant de l'envoyer.
// On le désactive pour que chaque événement parte immédiatement.
if (ob_get_level()) {
    ob_end_clean();
}
ob_implicit_flush(true);

// --- 3. Lire la requête de l'utilisateur ---
$requete = isset($_GET['requete']) ? trim($_GET['requete']) : '';

// --- 4. Aiguillage : fixture "test" ou erreur ---
if (strtolower($requete) === FIXTURE_KEYWORD) {
    // L'utilisateur a tapé "test" → on charge et on exécute la fixture
    require_once __DIR__ . '/fixtures/cabinet-avocat-lille.php';
    executerFixture();
} else {
    // Toute autre requête renvoie une erreur (mode démo uniquement)
    envoyerEvenement('erreur', [
        'message' => 'Mode démo : seul le mot "test" est accepté.'
    ]);
}
