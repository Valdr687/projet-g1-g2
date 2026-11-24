"""ConnaissanceFactice : extraits et gabarits en dur. Tout est FICTIF."""

from contrats.modeles import Extrait, PlanType, Source

_EXTRAITS = [
    Extrait(
        id="x1",
        texte="FICTIF – Le Limousin conserve un savoir-faire historique dans le cuir et la "
        "ganterie de luxe.",
        source=Source(
            type="rapport_cabinet",
            libelle="FICTIF – Rapport filière cuir 2024",
            page=12,
            millesime="2024",
        ),
        score=0.87,
    ),
    Extrait(
        id="x2",
        texte="FICTIF – Les tensions de recrutement sur les métiers de la confection freinent "
        "la relocalisation.",
        source=Source(
            type="rapport_cabinet",
            libelle="FICTIF – Étude textile Nouvelle-Aquitaine 2025",
            page=4,
            millesime="2025",
        ),
        score=0.79,
    ),
    Extrait(
        id="x3",
        texte="FICTIF – Les donneurs d'ordre du luxe cherchent à sécuriser leurs "
        "approvisionnements en France.",
        source=Source(
            type="rapport_cabinet",
            libelle="FICTIF – Panorama industrie 2023",
            page=27,
            millesime="2023",
        ),
        score=0.71,
    ),
]


class ConnaissanceFactice:
    """Implémente `contrats.interfaces.Connaissance`."""

    def rechercher(self, requete: str, k: int = 8, filtres: dict | None = None) -> list[Extrait]:
        return [e.model_copy(deep=True) for e in _EXTRAITS[:k]]

    def gabarits(self, theme: str) -> list[PlanType]:
        return [
            PlanType(
                theme=theme or "filière",
                sections=[
                    "Diagnostic",
                    "Poids de la filière",
                    "Forces et faiblesses",
                    "Recommandations",
                ],
            )
        ]

    def lire_pdf(self, contenu: bytes, nom: str) -> str:
        return f"FICTIF : texte du PDF {nom}"
