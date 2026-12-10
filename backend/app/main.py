"""API locale du générateur de dashboard Excel.

Phase 0 : le point de contrôle. Phase 1 : l'écran E2 (choix de la feuille et
correction de la zone) est servi par quatre routes de lecture et une route de
correction, toutes construites sur `backend/app/ecran.py`.

Aucune réponse ne porte un chemin de la machine (décision 21). Un refus est un
code stable et une phrase en français : l'écran choisit son affichage, il ne
devine pas à partir d'un texte technique (critère E3).
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from . import config, ecran
from .dates import analyser_fichier, appliquer_fichier
from .importation import FichierRefuse

app = FastAPI(title="Dashboard Excel — API locale", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ORIGINES_AUTORISEES,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


class Correction(BaseModel):
    """Les cinq nombres de la correction de zone, tels que l'écran les envoie."""

    fichier: str
    feuille: str
    entete_ligne: int
    premiere_ligne: int
    derniere_ligne: int
    premiere_colonne: int
    derniere_colonne: int


class ReponsesDates(BaseModel):
    """Réponses de l'utilisateur à la question des dates (tâche T1.7).

    Un champ absent n'est pas une réponse : `None` veut dire « pas encore
    répondu », et rien n'est converti dans ce cas.
    """

    fichier: str
    feuille: str
    colonne: str
    jour_mois: str | None = None
    series: bool | None = None


def _reponse_refus(erreur: FichierRefuse) -> JSONResponse:
    """Refus nommé : un code stable pour l'écran, une phrase pour l'utilisateur."""
    return JSONResponse(
        status_code=400, content={"code": erreur.code, "message": str(erreur)}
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


@app.get("/fichiers")
def fichiers() -> dict:
    """Classeurs du dossier surveillé : nom et taille, aucun chemin."""
    return ecran.lister_classeurs()


@app.get("/feuilles")
def feuilles(fichier: str) -> dict:
    """Feuilles d'un classeur, ou refus nommé."""
    try:
        return ecran.feuilles_de(fichier)
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)


@app.get("/feuille")
def feuille(fichier: str, feuille: str) -> dict:
    """Détection proposée pour une feuille choisie, avec l'aperçu du haut."""
    try:
        return ecran.etat_feuille(fichier, feuille)
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)


@app.post("/zone")
def zone(correction: Correction) -> dict:
    """Analyse relancée sur la zone corrigée par l'utilisateur."""
    try:
        return ecran.etat_feuille(
            correction.fichier,
            correction.feuille,
            correction=correction.model_dump(),
        )
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)


@app.get("/dates")
def dates(fichier: str, feuille: str, colonne: str) -> dict:
    """Faits et questions d'une colonne de dates. Rien n'est converti."""
    try:
        return analyser_fichier(fichier, feuille, colonne)
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)


@app.post("/dates")
def dates_repondues(reponses: ReponsesDates) -> dict:
    """Conversions permises par les réponses. Le classeur n'est pas modifié."""
    try:
        return appliquer_fichier(
            reponses.fichier,
            reponses.feuille,
            reponses.colonne,
            {"jour_mois": reponses.jour_mois, "series": reponses.series},
        )
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)
