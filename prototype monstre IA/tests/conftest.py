import pytest


@pytest.fixture
def config_factice(tmp_path) -> dict:
    """Tout en factice, agent réel piloté par ClientLLMFactice (sans GPU)."""
    return {
        "modele": "factice",
        "ollama_url": "http://localhost:11434/v1",
        "implementations": {
            "base": "factice",
            "analyse": "factice",
            "connaissance": "factice",
            "agent": "reel",
        },
        "dossier_travail": str(tmp_path / "travail"),
        "liberte_typst": "stricte",
        "max_essais_sql": 3,
    }
