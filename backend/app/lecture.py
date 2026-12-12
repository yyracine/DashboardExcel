#!/usr/bin/env python3
"""Lecture commune des valeurs d'une cellule — une seule règle pour tout le produit.

Ces quatre fonctions ont d'abord été écrites deux fois, dans `detection.py` et
dans `profilage.py`. Deux copies, c'est deux occasions de diverger : la
première lisait un décimal avec six chiffres (`1859.12`), la seconde avec tous
ses chiffres (`1859.1157652102197`). Ce module ne garde qu'une version, celle
qui n'invente aucun chiffre.

Ce que ces fonctions font : lire. Ce qu'elles ne font pas : convertir, corriger,
trier ou classer. Le classement par type appartient à `profilage.py` ; la
détection de zone et d'en-tête appartient à `detection.py`.

- `texte` est la forme affichable d'une valeur, telle quelle ;
- `est_vide` dit si la cellule ne porte rien (l'espace seul ne compte pas) ;
- `sans_accents` et `normaliser` donnent une forme comparable, pour rapprocher
  deux écritures d'un même libellé sans toucher à la valeur d'origine ;
- `valeur` lit une cellule par ses coordonnées de feuille, `None` hors grille.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import Any, Sequence


def sans_accents(mot: str) -> str:
    """Mot sans accents, pour comparer deux écritures du même libellé."""
    return "".join(
        c for c in unicodedata.normalize("NFD", mot) if unicodedata.category(c) != "Mn"
    )


def texte(valeur: Any) -> str:
    """Forme affichable d'une valeur, sans jamais la modifier.

    Un décimal s'affiche avec `repr`, c'est-à-dire la forme la plus courte qui
    relit exactement la même valeur. Afficher `1859.12` pour
    `1859.1157652102197` cacherait les décimales du fichier, ce que la règle
    « ne rien inventer » interdit.
    """
    if valeur is None:
        return ""
    if isinstance(valeur, bool):
        return "vrai" if valeur else "faux"
    if isinstance(valeur, (datetime, date)):
        return valeur.strftime("%d/%m/%Y")
    if isinstance(valeur, float):
        return repr(valeur)
    return str(valeur)


def est_vide(valeur: Any) -> bool:
    """Vide au sens d'Excel : rien, ou des espaces seulement."""
    return valeur is None or (isinstance(valeur, str) and valeur.strip() == "")


def normaliser(valeur_lue: Any) -> str:
    """Forme comparable : casse, accents et espaces ne comptent pas."""
    return re.sub(r"\s+", " ", sans_accents(texte(valeur_lue)).lower()).strip()


def valeur(grille: Sequence[Sequence[Any]], ligne: int, colonne: int) -> Any:
    """Valeur d'une cellule par ses coordonnées de feuille, 1 pour la première.

    Hors de la grille, la cellule n'existe pas : le résultat est `None`. Une
    lecture ne fabrique jamais de valeur.
    """
    index = ligne - 1
    if not 0 <= index < len(grille):
        return None
    contenu = grille[index]
    return contenu[colonne - 1] if 0 <= colonne - 1 < len(contenu) else None
