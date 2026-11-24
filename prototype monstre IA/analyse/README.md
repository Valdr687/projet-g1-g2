# Bloc 2 : Outils d'analyse et rendu

**Mission :** exécuter le SQL du LLM en sécurité, produire les graphiques, vérifier que chaque chiffre du texte existe dans les résultats, et rendre le PDF final avec un template Typst écrit à la main.

## Interface à respecter (`contrats.interfaces.Analyse`)

```python
def requete_sql(self, sql: str, dossier: Path) -> ResultatSQL           # écrit q<n>.parquet
def creer_graphique(self, spec: SpecGraphique, dossier: Path) -> str    # chemin du SVG
def verifier_chiffres(self, section: Section, resultats: dict[str, ResultatSQL]) -> list[Alerte]
def rendre_pdf(self, rapport: Rapport, dossier: Path) -> bytes
```

Le constructeur reçoit la `Base` du bloc 1 : `AnalyseReelle(base)`. En cas d'erreur exploitable par le LLM (colonne inconnue, requête interdite…), lever `ErreurOutil("message clair")`.

## Fichiers

- `factice.py` : `AnalyseFactice` (exécute le SQL sans garde-fous, SVG rectangle, PDF minimal).
- `reel.py` : `AnalyseReelle`, **à écrire**.
- `sql.py` (garde-fous : SELECT seul, LIMIT, délai, tables autorisées), `graphiques.py` (matplotlib), `verification.py`.
- `rendu/template.typ` (charte + une fonction par brique), `rendu/compiler.py` (`rendre_pdf` + `typst_libre` : 2 essais puis repli).
- `rendu/template_factice.typ` : le rendu minimal actuel.
- `tests_sql.yaml` : jeu de test question → résultat attendu.

## Définition de « fini »

- Le template rend **toutes** les briques de `contrats/exemples/rapport_exemple.json` (paragraphe, chiffre clé, graphique, tableau lu dans le Parquet, typst libre).
- Une brique `typst_libre` qui ne compile pas ne casse pas le PDF (repli).
- Les messages d'`ErreurOutil` permettent au LLM de corriger sa requête.
- `tests/test_contrats.py` passe avec `AnalyseReelle`.

## Premières tâches

1. `template.typ` à partir de `rapport_exemple.json` (on peut l'avancer sans attendre le bloc 1).
2. Garde-fous SQL + messages d'erreur clairs.
3. Graphiques barres / courbe / camembert ; la carte ensuite.
4. `verifier_chiffres` : extraire les nombres du texte et les chercher dans les résultats cités.
