"""Clients LLM. Le LLM est une fonction texte → texte : c'est Python qui orchestre.

- `ClientLLM` : Ollama via son API compatible OpenAI (sortie JSON contrainte par schéma).
- `ClientLLMFactice` : réponses scriptées étape par étape, pour tester le workflow sans GPU.
"""

import json
from typing import Protocol

Messages = list[dict[str, str]]


class LLM(Protocol):
    def completer(
        self, messages: Messages, schema: dict | None = None, etape: str | None = None
    ) -> str: ...


class ClientLLM:
    def __init__(self, url: str, modele: str, temperature: float = 0.2) -> None:
        from openai import OpenAI  # import local : dépendance optionnelle « agent »

        self._client = OpenAI(base_url=url, api_key="ollama")  # clé ignorée par Ollama
        self.modele = modele
        self.temperature = temperature

    def completer(
        self, messages: Messages, schema: dict | None = None, etape: str | None = None
    ) -> str:
        options: dict = {}
        if schema is not None:
            options["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": etape or "reponse", "schema": schema},
            }
        reponse = self._client.chat.completions.create(
            model=self.modele, messages=messages, temperature=self.temperature, **options
        )
        return reponse.choices[0].message.content or ""


# ---------------------------------------------------------------------------
# Version factice
# ---------------------------------------------------------------------------
_SECTION_FACTICE = {
    "id": "a_remplacer",
    "titre": "a_remplacer",
    "blocs": [
        {
            "type": "paragraphe",
            "texte": "FICTIF – Les effectifs de la filière progressent régulièrement depuis 2019.",
            "citations": ["q1", "x1"],
        },
        {
            "type": "chiffre_cle",
            "valeur": "2 140",
            "libelle": "salariés en 2023 (FICTIF)",
            "citation": "q1",
        },
        {
            "type": "graphique",
            "spec": {
                "type": "courbe",
                "resultat_id": "q1",
                "x": "annee",
                "y": ["effectifs"],
                "titre": "Évolution des effectifs",
            },
            "legende": "Source : FICTIF – emploi NAF × département.",
        },
    ],
}

REPONSES_FACTICES: dict[str, str] = {
    "cadrage": json.dumps(
        {
            "termes_secteurs": ["textile", "habillement"],
            "termes_territoires": ["Nouvelle-Aquitaine"],
            "periode": [2019, 2023],
        }
    ),
    "plan": json.dumps(
        {
            "titre": "FICTIF – La filière textile en Nouvelle-Aquitaine",
            "sections": [
                {
                    "id": "s1",
                    "titre": "Diagnostic",
                    "objectif": "Situer la filière",
                    "besoins": ["évolution des effectifs 2019-2023"],
                },
                {
                    "id": "s2",
                    "titre": "Poids de la filière",
                    "objectif": "Répartition territoriale",
                    "besoins": ["effectifs 2023 par département"],
                },
            ],
        }
    ),
    "requetes": json.dumps(
        {
            "sql": "SELECT annee, SUM(effectifs) AS effectifs FROM emploi_naf_dep "
            "WHERE naf_division IN ('13', '14') GROUP BY annee ORDER BY annee"
        }
    ),
    "redaction": json.dumps(_SECTION_FACTICE),
    "revision": json.dumps(
        {
            **_SECTION_FACTICE,
            "blocs": [
                {
                    "type": "paragraphe",
                    "texte": "FICTIF – Section révisée selon le commentaire.",
                    "citations": ["q1"],
                }
            ],
        }
    ),
}


class ClientLLMFactice:
    """Renvoie une réponse scriptée selon l'étape. Garde la trace des appels pour les tests."""

    def __init__(self, reponses: dict[str, str] | None = None) -> None:
        self.reponses = {**REPONSES_FACTICES, **(reponses or {})}
        self.appels: list[tuple[str | None, Messages]] = []

    def completer(
        self, messages: Messages, schema: dict | None = None, etape: str | None = None
    ) -> str:
        self.appels.append((etape, messages))
        if etape not in self.reponses:
            raise ValueError(f"ClientLLMFactice : pas de réponse scriptée pour l'étape {etape!r}")
        return self.reponses[etape]


def creer_client(cfg: dict) -> LLM:
    if cfg.get("modele") == "factice":
        return ClientLLMFactice()
    return ClientLLM(cfg["ollama_url"], cfg["modele"], cfg.get("temperature", 0.2))
