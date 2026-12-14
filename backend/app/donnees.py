#!/usr/bin/env python3
"""Lecture d'un dataset avec son contrat — tâche T1.13.

Le contrat de dataset dit ce que l'application sait du fichier : la feuille, la
zone, et pour chaque colonne son intitulé, son type, son rôle et sa règle de
dates. Ce module s'en sert pour relire le classeur **sans redétecter la zone** :

- la feuille et la zone viennent du contrat, telles quelles ;
- la ligne d'en-tête est la seule ligne de la zone où **tous** les intitulés du
  contrat se retrouvent (un en-tête sur deux lignes est accepté) ; aucune
  ligne, ou deux, est un refus nommé ;
- une colonne sans intitulé est nommée par sa lettre dans le contrat ; elle est
  retrouvée par cette lettre, sur une cellule d'en-tête vide ;
- les lignes écartées du contrat ne sont pas lues ; une ligne écartée hors des
  données est refusée ;
- une colonne qui porte `regle_dates` est convertie par `dates.convertir` : une
  date ambiguë répondue devient une date, une valeur non convertible reste
  telle quelle avec sa raison (aucune correction).

Rien n'est inventé : le module ne devine pas une ligne d'en-tête, il la
retrouve ; il ne remplit pas une valeur manquante ; il ne modifie pas le
fichier. Une colonne du fichier qui n'est pas dans le contrat et qui porte des
valeurs n'est pas lue, et elle est nommée dans `colonnes_hors_contrat`.

Usage :

    from backend.app.donnees import lire_contrat

    donnees = lire_contrat(contrat, dossier="corpus/phase-0/kit-de-depart")
"""

from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

from openpyxl.utils import column_index_from_string, get_column_letter

from backend.app.contrat import ContratInvalide, valider_contrat
from backend.app.dates import convertir
from backend.app.ecran import lire_fichier
from backend.app.importation import FichierRefuse
from backend.app.lecture import est_vide, normaliser, texte, valeur

RE_ZONE = re.compile(r"^([A-Z]{1,3})([1-9][0-9]*):([A-Z]{1,3})([1-9][0-9]*)$")
RE_LETTRE = re.compile(r"^[A-Z]{1,3}$")


# --------------------------------------------------------------------------
# Zone et ligne d'en-tête : ce que le contrat dit, et ce que le fichier porte
# --------------------------------------------------------------------------

def _bornes(zone: str) -> dict:
    """Bornes numériques d'une référence de zone (`A1:G20`).

    `valider_contrat` a déjà vérifié la forme ; la garde reste pour un appel
    direct, avec le même refus que le schéma.
    """
    trouve = RE_ZONE.match(str(zone))
    if trouve is None:
        raise ContratInvalide(
            [f"contrat.source.zone : {zone!r} n'est pas une référence Excel"]
        )
    debut, haut, fin, bas = trouve.groups()
    bornes = {
        "min_ligne": int(haut),
        "max_ligne": int(bas),
        "min_colonne": column_index_from_string(debut),
        "max_colonne": column_index_from_string(fin),
    }
    if (
        bornes["min_ligne"] > bornes["max_ligne"]
        or bornes["min_colonne"] > bornes["max_colonne"]
    ):
        raise ContratInvalide(
            [f"contrat.source.zone : {zone!r} n'est pas une zone lisible"]
        )
    return bornes


def _cellule(grille: Sequence[Sequence[Any]], ligne: int, colonne: int) -> str:
    """Forme comparable du texte d'une cellule d'en-tête."""
    return normaliser(texte(valeur(grille, ligne, colonne)))


def _chercher(
    grille: Sequence[Sequence[Any]],
    ligne: int,
    bornes: dict,
    nom: str,
    pris: dict[int, str],
) -> tuple[int | None, str | None]:
    """Colonne de la ligne qui porte cet intitulé, ou la raison de ne pas la trouver.

    L'intitulé l'emporte sur la lettre. Une colonne sans intitulé est nommée
    par sa lettre dans le contrat : elle se retrouve par cette lettre, et
    seulement sur une cellule d'en-tête vide. Deux colonnes candidates, ou une
    lettre qui désigne une autre colonne que le texte, sont un refus : le
    contrat ne dit pas laquelle lire.
    """
    cible = normaliser(nom)
    textes = [
        index
        for index in range(bornes["min_colonne"], bornes["max_colonne"] + 1)
        if index not in pris and _cellule(grille, ligne, index) == cible
    ]
    lettre: int | None = None
    if RE_LETTRE.match(nom):
        index = column_index_from_string(nom)
        if (
            bornes["min_colonne"] <= index <= bornes["max_colonne"]
            and index not in pris
            and est_vide(valeur(grille, ligne, index))
        ):
            lettre = index

    if lettre is not None and textes and lettre not in textes:
        return None, (
            f"« {nom} » peut désigner la colonne {nom} sans intitulé ou la "
            f"colonne {get_column_letter(textes[0])} qui porte ce texte : le "
            "contrat ne dit pas laquelle lire"
        )
    if len(textes) > 1:
        lettres = ", ".join(get_column_letter(index) for index in textes)
        return None, (
            f"la ligne {ligne} porte « {nom} » dans plusieurs colonnes ({lettres}) : "
            "le contrat ne dit pas laquelle lire"
        )
    if textes:
        return textes[0], None
    return lettre, None


