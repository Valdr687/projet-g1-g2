# Vauban AI — Frontend

Maquettes haute fidélité du front-end de **Vauban AI**, moteur de recherche
hybride d'entreprises (RAG, zero hallucination). Thème sombre, interface en
français, conçue pour desktop (1440 px).

## Structure

```
home/
  index.html      → Page d'accueil (saisie de la requête en langage naturel)
  loading.html    → État de chargement (étapes du pipeline RAG)
  report.html     → Rapport de résultats (fiches entreprises + sources)
  history.html    → Historique des recherches passées
  styles.css      → Feuille de style partagée (design system)
screenshots/      → Captures d'écran des 4 pages
```

## Démarrer en local

Aucune dépendance, aucun build. Ouvrir directement :

```bash
# Option 1 — ouvrir dans le navigateur
open home/index.html

# Option 2 — petit serveur local (recommandé pour les liens relatifs)
cd home && python3 -m http.server 8000
# puis http://localhost:8000
```

## Navigation entre les pages

- `index.html` → soumission du formulaire → `loading.html#go`
- `loading.html#go` → redirection automatique au bout de ~4 s → `report.html`
- Sidebar : icône horloge → `history.html`
- Cliquer sur n'importe quelle ligne de l'historique → `report.html`

## Design system (résumé)

- **Couleur de fond** : noir profond (`#07080a`), surfaces en `#0d0f12` / `#14171c`
- **Accent** : bleu froid sobre (`oklch(0.78 0.10 245)`), utilisé avec parcimonie
- **Typographie** :
  - *Instrument Serif* (italique) → titres principaux, noms d'entreprises
  - *Geist* → tout le texte de l'interface
  - *Geist Mono* → SIREN, durées, labels techniques
- **Variables CSS** : toutes regroupées dans `:root` (haut de `styles.css`).
  Modifier une variable suffit à reskinner toute l'app.

## Sections couvertes du WBS

- **W 3.1.2** — UI/UX desktop (Q&A simple, citations, streaming visuel)
- **W 3.1.3** — Affichage des sources sous chaque fiche entreprise
- **W 3.1.4** — État de chargement / streaming des étapes RAG

## À venir (non couvert dans cette itération)

- Page mobile dédiée
- Page Favoris / recherches sauvegardées
- Page Paramètres + authentification OIDC
- État vide / fallback « Je ne sais pas »
- Variations alternatives du layout du rapport (table, split-view)

## Crédits

Maquettes générées avec Claude (Sonnet 4.5), itérées à partir du WBS du projet
et des choix de design validés.
