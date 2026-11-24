"""Agent : orchestre les étapes 1 à 6 en appelant le LLM et les interfaces des blocs 1 à 3.

Version SQUELETTE (naïve) : chaque étape demande un JSON au LLM, Python exécute les outils.
Le bloc 4 l'enrichira (appels d'outils, plusieurs SQL par besoin, contexte plus fin…).
"""

import json
import uuid
from collections.abc import Callable
from pathlib import Path

from pydantic import BaseModel, ValidationError

from agent.llm import LLM, Messages
from contrats.interfaces import Analyse, Base, Connaissance, ErreurOutil
from contrats.modeles import (
    Alerte,
    Cadrage,
    CodeReferentiel,
    Extrait,
    Graphique,
    Paragraphe,
    Rapport,
    ResultatSQL,
    Section,
)

DOSSIER_PROMPTS = Path(__file__).parent / "prompts"


# ---------- Réponses intermédiaires attendues du LLM (internes au bloc 4) ----------
class ReponseCadrage(BaseModel):
    termes_secteurs: list[str]
    termes_territoires: list[str]
    periode: tuple[int, int]


class SectionPlan(BaseModel):
    id: str
    titre: str
    objectif: str = ""
    besoins: list[str] = []


class ReponsePlan(BaseModel):
    titre: str
    sections: list[SectionPlan]


class ReponseSQL(BaseModel):
    sql: str


class ErreurAgent(Exception):
    """Le LLM n'a pas produit de réponse exploitable après plusieurs essais."""


def charger_prompt(nom: str, **valeurs: str) -> str:
    texte = (DOSSIER_PROMPTS / f"{nom}.md").read_text(encoding="utf-8")
    for cle, valeur in valeurs.items():
        texte = texte.replace("{{" + cle + "}}", valeur)
    return texte


def _resume_resultat(r: ResultatSQL) -> str:
    lignes = "\n".join(str(ligne) for ligne in r.lignes)
    suite = f"\n… ({r.nb_lignes_total} lignes au total)" if r.tronque else ""
    return f"### {r.id}\nSQL : {r.sql}\nColonnes : {r.colonnes}\n{lignes}{suite}"


def _resume_extrait(e: Extrait) -> str:
    return f"### {e.id} — {e.source.libelle} (p. {e.source.page})\n{e.texte}"


