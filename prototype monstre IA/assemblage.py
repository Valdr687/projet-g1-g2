"""Le SEUL endroit où les blocs se rencontrent.

Les imports sont à l'intérieur des `if` : celui qui n'a pas installé Docling peut quand même
lancer le projet avec `connaissance: factice`.
"""

import os
from pathlib import Path

import yaml


def charger_config(config: str | Path | dict = "config.yaml") -> dict:
    if isinstance(config, dict):
        cfg = dict(config)
    else:
        cfg = yaml.safe_load(Path(config).read_text(encoding="utf-8"))
    if url := os.environ.get("OLLAMA_URL"):
        cfg["ollama_url"] = url
    return cfg


def construire(config: str | Path | dict = "config.yaml") -> dict:
    cfg = charger_config(config)
    impl = cfg["implementations"]

    if impl["base"] == "reel":
        from donnees.reel import BaseReelle as B
    else:
        from donnees.factice import BaseFactice as B
    base = B()

    if impl["analyse"] == "reel":
        from analyse.reel import AnalyseReelle as A
    else:
        from analyse.factice import AnalyseFactice as A
    analyse = A(base)

    if impl["connaissance"] == "reel":
        from connaissance.reel import ConnaissanceReelle as C
    else:
        from connaissance.factice import ConnaissanceFactice as C
    connaissance = C()

    if impl["agent"] == "reel":
        from agent.llm import creer_client
        from agent.workflow import Agent

        redaction = Agent(creer_client(cfg), base, analyse, connaissance, cfg)
    else:
        from agent.factice import AgentFactice

        redaction = AgentFactice()

    return {
        "base": base,
        "analyse": analyse,
        "connaissance": connaissance,
        "redaction": redaction,
        "config": cfg,
    }
