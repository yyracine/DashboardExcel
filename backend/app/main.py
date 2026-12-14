"""API locale du générateur de dashboard Excel.

Phase 0 : le point de contrôle. Phase 1 : l'écran E2 (choix de la feuille et
correction de la zone) est servi par quatre routes de lecture et une route de
correction, toutes construites sur `backend/app/ecran.py`.

Aucune réponse ne porte un chemin de la machine (décision 21). Un refus est un
code stable et une phrase en français : l'écran choisit son affichage, il ne
devine pas à partir d'un texte technique (critère E3).
"""

from __future__ import annotations

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from . import config, contrat, ecran, validation
from .contrat import EnregistrementRefuse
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


class ZoneChoisie(BaseModel):
    """Zone corrigée à l'écran E2, reprise par l'écran E3."""

    entete_ligne: int
    premiere_ligne: int
    derniere_ligne: int
    premiere_colonne: int
    derniere_colonne: int


class ChoixColonne(BaseModel):
    """Choix de l'écran pour une colonne. Un champ absent reprend la proposition."""

    lettre: str
    intitule: str | None = None
    type: str | None = None
    role: str | None = None


class ReponseDate(BaseModel):
    """Réponse aux dates d'une colonne (décisions 44 et 45).

    Un champ absent n'est pas une réponse. Une clé inconnue est refusée, comme
    dans le contrat : les deux routes qui reçoivent une réponse refusent donc
    la même chose.
    """

    model_config = ConfigDict(extra="forbid")

    jour_mois: str | None = None
    series: bool | None = None


class ProfilDemande(BaseModel):
    """Demande de recalcul du profil d'une colonne pour un type et un rôle choisis."""

    fichier: str
    feuille: str
    colonne: str
    type: str
    role: str | None = None
    zone: ZoneChoisie | None = None
    dates: ReponseDate | None = None
    exclues: list[int] | None = None


class ValidationColonnes(BaseModel):
    """Demande de validation du tableau, telle que l'écran l'envoie."""

    fichier: str
    feuille: str
    colonnes: list[ChoixColonne] | None = None
    exclues: list[int] | None = None
    zone: ZoneChoisie | None = None
    dates: dict[str, ReponseDate] | None = None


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


def _zone(zone: ZoneChoisie | None) -> dict | None:
    """Zone corrigée d'une demande ; un refus nommé si les cinq nombres manquent."""
    return validation.zone_demandee(zone.model_dump() if zone else None)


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


@app.get("/colonnes")
def colonnes(
    fichier: str,
    feuille: str,
    entete_ligne: int | None = None,
    premiere_ligne: int | None = None,
    derniere_ligne: int | None = None,
    premiere_colonne: int | None = None,
    derniere_colonne: int | None = None,
    exclues: list[int] | None = Query(default=None),
) -> dict:
    """Colonnes proposées pour la validation : type, rôle, confiance, alertes.

    `exclues` porte les lignes que vous écartez (tâche T1.12) ; la détection
    écarte les siennes, et le profil se calcule sans les unes ni les autres.
    """
    try:
        zone = validation.zone_demandee(
            {
                "entete_ligne": entete_ligne,
                "premiere_ligne": premiere_ligne,
                "derniere_ligne": derniere_ligne,
                "premiere_colonne": premiere_colonne,
                "derniere_colonne": derniere_colonne,
            }
        )
        return validation.colonnes_fichier(
            fichier, feuille, zone=zone, exclues=exclues
        )
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)


@app.post("/colonne")
def colonne_recalculee(demande: ProfilDemande) -> dict:
    """Profil d'une colonne recalculé pour le type et le rôle choisis (T1.9, T1.10)."""
    try:
        return validation.profil_type(
            demande.fichier,
            demande.feuille,
            demande.colonne,
            demande.type,
            demande.role,
            zone=_zone(demande.zone),
            reponses=(
                demande.dates.model_dump(exclude_none=True) if demande.dates else None
            ),
            exclues=demande.exclues,
        )
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)


@app.post("/colonnes")
def colonnes_validees(choix: ValidationColonnes) -> dict:
    """Contrat construit avec vos choix, puis enregistré s'il est valide (T1.11).

    Un contrat identique au dernier enregistré ne crée pas de version : la
    réponse porte alors `nouvelle: false`. Un refus du contrat n'écrit rien.
    """
    try:
        resultat = validation.valider_fichier(
            choix.fichier,
            choix.feuille,
            colonnes=[c.model_dump() for c in choix.colonnes or []],
            exclues=choix.exclues,
            zone=_zone(choix.zone),
            dates={
                lettre: reponse.model_dump(exclude_none=True)
                for lettre, reponse in (choix.dates or {}).items()
            },
        )
    except FichierRefuse as erreur:
        return _reponse_refus(erreur)
    if not resultat["valide"]:
        return resultat
    try:
        resultat["enregistrement"] = contrat.enregistrer_version(resultat["contrat"])
    except EnregistrementRefuse as erreur:
        return JSONResponse(
            status_code=409, content={"code": "enregistrement", "message": str(erreur)}
        )
    except OSError:
        return JSONResponse(
            status_code=500,
            content={
                "code": "enregistrement",
                "message": (
                    "le contrat est valide mais n'a pas pu être enregistré : "
                    "le dossier des contrats n'est pas accessible"
                ),
            },
        )
    # L'historique part avec la validation : l'écran n'a pas à le redemander.
    resultat["versions"] = contrat.lister_versions(choix.fichier, choix.feuille)
    return resultat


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
