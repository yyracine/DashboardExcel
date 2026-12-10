#!/usr/bin/env python3
"""Écran E2 — choix de la feuille et correction de la zone utile (tâche T1.6).

Ce module prépare ce que l'écran affiche, et rien de plus :

- les classeurs du dossier surveillé, par leur nom et leur taille, jamais par
  un chemin de la machine (décision 21) ;
- les feuilles d'un classeur, avec le refus nommé de T1.4 quand le fichier ne
  se lit pas ;
- l'état d'une feuille : zone, en-tête, confiance, alertes, et un aperçu borné
  du haut du tableau, valeur pour valeur ;
- la **correction manuelle** de la zone : cinq nombres, vérifiés ici, puis
  l'analyse relancée sur la zone choisie.

Trois règles tenues :

- **la validation vit ici, pas dans le navigateur** : chaque refus dit la
  limite réelle (« la feuille porte des valeurs jusqu'à la ligne 17 ») ;
- **une zone corrigée n'est pas une détection** : le résultat porte
  `origine: "vous"`, l'en-tête n'a pas de score, et l'écran n'en invente pas ;
- **l'aperçu ne fabrique aucune valeur** : chaque cellule contient exactement
  ce que le classeur porte, forme affichable de `lecture.py`.

Usage :

    from backend.app.ecran import etat_feuille, lister_classeurs

    lister_classeurs()
    etat_feuille("PANNES.xlsx", "Pannes")
"""

from __future__ import annotations

from pathlib import Path

from openpyxl.utils import get_column_letter

from backend.app import config
from backend.app.detection import (
    detecter_feuille,
    lire_feuille,
    zone_utilisee,
)
from backend.app.importation import FichierRefuse, lister_feuilles
from backend.app.lecture import texte

EXTENSIONS_LUES = (".xlsx", ".xlsm")
# Formats de données qu'un écran ne lit pas : ils sont nommés, parce que
# l'utilisateur croit les avoir déposés pour rien. Une fiche `.md` ou une image
# n'est pas un classeur raté : elle reste tue (décision 26, esprit).
AUTRES_FORMATS_DE_DONNEES = (".xls", ".csv")

# L'aperçu montre le haut du tableau, pas la feuille entière : un écran qui
# reçoit 100 000 lignes n'affiche rien d'utile et coûte cher (critère E2).
APERCU_LIGNES = 12
APERCU_COLONNES = 12

CHAMPS = (
    "entete_ligne",
    "premiere_ligne",
    "derniere_ligne",
    "premiere_colonne",
    "derniere_colonne",
)


class ZoneRefusee(FichierRefuse):
    """Zone corrigée refusée : un code et une phrase, comme un refus de fichier."""


def lister_classeurs(dossier: str | Path | None = None) -> dict:
    """Classeurs du dossier surveillé : nom et taille, triés par nom.

    Les fichiers qu'aucun écran n'ouvre sont nommés dans `alertes`, pas comptés
    dans la liste : un fichier ignoré en silence ressemble à un oubli.
    """
    dossier = Path(dossier) if dossier is not None else config.FICHIERS_DIR
    classeurs: list[dict] = []
    alertes: list[str] = []
    if not dossier.is_dir():
        return {"classeurs": [], "alertes": ["dossier surveillé introuvable"]}

    for chemin in sorted(dossier.iterdir(), key=lambda p: p.name.lower()):
        if not chemin.is_file() or chemin.name.startswith("~$"):
            continue
        if chemin.suffix.lower() not in EXTENSIONS_LUES:
            if chemin.suffix.lower() in AUTRES_FORMATS_DE_DONNEES:
                alertes.append(
                    f"« {chemin.name} » : format non lu, aucun écran ne l'ouvre"
                )
            continue
        try:
            taille = chemin.stat().st_size
        except OSError:
            alertes.append(f"« {chemin.name} » : taille illisible")
            continue
        classeurs.append({"nom": chemin.name, "taille_octets": taille})

    if not classeurs:
        alertes.append("aucun classeur .xlsx dans le dossier surveillé")
    return {"classeurs": classeurs, "alertes": alertes}