class Agent:
    """Implémente `contrats.interfaces.Redaction`."""

    def __init__(
        self, llm: LLM, base: Base, analyse: Analyse, connaissance: Connaissance, cfg: dict
    ) -> None:
        self.llm = llm
        self.base = base
        self.analyse = analyse
        self.connaissance = connaissance
        self.cfg = cfg
        self.dossier_travail = Path(cfg.get("dossier_travail", "travail"))
        self.max_essais_sql = int(cfg.get("max_essais_sql", 3))
        self.max_essais_json = 2

    # ------------------------------------------------------------------ API publique
    def generer(
        self,
        demande: str,
        pdfs: list[tuple[str, bytes]] | None = None,
        progression: Callable[[str], None] | None = None,
    ) -> Rapport:
        signaler = progression or (lambda _etape: None)
        rapport_id = uuid.uuid4().hex[:12]
        dossier = self.dossier_travail / rapport_id
        dossier.mkdir(parents=True, exist_ok=True)
        textes_pdf = [self.connaissance.lire_pdf(contenu, nom) for nom, contenu in pdfs or []]

        signaler("cadrage")
        cadrage = self._cadrage(demande, textes_pdf)

        signaler("plan")
        extraits = {e.id: e for e in self.connaissance.rechercher(demande)}
        plan = self._plan(demande, cadrage, textes_pdf, list(extraits.values()))
        rapport = Rapport(
            id=rapport_id, demande=demande, titre=plan.titre, cadrage=cadrage, extraits=extraits
        )

        signaler("requetes")
        resultats_par_section: dict[str, list[str]] = {}
        for sp in plan.sections:
            ids = []
            for besoin in sp.besoins:
                resultat = self._requete(besoin, cadrage, dossier)
                if resultat is not None:
                    rapport.resultats[resultat.id] = resultat
                    ids.append(resultat.id)
            resultats_par_section[sp.id] = ids

        signaler("redaction")
        for sp in plan.sections:
            resultats = [rapport.resultats[i] for i in resultats_par_section[sp.id]]
            section = self._rediger(demande, sp, resultats, list(extraits.values()), textes_pdf)
            self._produire_graphiques(section, dossier)
            rapport.sections.append(section)

        signaler("verification")
        for section in rapport.sections:
            self._marquer_alertes(section, self._verifier(section, rapport))

        return rapport

    def reviser_section(self, rapport: Rapport, section_id: str, commentaire: str) -> Section:
        actuelle = next((s for s in rapport.sections if s.id == section_id), None)
        if actuelle is None:
            raise KeyError(f"section inconnue : {section_id}")
        if actuelle.verrouillee:
            raise ValueError(f"la section {section_id} est verrouillée")

        contexte = "\n\n".join(
            [
                f"## Section actuelle\n{actuelle.model_dump_json(indent=2)}",
                f"## Commentaire du conseiller\n{commentaire}",
                "## Résultats SQL disponibles",
                *(_resume_resultat(r) for r in rapport.resultats.values()),
                "## Extraits disponibles",
                *(_resume_extrait(e) for e in rapport.extraits.values()),
            ]
        )
        section = self._demander_json(
            "revision",
            [
                {"role": "system", "content": charger_prompt("revision")},
                {"role": "user", "content": contexte},
            ],
            Section,
        )
        section.id = actuelle.id
        self._produire_graphiques(section, self.dossier_travail / rapport.id)
        self._marquer_alertes(section, self._verifier(section, rapport))
        return section

    # ------------------------------------------------------------------ étapes
    def _cadrage(self, demande: str, textes_pdf: list[str]) -> Cadrage:
        contexte = f"## Demande\n{demande}" + "".join(f"\n\n## PDF joint\n{t}" for t in textes_pdf)
        reponse = self._demander_json(
            "cadrage",
            [
                {"role": "system", "content": charger_prompt("cadrage")},
                {"role": "user", "content": contexte},
            ],
            ReponseCadrage,
        )
        secteurs = self._referentiels(reponse.termes_secteurs, {"naf"})
        territoires = self._referentiels(
            reponse.termes_territoires, {"region", "departement", "commune"}
        )
        return Cadrage(secteurs=secteurs, territoires=territoires, periode=reponse.periode)

    def _referentiels(self, termes: list[str], types: set[str]) -> list[CodeReferentiel]:
        trouves: dict[tuple[str, str], CodeReferentiel] = {}
        for terme in termes:
            for code in self.base.chercher_referentiel(terme):
                if code.type in types:
                    trouves.setdefault((code.type, code.code), code)
        return list(trouves.values())

    def _plan(
        self, demande: str, cadrage: Cadrage, textes_pdf: list[str], extraits: list[Extrait]
    ) -> ReponsePlan:
        theme = ", ".join(s.libelle for s in cadrage.secteurs) or demande
        gabarits = self.connaissance.gabarits(theme)
        contexte = "\n\n".join(
            [
                f"## Demande\n{demande}",
                f"## Cadrage\n{cadrage.model_dump_json()}",
                "## Plans types\n"
                + "\n".join(f"- {g.theme} : {' / '.join(g.sections)}" for g in gabarits),
                "## Extraits de rapports",
                *(_resume_extrait(e) for e in extraits),
                *(f"## PDF joint\n{t}" for t in textes_pdf),
            ]
        )
        return self._demander_json(
            "plan",
            [
                {"role": "system", "content": charger_prompt("plan")},
                {"role": "user", "content": contexte},
            ],
            ReponsePlan,
        )

    def _requete(self, besoin: str, cadrage: Cadrage, dossier: Path) -> ResultatSQL | None:
        """Boucle de correction : l'erreur de l'outil est renvoyée au LLM."""
        messages: Messages = [
            {
                "role": "system",
                "content": charger_prompt("requetes", catalogue=self.base.catalogue_texte()),
            },
            {
                "role": "user",
                "content": f"## Cadrage\n{cadrage.model_dump_json()}\n\n## Besoin\n{besoin}",
            },
        ]
        for _ in range(self.max_essais_sql):
            reponse = self._demander_json("requetes", messages, ReponseSQL)
            try:
                return self.analyse.requete_sql(reponse.sql, dossier)
            except ErreurOutil as e:
                messages += [
                    {"role": "assistant", "content": reponse.model_dump_json()},
                    {"role": "user", "content": f"Erreur : {e}. Corrige la requête."},
                ]
        return None  # besoin abandonné : la section sera rédigée sans ce chiffre

    def _rediger(
        self,
        demande: str,
        sp: SectionPlan,
        resultats: list[ResultatSQL],
        extraits: list[Extrait],
        textes_pdf: list[str],
    ) -> Section:
        contexte = "\n\n".join(
            [
                f"## Demande\n{demande}",
                f"## Section à rédiger\nid : {sp.id}\ntitre : {sp.titre}\nobjectif : {sp.objectif}",
                "## Résultats SQL",
                *(_resume_resultat(r) for r in resultats),
                "## Extraits",
                *(_resume_extrait(e) for e in extraits),
                *(f"## PDF joint\n{t}" for t in textes_pdf),
            ]
        )
        section = self._demander_json(
            "redaction",
            [
                {"role": "system", "content": charger_prompt("redaction")},
                {"role": "user", "content": contexte},
            ],
            Section,
        )
        # C'est le plan qui fait foi pour l'identité de la section.
        section.id, section.titre = sp.id, sp.titre
        return section

    def _produire_graphiques(self, section: Section, dossier: Path) -> None:
        for bloc in section.blocs:
            if isinstance(bloc, Graphique):
                try:
                    bloc.fichier = Path(self.analyse.creer_graphique(bloc.spec, dossier)).name
                except ErreurOutil:
                    bloc.fichier = None

    def _verifier(self, section: Section, rapport: Rapport) -> list[Alerte]:
        alertes = list(self.analyse.verifier_chiffres(section, rapport.resultats))
        connus = set(rapport.resultats) | set(rapport.extraits)
        for i, bloc in enumerate(section.blocs):
            citations = (
                bloc.citations
                if isinstance(bloc, Paragraphe)
                else [bloc.citation]
                if hasattr(bloc, "citation")
                else []
            )
            for c in citations:
                if c not in connus:
                    alertes.append(
                        Alerte(
                            section_id=section.id, bloc_index=i, message=f"citation inconnue : {c}"
                        )
                    )
        return alertes

    @staticmethod
    def _marquer_alertes(section: Section, alertes: list[Alerte]) -> None:
        for alerte in alertes:
            if 0 <= alerte.bloc_index < len(section.blocs):
                bloc = section.blocs[alerte.bloc_index]
                if isinstance(bloc, Paragraphe):
                    bloc.statut = "a_verifier"

    # ------------------------------------------------------------------ appel LLM
    def _demander_json[M: BaseModel](self, etape: str, messages: Messages, modele: type[M]) -> M:
        schema = modele.model_json_schema()
        messages = list(messages)
        derniere_erreur = ""
        for _ in range(self.max_essais_json):
            texte = self.llm.completer(messages, schema=schema, etape=etape)
            try:
                return modele.model_validate(json.loads(texte))
            except (json.JSONDecodeError, ValidationError) as e:
                derniere_erreur = str(e)
                messages += [
                    {"role": "assistant", "content": texte},
                    {"role": "user", "content": f"JSON invalide : {e}. Renvoie un JSON conforme."},
                ]
        raise ErreurAgent(f"étape {etape} : réponse invalide ({derniere_erreur})")
