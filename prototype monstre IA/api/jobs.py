"""File de tâches : une seule génération à la fois (un seul GPU).

Version socle : un thread unique en mémoire (les jobs sont perdus au redémarrage).
À remplacer par arq + redis si besoin de persistance.
"""

import threading
import uuid
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Literal

from contrats.modeles import Rapport

Statut = Literal[
    "en_attente", "cadrage", "plan", "requetes", "redaction", "verification", "pret", "erreur"
]


@dataclass
class Job:
    id: str
    statut: Statut = "en_attente"
    rapport: Rapport | None = None
    erreur: str | None = None
    verrou: threading.Lock = field(default_factory=threading.Lock, repr=False)


class FileJobs:
    def __init__(self) -> None:
        self._executeur = ThreadPoolExecutor(max_workers=1, thread_name_prefix="gpu")
        self._jobs: dict[str, Job] = {}

    def soumettre(self, tache: Callable[[Callable[[str], None]], Rapport]) -> Job:
        """`tache(progression)` renvoie un Rapport ; `progression(etape)` met à jour le statut."""
        job = Job(id=uuid.uuid4().hex[:12])
        self._jobs[job.id] = job

        def progression(etape: str) -> None:
            job.statut = etape  # type: ignore[assignment]

        def executer() -> None:
            try:
                job.rapport = tache(progression)
                job.statut = "pret"
            except Exception as e:  # noqa: BLE001 — on remonte l'erreur au front
                job.erreur = f"{type(e).__name__}: {e}"
                job.statut = "erreur"

        self._executeur.submit(executer)
        return job

    def executer_sur_gpu(self, fonction: Callable[[], Any]) -> Any:
        """Exécute une tâche courte (révision) dans la même file, et attend son résultat."""
        futur: Future = self._executeur.submit(fonction)
        return futur.result()

    def obtenir(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def fermer(self) -> None:
        self._executeur.shutdown(wait=False, cancel_futures=True)