def _correspondance(
    grille: Sequence[Sequence[Any]],
    ligne: int,
    bornes: dict,
    colonnes: Sequence[dict],
    exclues: set[int],
) -> tuple[dict[str, int] | None, int, bool, str | None]:
    """Colonnes du contrat retrouvées à partir de cette ligne, et où.

    Un en-tête peut tenir sur **deux** lignes (tâche T1.6, matériel de fusion) :
    un intitulé absent de la ligne est cherché sur la suivante. Le résultat dit
    combien d'intitulés la ligne porte elle-même (`dessus`), pour préférer la
    vraie ligne d'en-tête à la ligne vide qui la précède, et si un second
    niveau a servi.

    Une correspondance est complète, jamais partielle : une ligne qui ne porte
    que la moitié des intitulés n'est pas l'en-tête du contrat.
    """
    pris: dict[int, str] = {}
    trouve: dict[str, int] = {}
    dessus = 0
    deux = False
    for colonne in colonnes:
        nom = str(colonne["nom"])
        index, motif = _chercher(grille, ligne, bornes, nom, pris)
        if index is not None:
            dessus += 1
        elif motif:
            return None, 0, False, motif
        else:
            suite = ligne + 1
            if suite > bornes["max_ligne"] or suite in exclues:
                return None, 0, False, None
            index, motif = _chercher(grille, suite, bornes, nom, pris)
            if index is None:
                return None, 0, False, motif
            deux = True
        pris[index] = nom
        trouve[str(colonne["intitule"])] = index
    if dessus == 0:
        return None, 0, False, None
    return trouve, dessus, deux, None


def _entete(
    grille: Sequence[Sequence[Any]],
    bornes: dict,
    colonnes: Sequence[dict],
    exclues: Sequence[int],
) -> tuple[int, dict[str, int], bool]:
    """Ligne d'en-tête du contrat, colonne de chaque intitulé, et deux niveaux.

    Le contrat ne porte pas le numéro de la ligne d'en-tête : il est retrouvé
    par les intitulés, jamais deviné. Une ligne écartée (en-tête répété dans le
    corps) n'est jamais candidate. Entre plusieurs lignes possibles, celle qui
    porte le plus d'intitulés elle-même gagne ; deux lignes à égalité sont un
    refus qui les nomme.
    """
    hors = set(exclues)
    essais: list[tuple[int, int, bool, dict[str, int]]] = []
    raison: str | None = None
    for ligne in range(bornes["min_ligne"], bornes["max_ligne"] + 1):
        if ligne in hors:
            continue
        correspondance, dessus, deux, motif = _correspondance(
            grille, ligne, bornes, colonnes, hors
        )
        if correspondance is None:
            raison = raison or motif
            continue
        essais.append((dessus, ligne, deux, correspondance))

    if not essais:
        noms = ", ".join(f"« {colonne['nom']} »" for colonne in colonnes)
        raise FichierRefuse(
            "entete",
            f"aucune ligne de {bornes['min_ligne']} à {bornes['max_ligne']} ne "
            f"porte les intitulés du contrat ({noms})"
            + (f" ; {raison}" if raison else ""),
        )
    meilleur = max(dessus for dessus, _, _, _ in essais)
    retenus = [essai for essai in essais if essai[0] == meilleur]
    if len(retenus) > 1:
        lignes = ", ".join(str(ligne) for _, ligne, _, _ in retenus)
        raise FichierRefuse(
            "entete",
            f"les lignes {lignes} portent toutes les intitulés du contrat : le "
            "contrat ne dit pas laquelle est l'en-tête",
        )
    _, ligne, deux, correspondance = retenus[0]
    return ligne, correspondance, deux


# --------------------------------------------------------------------------
# Lecture : les lignes de données, dates converties par la règle du contrat
# --------------------------------------------------------------------------

def _numeros(
    ligne_entete: int, bornes: dict, exclues: Sequence[int], deux_niveaux: bool
) -> list[int]:
    """Numéros des lignes de données, sans les lignes écartées du contrat.

    Une ligne écartée hors de la zone de données est refusée : elle ne
    disparaîtrait pas pour la raison que le contrat croit.
    """
    # Un en-tête sur deux lignes : les données commencent après la seconde.
    premiere = ligne_entete + (2 if deux_niveaux else 1)
    derniere = bornes["max_ligne"]
    for numero in exclues:
        if not premiere <= numero <= derniere:
            raise FichierRefuse(
                "ligne",
                f"la ligne {numero} exclue par le contrat sort des données "
                f"({premiere} à {derniere})",
            )
    hors = set(exclues)
    numeros = [numero for numero in range(premiere, derniere + 1) if numero not in hors]
    if not numeros:
        raise FichierRefuse(
            "donnees", f"aucune ligne de données sous l'en-tête (ligne {ligne_entete})"
        )
    return numeros


