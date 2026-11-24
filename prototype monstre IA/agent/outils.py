"""Schémas JSON des outils exposés au LLM (format « tools » OpenAI) et leur exécution.

Le squelette du workflow n'utilise pas encore l'appel d'outils natif : il demande du JSON
à chaque étape. Ces schémas servent quand le bloc 4 passera à une vraie boucle d'agent.
"""

import json
from pathlib import Path

from contrats.interfaces import Analyse, Base, Connaissance, ErreurOutil

OUTILS = [
    {
        "type": "function",
        "function": {
            "name": "chercher_referentiel",
            "description": "Cherche un code NAF ou géographique à partir d'un libellé.",
            "parameters": {
                "type": "object",
                "properties": {
                    "terme": {"type": "string"},
                    "type": {"type": "string", "enum": ["naf", "region", "departement", "commune"]},
                },
                "required": ["terme"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "requete_sql",
            "description": "Exécute une requête SELECT DuckDB et renvoie un aperçu du résultat.",
            "parameters": {
                "type": "object",
                "properties": {"sql": {"type": "string"}},
                "required": ["sql"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "rechercher",
            "description": "Recherche des extraits dans le corpus de rapports de cabinets.",
            "parameters": {
                "type": "object",
                "properties": {
                    "requete": {"type": "string"},
                    "k": {"type": "integer", "default": 8},
                },
                "required": ["requete"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gabarits",
            "description": "Renvoie des plans types de rapports pour un thème.",
            "parameters": {
                "type": "object",
                "properties": {"theme": {"type": "string"}},
                "required": ["theme"],
            },
        },
    },
]


def executer_outil(
    nom: str,
    arguments: dict,
    *,
    base: Base,
    analyse: Analyse,
    connaissance: Connaissance,
    dossier: Path,
) -> str:
    """Exécute un outil et renvoie un texte pour le LLM. Les ErreurOutil deviennent du texte."""
    try:
        match nom:
            case "chercher_referentiel":
                res = base.chercher_referentiel(arguments["terme"], arguments.get("type"))
                return json.dumps([c.model_dump() for c in res], ensure_ascii=False)
            case "requete_sql":
                return analyse.requete_sql(arguments["sql"], dossier).model_dump_json()
            case "rechercher":
                res = connaissance.rechercher(arguments["requete"], arguments.get("k", 8))
                return json.dumps([e.model_dump() for e in res], ensure_ascii=False)
            case "gabarits":
                res = connaissance.gabarits(arguments["theme"])
                return json.dumps([p.model_dump() for p in res], ensure_ascii=False)
            case _:
                return f"ERREUR : outil inconnu « {nom} »"
    except ErreurOutil as e:
        return f"ERREUR : {e}"
