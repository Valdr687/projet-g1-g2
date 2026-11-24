# Bloc 4 : Agent, API et assemblage

**Mission :** orchestrer le LLM local à travers les étapes fixes (cadrage, plan, requêtes, rédaction, vérification, révision), exposer l'API au front, et assembler les blocs.

## Interface à respecter (`contrats.interfaces.Redaction`)

```python
def generer(self, demande, pdfs=None, progression=None) -> Rapport
def reviser_section(self, rapport, section_id, commentaire) -> Section
```

## Fichiers

- `llm.py` : `ClientLLM` (Ollama, API compatible OpenAI, sortie JSON contrainte par schéma) et `ClientLLMFactice` (réponses scriptées par étape).
- `workflow.py` : `Agent`, squelette **naïf** mais complet des étapes 1 à 6 (boucle de correction SQL comprise).
- `outils.py` : schémas des outils exposés au LLM + `executer_outil` (pour une future vraie boucle d'appels d'outils).
- `prompts/` : un prompt par étape.
- `factice.py` : `AgentFactice` (renvoie `rapport_exemple.json`).
- `../api/` : `main.py` (endpoints **à caler sur le front**), `jobs.py` (une génération à la fois).
- `../assemblage.py` : le seul endroit où les blocs se rencontrent.

## Définition de « fini »

- Sur le jeu d'évaluation, le rapport généré est valide, chaque chiffre est cité, la vérification ne lève pas d'alerte injustifiée.
- L'API correspond au format attendu par le front.
- Comparaison `gpt-oss:20b` / `qwen3.6:35b-a3b` documentée.

## Premières tâches

1. Caler `api/main.py` sur le front existant (format des requêtes, polling, envoi des fichiers).
2. Tester le workflow avec Ollama sur `BaseFactice`.
3. Passer l'étape de cadrage en vraie boucle d'outils (`chercher_referentiel`).
4. Construire le jeu d'évaluation.
