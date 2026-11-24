# Décisions

Une ligne par décision importante : date, décision, raison.

| Date | Décision | Raison |
|---|---|---|
| 2026-11-24 | Décisions figées du SOCLE §2 (identifiants `q*`/`x*`, `travail/<id>/`, blocs synchrones, `ErreurOutil`, une `Section` à la fois, DuckDB préchargée…) | Socle initial |
| 2026-11-24 | **À valider en réunion** : `Redaction.generer` reçoit un paramètre optionnel `progression(etape)` | Permet à l'API d'afficher l'étape en cours (`cadrage`, `plan`…) sans changer le type renvoyé |
| 2026-11-24 | **À valider** : `assemblage.construire()` renvoie aussi `"config"`, et accepte un chemin ou un `dict` | L'API a besoin de `dossier_travail` ; les tests passent une config en mémoire |
| 2026-11-24 | File de jobs en mémoire (1 thread) au lieu d'arq + redis pour le socle | Plus simple ; une génération à la fois sur le GPU. arq reste possible ensuite |
| 2026-11-24 | `Graphique.fichier` contient le **nom** du fichier (ex. `graphique_1.svg`), relatif à `travail/<rapport_id>/` | Servi tel quel par `GET /rapports/{id}/fichiers/{nom}` |
| 2026-11-24 | Projet uv « non empaqueté » (`package = false`), imports depuis la racine | Les 5 paquets vivent côte à côte sans configuration de build |
