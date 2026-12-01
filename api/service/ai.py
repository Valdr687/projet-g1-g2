import asyncio
from collections.abc import AsyncIterator

from config import settings

# Search pipeline (RAG). It runs in 5 steps and reports its progress as events,
# so the frontend can display each step as soon as it is done:
#   1. query analysis  2. structured pre-filtering  3. vector search (Qdrant, BGE-M3)
#   4. re-ranking      5. synthesis
#
# Events, in order (name, data):
#   "connexion"  {"statut", "temps"}        — data sources reached
#   "etape"      {"num", "meta"}            — step `num` (1 to 5) is done
#   "prompt_rag" {"contenu"}                — prompt sent to the LLM (after step 3)
#   "rapport"    {"synthese", "entreprises"} — final report, always the last event
PipelineEvent = tuple[str, dict]


class SearchUnavailableError(Exception):
    """The search pipeline cannot run (engine not connected)."""


# --- Demo data (used while the real pipeline is not connected) ---

DEMO_COMPANIES = [
    {
        "rang": "01",
        "pertinence": "0,94",
        "nom": "Delsol Avocats",
        "siren": "418 256 391",
        "siret": "418 256 391 00057",
        "localisation": "27 rue de Roubaix, 59000 Lille",
        "description": (
            "Cabinet d'affaires indépendant fondé en 1998, présent à Lyon, Paris et Lille. "
            "Le bureau lillois (12 collaborateurs) accompagne PME et ETI sur les opérations "
            "de croissance externe, le contentieux des affaires et la fiscalité. "
            "Spécialités déclarées : M&A, restructurations, droit social, propriété intellectuelle."
        ),
        "sources": [
            {"num": 1, "label": "Annuaire CNB", "domaine": "cnb.fr"},
            {"num": 2, "label": "Fiche Pappers", "domaine": "pappers.fr"},
            {"num": 3, "label": "INSEE Sirene", "domaine": "sirene.insee.fr"},
            {"num": 4, "label": "Site officiel", "domaine": "delsolavocats.com"},
        ],
    },
    {
        "rang": "02",
        "pertinence": "0,91",
        "nom": "Cabinet Verley & Associés",
        "siren": "504 871 220",
        "siret": "504 871 220 00018",
        "localisation": "105 boulevard de la Liberté, 59800 Lille",
        "description": (
            "Structure indépendante créée en 2008 par d'anciens associés du barreau de Lille, "
            "spécialisée en droit social et droit du travail (côté employeur et salarié). "
            "Effectif : 8 avocats et 3 juristes. Le cabinet intervient également en contentieux "
            "prud'homal et en accompagnement à la négociation collective."
        ),
        "sources": [
            {"num": 5, "label": "Ordre Avocats Lille", "domaine": "barreau-lille.fr"},
            {"num": 6, "label": "Fiche Pappers", "domaine": "pappers.fr"},
            {"num": 7, "label": "Société.com", "domaine": "societe.com"},
        ],
    },
    {
        "rang": "03",
        "pertinence": "0,88",
        "nom": "Fidal – Bureau de Lille",
        "siren": "335 480 980",
        "siret": "335 480 980 00412",
        "localisation": "11 avenue du Peuple Belge, 59800 Lille",
        "description": (
            "Bureau régional du premier cabinet d'avocats d'affaires français (+ de 1 300 avocats). "
            "L'équipe lilloise (25 avocats) couvre l'ensemble du droit des affaires : fiscal, social, "
            "immobilier, contentieux. Intervient aussi bien pour des grands groupes que pour des ETI "
            "et des collectivités territoriales."
        ),
        "sources": [
            {"num": 8, "label": "Site Fidal", "domaine": "fidal.com"},
            {"num": 9, "label": "Fiche Pappers", "domaine": "pappers.fr"},
            {"num": 10, "label": "INSEE Sirene", "domaine": "sirene.insee.fr"},
        ],
    },
]

DEMO_SYNTHESIS = (
    "[Données de démonstration] 3 cabinets d'avocats correspondent à votre requête sur la métropole lilloise. "
    "Les structures recensées exercent principalement en droit des affaires, droit social et droit fiscal, "
    "avec des effectifs allant de 8 à 25 collaborateurs. "
    "Un cabinet appartient à un réseau national (Fidal) ; les deux autres sont des structures indépendantes locales. "
    "Le périmètre est limité au département du Nord (59) — aucun cabinet hors zone n'a été retenu."
)

DEMO_PROMPT = """=== PROMPT ENVOYÉ AU LLM (vauban-rag-v1) ===

SYSTÈME :
  Tu es Vauban AI, un assistant spécialisé dans l'analyse d'entreprises françaises.
  Tu reçois des fiches d'entreprises issues d'une base de données officielle (INSEE, INPI)
  enrichies par une recherche vectorielle sémantique (Qdrant, BGE-M3).
  Ton rôle est de produire un rapport structuré, factuel et sourcé.
  Ne fabrique aucune information. Si une donnée est absente, indique-le.

REQUÊTE DE L'UTILISATEUR :
  "{query}"

RÉSULTATS QDRANT — 3 fiches récupérées sur 312 candidats (étape 3) :
  Delsol Avocats (0.94), Cabinet Verley & Associés (0.91), Fidal – Bureau de Lille (0.88)

INSTRUCTION :
  1. Rédige une synthèse en français (3-5 phrases) qui décrit l'ensemble des résultats.
  2. Retourne la liste ordonnée par score de pertinence décroissant.
  3. Pour chaque entreprise, génère une description factuelle de 2-3 phrases.

=== FIN DU PROMPT ==="""


async def _run_demo_pipeline(query: str, step_delay: float) -> AsyncIterator[PipelineEvent]:
    """Replay a fixed result set, whatever the query, to exercise the whole chain."""
    await asyncio.sleep(step_delay)
    yield "connexion", {"statut": "ok", "temps": "0.3 s"}
    await asyncio.sleep(step_delay)
    yield "etape", {"num": 1, "meta": "0.8 s"}
    await asyncio.sleep(step_delay)
    yield "etape", {"num": 2, "meta": "1.0 s · 312 candidats"}
    await asyncio.sleep(step_delay)
    yield "etape", {"num": 3, "meta": "1.0 s · 3 résultats retenus"}
    yield "prompt_rag", {"contenu": DEMO_PROMPT.format(query=query)}
    await asyncio.sleep(step_delay)
    yield "etape", {"num": 4, "meta": "0.8 s"}
    await asyncio.sleep(step_delay)
    yield "etape", {"num": 5, "meta": "0.6 s"}
    yield "rapport", {"synthese": DEMO_SYNTHESIS, "entreprises": DEMO_COMPANIES}


async def run_pipeline(query: str, step_delay: float = 0.0) -> AsyncIterator[PipelineEvent]:
    """Run the search pipeline for a query and yield its events.

    `step_delay` (seconds) only slows down the demo pipeline, to make the steps visible.
    Raises SearchUnavailableError when the real pipeline is requested but not connected.
    """
    if settings.DEMO_MODE:
        async for event in _run_demo_pipeline(query, step_delay):
            yield event
        return

    # TODO: plug the real pipeline here (BGE-M3 embeddings + Qdrant + LLM synthesis)
    raise SearchUnavailableError("Search engine is not connected yet")