def _colonne_lue(
    colonne: dict,
    valeurs: Sequence[Any],
    numeros: Sequence[int],
    epoch: datetime,
) -> tuple[list[Any], list[dict], list[dict]]:
    """Valeurs de la colonne, conversions et valeurs laissées telles quelles.

    Sans `regle_dates`, la valeur est rendue telle quelle. Avec une règle, c'est
    `dates.convertir` qui décide, et une valeur qu'il ne convertit pas garde sa
    forme d'origine et porte sa raison.
    """
    regle = colonne.get("regle_dates")
    if not regle:
        return list(valeurs), [], []

    converties: list[Any] = []
    conversions: list[dict] = []
    restantes: list[dict] = []
    for numero, brute in zip(numeros, valeurs):
        # Une vraie date, un booléen ou une valeur d'un autre type n'est pas
        # une conversion : la valeur reste telle quelle, sans raison inventée.
        if (
            est_vide(brute)
            or isinstance(brute, bool)
            or not isinstance(brute, (str, int, float))
        ):
            converties.append(brute)
            continue
        jour, motif = convertir(brute, epoch, regle)
        if jour is None:
            converties.append(brute)
            restantes.append(
                {
                    "colonne": colonne["intitule"],
                    "ligne": numero,
                    "valeur": texte(brute),
                    "raison": motif,
                }
            )
        else:
            converties.append(jour)
            conversions.append(
                {
                    "colonne": colonne["intitule"],
                    "ligne": numero,
                    "avant": texte(brute),
                    "apres": jour.strftime("%d/%m/%Y"),
                    "regle": motif,
                }
            )
    return converties, conversions, restantes


def _hors_contrat(
    grille: Sequence[Sequence[Any]],
    bornes: dict,
    numeros: Sequence[int],
    pris: dict[str, int],
) -> list[str]:
    """Colonnes du fichier qui portent des valeurs mais ne sont pas lues.

    Une colonne vide n'est pas nommée : rien n'est perdu. Une colonne qui porte
    une valeur et sort du contrat est nommée, parce que sa donnée ne sera pas
    lue.
    """
    utilisees = set(pris.values())
    dehors: list[str] = []
    for index in range(bornes["min_colonne"], bornes["max_colonne"] + 1):
        if index in utilisees:
            continue
        if any(not est_vide(valeur(grille, numero, index)) for numero in numeros):
            dehors.append(get_column_letter(index))
    return dehors


def lire_contrat(contrat: dict, dossier: str | Path | None = None) -> dict:
    """Lit le classeur avec son contrat : lignes de données et dates converties.

    Le contrat est validé avant toute lecture : un contrat incomplet ne décrit
    aucun dataset. La feuille et la zone viennent du contrat ; la ligne
    d'en-tête est retrouvée par les intitulés (`_entete`). Chaque ligne rendue
    est un dictionnaire `intitulé → valeur`, dans l'ordre des lignes du fichier.
    """
    problemes = valider_contrat(contrat)
    if problemes:
        raise ContratInvalide(problemes)

    source = contrat["source"]
    lu = lire_fichier(source["fichier"], source["feuille"], dossier=dossier)
    grille, epoch = lu["grille"], lu["epoch"]
    bornes = _bornes(source["zone"])
    ligne_entete, colonnes, deux_niveaux = _entete(
        grille, bornes, contrat["colonnes"], contrat["lignes_exclues"]
    )
    numeros = _numeros(
        ligne_entete, bornes, contrat["lignes_exclues"], deux_niveaux
    )

    valeurs: dict[str, list[Any]] = {}
    conversions: list[dict] = []
    restantes: list[dict] = []
    for colonne in contrat["colonnes"]:
        index = colonnes[str(colonne["intitule"])]
        brutes = [valeur(grille, numero, index) for numero in numeros]
        lues, converties, laissees = _colonne_lue(colonne, brutes, numeros, epoch)
        valeurs[str(colonne["intitule"])] = lues
        conversions.extend(converties)
        restantes.extend(laissees)

    dehors = _hors_contrat(grille, bornes, numeros, colonnes)
    alertes: list[str] = []
    if dehors:
        alertes.append(
            f"{len(dehors)} colonne(s) du fichier hors du contrat : "
            f"{', '.join(dehors)} — elles ne sont pas lues"
        )
    if restantes:
        alertes.append(
            f"{len(restantes)} valeur(s) laissée(s) telle(s) quelle(s) : les "
            "raisons sont dans `restantes`"
        )

    return {
        "fichier": source["fichier"],
        "feuille": source["feuille"],
        "zone": source["zone"],
        "entete_ligne": ligne_entete,
        "premiere_ligne": numeros[0],
        "derniere_ligne": numeros[-1],
        "nb_lignes": len(numeros),
        "colonnes": [str(colonne["intitule"]) for colonne in contrat["colonnes"]],
        "lignes": [
            {
                intitule: valeurs[intitule][position]
                for intitule in valeurs
            }
            for position in range(len(numeros))
        ],
        "conversions": conversions,
        "restantes": restantes,
        "colonnes_hors_contrat": dehors,
        "alertes": alertes,
    }