def _chemin(nom: str, dossier: Path) -> Path:
    """Chemin d'un classeur du dossier surveillé, à partir de son seul nom.

    Un nom qui contient un dossier ou remonte l'arborescence est refusé : un
    écran ne choisit pas un fichier hors du dossier prévu.
    """
    if not nom:
        raise FichierRefuse("absent", "aucun classeur choisi")
    if Path(nom).name != nom:
        raise FichierRefuse(
            "absent", f"« {nom} » : ce nom sort du dossier surveillé"
        )
    return dossier / nom


def feuilles_de(fichier: str, dossier: str | Path | None = None) -> dict:
    """Nom, taille et feuilles d'un classeur du dossier surveillé."""
    dossier = Path(dossier) if dossier is not None else config.FICHIERS_DIR
    return lister_feuilles(_chemin(fichier, dossier))


def valider_zone(correction: dict, valeurs: dict | None, nom: str) -> tuple[dict, int]:
    """Plage demandée et ligne d'en-tête, ou `ZoneRefusee` qui dit quoi corriger.

    `valeurs` est la zone qui porte des valeurs dans la feuille : une correction
    au-delà ne demanderait que du vide, et l'analyse n'inventerait rien.
    """
    if valeurs is None:
        raise ZoneRefusee(
            "zone",
            f"« {nom} » : la feuille ne porte aucune valeur, il n'y a pas de zone "
            "à corriger",
        )

    nombres: list[int] = []
    for champ in CHAMPS:
        valeur = correction.get(champ)
        if not isinstance(valeur, int) or isinstance(valeur, bool):
            raise ZoneRefusee(
                "zone", f"« {nom} » : « {champ} » doit être un nombre entier"
            )
        nombres.append(valeur)

    entete_ligne, premiere, derniere, premiere_colonne, derniere_colonne = nombres

    if not valeurs["min_ligne"] <= entete_ligne <= valeurs["max_ligne"]:
        raise ZoneRefusee(
            "zone",
            f"« {nom} » : la ligne d'en-tête {entete_ligne} sort des valeurs, qui "
            f"vont de la ligne {valeurs['min_ligne']} à {valeurs['max_ligne']}",
        )
    if entete_ligne >= premiere:
        raise ZoneRefusee(
            "zone",
            f"« {nom} » : l'en-tête (ligne {entete_ligne}) doit précéder la "
            f"première ligne de données (ligne {premiere})",
        )
    if derniere < premiere:
        raise ZoneRefusee(
            "zone",
            f"« {nom} » : la dernière ligne ({derniere}) doit suivre la première "
            f"ligne de données ({premiere})",
        )
    if derniere > valeurs["max_ligne"]:
        raise ZoneRefusee(
            "zone",
            f"« {nom} » : la dernière ligne ({derniere}) dépasse la dernière "
            f"ligne de valeurs ({valeurs['max_ligne']})",
        )
    if premiere_colonne < 1:
        raise ZoneRefusee(
            "zone", f"« {nom} » : la première colonne doit valoir 1 ou plus"
        )
    if premiere_colonne > derniere_colonne:
        raise ZoneRefusee(
            "zone",
            f"« {nom} » : la première colonne ({premiere_colonne}) doit précéder "
            f"la dernière colonne ({derniere_colonne})",
        )
    if derniere_colonne > valeurs["max_colonne"]:
        raise ZoneRefusee(
            "zone",
            f"« {nom} » : la dernière colonne ({derniere_colonne}) dépasse la "
            f"dernière colonne de valeurs "
            f"({get_column_letter(valeurs['max_colonne'])})",
        )

    plage = {
        "min_ligne": entete_ligne,
        "max_ligne": derniere,
        "min_colonne": premiere_colonne,
        "max_colonne": derniere_colonne,
    }
    return plage, entete_ligne


