"""API locale du générateur de dashboard Excel.

Phase 0 : uniquement le point de contrôle. La lecture des classeurs, la
détection des colonnes et les agrégats arrivent en phase 1.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config

app = FastAPI(title="Dashboard Excel — API locale", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ORIGINES_AUTORISEES,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    """Point de contrôle : le serveur répond et dit quelle version il exécute.

    Il ne renvoie aucun chemin ni aucune donnée : rien de ce que contient la
    machine ne doit transiter par une réponse HTTP, même locale.
    """
    return {
        "statut": "ok",
        "service": "dashboard-excel-api",
        "version": app.version,
    }
