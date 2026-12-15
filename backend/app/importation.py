#!/usr/bin/env python3
"""Import d'un classeur et liste de ses feuilles — tâche T1.4.

Ce module répond à la première question de l'écran E1 : le fichier déposé
peut-il être lu, et que contient-il ? Il rend le nom du fichier, sa taille et
la liste de ses feuilles, avec le nombre de lignes et de colonnes de ce qui
porte des valeurs.

Trois règles tenues ici :

- **un refus est nommé**, jamais un silence : fichier absent, verrou d'Excel,
  format non lu, trop volumineux, protégé par mot de passe, corrompu. Chaque
  refus lève `FichierRefuse`, avec un code et une phrase en français ;
- **aucune analyse n'est lancée** : le module ne choisit pas de feuille et ne
  cherche pas d'en-tête. C'est le critère A2 de la spécification : l'analyse
  commence après le choix de l'utilisateur (tâche T1.6) ;
- **aucun chemin de la machine dans un message** : seul le nom du fichier est
  cité (décision 21).

La taille limite vient de `DASHBOARD_TAILLE_MAX_MO` (50 Mo par défaut), lue
dans `config.py`. Une limite passée en argument sert aux tests.

Usage :

    from backend.app.importation import lister_feuilles

    lister_feuilles("corpus/phase-0/fichiers-utilisateur/PANNES.xlsx")
"""

from __future__ import annotations

from pathlib import Path
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

import openpyxl
from openpyxl.utils.exceptions import InvalidFileException

from backend.app import config
from backend.app.detection import reference_zone, zone_utilisee

# Formats lus par openpyxl. `.xls` (97-2003) n'est pas lu : il est refusé avec
# une phrase qui dit quoi faire. `.csv` n'a pas de feuilles : il sera traité
# quand une tâche le demandera (décision 33).
EXTENSIONS_LUES = (".xlsx", ".xlsm")

# Un fichier Office chiffré n'est pas un zip : c'est un conteneur OLE2 qui porte
# les flux `EncryptionInfo` et `EncryptedPackage`. Ces marques permettent de
# distinguer « protégé » de « corrompu » sans deviner (décision 33). Un conteneur
# OLE2 écrit les noms de ses flux en UTF-16LE (décision 52).
SIGNATURE_OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
MARQUES_CHIFFREMENT = tuple(
    nom.encode("utf-16-le") for nom in ("EncryptionInfo", "EncryptedPackage")
)
TAILLE_ENTETE = 16 * 1024


class FichierRefuse(ValueError):
    """Fichier refusé à l'import : un code stable et une phrase pour l'écran.

    `code` sert au programme (afficher le bon état), `str(erreur)` à
    l'utilisateur. Le message ne cite que le nom du fichier.
    """

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


def _refus(code: str, nom: str, message: str) -> FichierRefuse:
    return FichierRefuse(code, f"« {nom} » : {message}")


def _mo(octets: int) -> str:
    """Taille lisible, en Mo, virgule française."""
    return f"{octets / (1024 * 1024):.1f}".replace(".", ",") + " Mo"


def _entete(chemin: Path, nom: str) -> bytes:
    try:
        with chemin.open("rb") as fichier:
            return fichier.read(TAILLE_ENTETE)
    except OSError:
        raise _refus("illisible", nom, "lecture impossible (droits d'accès)") from None


def _liste_feuilles(classeur) -> tuple[list[dict], list[str]]:
    """Nom, état, lignes, colonnes et zone de chaque feuille.

    Les nombres comptent les valeurs, pas la zone déclarée par Excel : une
    cellule vidée mais encore stylée ne fait pas une ligne de données.
    """
    feuilles: list[dict] = []
    alertes: list[str] = []
    for onglet in classeur.worksheets:
        zone = zone_utilisee(onglet.iter_rows(values_only=True))
        etat = "masquée" if onglet.sheet_state != "visible" else "visible"
        lignes = 0 if zone is None else zone["max_ligne"] - zone["min_ligne"] + 1
        colonnes = (
            0 if zone is None else zone["max_colonne"] - zone["min_colonne"] + 1
        )
        feuilles.append(
            {
                "nom": onglet.title,
                "etat": etat,
                "lignes": lignes,
                "colonnes": colonnes,
                "zone": reference_zone(zone),
            }
        )
        if zone is None:
            alertes.append(f"« {onglet.title} » : feuille entièrement vide")
        if etat == "masquée":
            alertes.append(f"« {onglet.title} » : feuille masquée")
    if feuilles and all(f["etat"] == "masquée" for f in feuilles):
        # Excel interdit de masquer la dernière feuille visible : ce cas ne
        # vient que d'un fichier abîmé, et l'écran doit le dire.
        alertes.append("aucune feuille visible dans ce classeur")
    return feuilles, alertes


def lister_feuilles(chemin: str | Path, taille_max: int | None = None) -> dict:
    """Nom, taille et feuilles d'un classeur. Lève `FichierRefuse` sinon.

    `taille_max` est en octets ; par défaut `config.TAILLE_MAX_FICHIER` (en Mo).
    """
    chemin = Path(chemin)
    nom = chemin.name
    if not chemin.exists():
        raise _refus("absent", nom, "fichier introuvable")
    if nom.startswith("~$"):
        raise _refus(
            "verrou", nom, "fichier de verrou d'Excel, il ne contient aucune donnée"
        )
    if not chemin.is_file():
        raise _refus("absent", nom, "ce n'est pas un fichier")

    extension = chemin.suffix.lower()
    if extension not in EXTENSIONS_LUES:
        if extension == ".xls":
            raise _refus(
                "format",
                nom,
                "format Excel 97-2003 non lu ; enregistrez une copie en .xlsx",
            )
        raise _refus(
            "format",
            nom,
            "format non lu ; formats acceptés : " + ", ".join(EXTENSIONS_LUES),
        )

    limite = (
        taille_max
        if taille_max is not None
        else config.TAILLE_MAX_FICHIER * 1024 * 1024
    )
    try:
        taille = chemin.stat().st_size
    except OSError:
        raise _refus("illisible", nom, "taille illisible") from None
    if taille > limite:
        raise _refus(
            "taille", nom, f"{_mo(taille)}, au-delà de la limite de {_mo(limite)}"
        )

    entete = _entete(chemin, nom)
    if entete.startswith(SIGNATURE_OLE2):
        if any(marque in entete for marque in MARQUES_CHIFFREMENT):
            raise _refus(
                "protege",
                nom,
                "classeur protégé par mot de passe ; il ne peut pas être lu "
                "sans ce mot de passe",
            )
        raise _refus(
            "format",
            nom,
            "contenu au format Excel 97-2003 malgré une extension récente ; "
            "enregistrez une copie en .xlsx",
        )

    try:
        classeur = openpyxl.load_workbook(
            chemin, read_only=True, data_only=True, keep_links=False
        )
    except (BadZipFile, InvalidFileException, KeyError, ValueError, ParseError):
        # Ni zip lisible, ni classeur reconnu : le contenu ne dit pas ce que le
        # nom annonce. Aucun détail technique n'est montré (critère E3).
        raise _refus(
            "corrompu", nom, "classeur illisible : fichier corrompu ou autre format"
        ) from None
    except OSError:
        raise _refus("illisible", nom, "lecture impossible (droits d'accès)") from None

    try:
        feuilles, alertes = _liste_feuilles(classeur)
    finally:
        classeur.close()
    return {
        "fichier": nom,
        "taille_octets": taille,
        "feuilles": feuilles,
        "alertes": alertes,
    }