def apercu(grille: list[list], zone: dict | None) -> dict:
    """Haut de la zone : au plus `APERCU_LIGNES` et `APERCU_COLONNES` cellules.

    Les valeurs sont rendues par `texte`, sans arrondi ni conversion. Une
    cellule vide reste vide : il n'y a rien à afficher.
    """
    if zone is None:
        return {"premiere_ligne": None, "colonnes": [], "lignes": []}

    derniere_ligne = min(zone["max_ligne"], zone["min_ligne"] + APERCU_LIGNES - 1)
    derniere_colonne = min(
        zone["max_colonne"], zone["min_colonne"] + APERCU_COLONNES - 1
    )
    colonnes = [
        get_column_letter(j)
        for j in range(zone["min_colonne"], derniere_colonne + 1)
    ]
    contenu: list[dict] = []
    for numero in range(zone["min_ligne"], derniere_ligne + 1):
        index = numero - 1
        ligne = grille[index] if 0 <= index < len(grille) else []
        contenu.append(
            {
                "numero": numero,
                "cellules": [
                    texte(ligne[j - 1]) if 0 <= j - 1 < len(ligne) else ""
                    for j in range(zone["min_colonne"], derniere_colonne + 1)
                ],
            }
        )
    return {
        "premiere_ligne": zone["min_ligne"],
        "colonnes": colonnes,
        "lignes": contenu,
    }


def lire_fichier(
    fichier: str,
    feuille: str,
    correction: dict | None = None,
    dossier: str | Path | None = None,
) -> dict:
    """Feuille lue une seule fois : état affichable, grille brute, origine des dates.

    `etat` est ce que l'écran montre. `grille` et `epoch` servent aux modules
    qui ont besoin des valeurs brutes, comme le traitement des dates (T1.7) :
    le point de départ des numéros de série vient du classeur (décision 20).

    `correction` est le dictionnaire des cinq champs de `CHAMPS`. Sans lui, la
    détection propose ; avec lui, la zone demandée s'applique telle quelle et
    l'origine vaut `vous`.
    """
    dossier = Path(dossier) if dossier is not None else config.FICHIERS_DIR
    chemin = _chemin(fichier, dossier)

    # `lister_feuilles` porte les refus nommés de T1.4 (taille, protégé, corrompu)
    # et la liste des feuilles ; `lire_feuille` lit celle que l'utilisateur a
    # choisie. Un nom absent est refusé avec la liste réelle des feuilles.
    noms = [f["nom"] for f in lister_feuilles(chemin)["feuilles"]]
    lu = lire_feuille(chemin, feuille)
    if lu is None:
        raise ZoneRefusee(
            "feuille",
            f"« {fichier} » : la feuille « {feuille} » n'existe pas "
            f"(feuilles du classeur : {', '.join(noms)})",
        )

    options = {
        "dimensions_excel": lu["dimensions"],
        "fusions": lu["fusions"],
        "nom": lu["nom"],
        "etat": lu["etat"],
        "formules": lu["formules"],
    }
    if correction is None:
        etat = detecter_feuille(lu["grille"], **options)
        origine = "détection"
    else:
        plage, entete_ligne = valider_zone(
            correction, zone_utilisee(lu["grille"]), fichier
        )
        etat = detecter_feuille(
            lu["grille"], entete_ligne=entete_ligne, plage=plage, **options
        )
        origine = "vous"

    etat["origine"] = origine
    etat["apercu"] = apercu(lu["grille"], etat["zone_utilisee"])
    return {"etat": etat, "grille": lu["grille"], "epoch": lu["epoch"]}


def etat_feuille(
    fichier: str,
    feuille: str,
    correction: dict | None = None,
    dossier: str | Path | None = None,
) -> dict:
    """État de la feuille choisie : détection, ou zone corrigée par l'utilisateur."""
    lu = lire_fichier(fichier, feuille, correction=correction, dossier=dossier)
    return lu["etat"]
