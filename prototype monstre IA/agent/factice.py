"""AgentFactice : renvoie rapport_exemple.json, sans LLM."""

import uuid
from collections.abc import Callable
from pathlib import Path

from contrats.modeles import Paragraphe, Rapport, Section

RACINE = Path(__file__).resolve().parents[1]
CHEMIN_EXEMPLE = RACINE / "contrats" / "exemples" / "rapport_exemple.json"


class AgentFactice:
    """Implémente `contrats.interfaces.Redaction`."""

    def generer(
        self,
        demande: str,
        pdfs: list[tuple[str, bytes]] | None = None,
        progression: Callable[[str], None] | None = None,
    ) -> Rapport:
        rapport = Rapport.model_validate_json(CHEMIN_EXEMPLE.read_text(encoding="utf-8"))
        # Un identifiant neuf par appel, pour ne pas mélanger les dossiers de travail.
        return rapport.model_copy(
            update={"id": f"fictif-{uuid.uuid4().hex[:8]}", "demande": demande}
        )

    def reviser_section(self, rapport: Rapport, section_id: str, commentaire: str) -> Section:
        section = next((s for s in rapport.sections if s.id == section_id), None)
        if section is None:
            raise KeyError(f"section inconnue : {section_id}")
        section = section.model_copy(deep=True)
        for bloc in section.blocs:
            if isinstance(bloc, Paragraphe):
                bloc.texte += f" [révisé : {commentaire}]"
                break
        return section
