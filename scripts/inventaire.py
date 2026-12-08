#!/usr/bin/env python3
"""Inventaire du corpus Excel — tâche T0.6 (phase 0).

Ce script est un OUTIL DE DIAGNOSTIC. Il décrit ce qu'il observe dans chaque
classeur et signale ses doutes ; il ne corrige rien, ne convertit rien et
n'écrit jamais dans les dossiers analysés.

Il ne lit ni les fiches, ni le manifeste, ni le README du kit : tout ce qu'il
affirme vient de l'analyse des classeurs eux-mêmes. Un fichier inconnu est
traité exactement comme un fichier connu.

Les formules sont lues par la valeur qu'Excel a calculée et enregistrée. Une
formule sans valeur enregistrée n'est jamais comptée comme une cellule vide :
elle est signalée avec ses coordonnées.

Un classeur déclaré en système de dates 1904 est signalé : ses dates ont quatre
ans d'écart avec le système 1900 dès qu'un outil ignore ce drapeau, sans aucune
erreur visible.

Usage :
    python scripts/inventaire.py
    python scripts/inventaire.py --dossier corpus/phase-0/kit-de-depart
    python scripts/inventaire.py --sortie rapports/mon-rapport.md
"""

from __future__ import annotations

import argparse
import csv
import io
import os
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path
from typing import Any, Sequence

try:
    import openpyxl
    from openpyxl.utils import get_column_letter
except ImportError:
    sys.exit(
        "openpyxl est absent. Installez les dépendances avant de lancer l'inventaire :\n"
        "  .venv/Scripts/python -m pip install -r requirements.txt"
    )


# --------------------------------------------------------------------------
# Constantes
# --------------------------------------------------------------------------

EXTENSIONS_LUES = {".xlsx", ".xlsm", ".csv"}
EXTENSIONS_NON_LUES = {
    ".xls": "format 97-2003 : openpyxl ne le lit pas (dépendance à décider en phase 1)",
}


def est_verrou_excel(chemin: Path) -> bool:
    """Vrai pour le fichier de verrou qu'Excel pose à côté d'un classeur ouvert.

    `~$budget.xlsx` porte l'extension d'un classeur mais n'en est pas un :
    Excel le verrouille tant qu'il est ouvert, et il ne contient aucune donnée.
    L'analyser ferait échouer la lecture et gonflerait le corpus d'un faux
    fichier. Le nommer dans le rapport serait du bruit, pas une alerte.
    """
    return chemin.name.startswith("~$")

# Lecture du CSV : rien n'est choisi en silence. Chaque hypothèse est écrite
# dans le rapport avec sa raison, et son incertitude quand il y en a une.
SEPARATEURS_CANDIDATS = (";", ",", "\t", "|")
LIGNES_ECHANTILLON = 50

LIGNES_CANDIDATES_ENTETE = 25
LIGNES_REGARD_DESSOUS = 50

RE_TOTAL = re.compile(
    r"^(sous[\s-]?total(?:ux)?|total(?: general)?|totaux?|sommes?|moyennes?)\b"
)
RE_JJMM = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$")
RE_JJMM_TIRET = re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{2,4})$")
RE_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
RE_JOUR_MOIS = re.compile(r"^(\d{1,2})\s+([a-z]+)\s+(\d{4})$")
RE_MOIS_ANNEE = re.compile(r"^([a-z]+)\s+(\d{4})$")

MOIS_FR = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
}

VALEURS_ABSENTES = {"", "-", "n/a", "n/d", "na", "nd", "non renseigne", "inconnu"}

TYPES_LISIBLES = {
    "vide": "vide",
    "entier": "entier",
    "decimal": "décimal",
    "date": "date",
    "booleen": "booléen",
    "texte": "texte",
    "mixte": "mixte",
    "autre": "autre",
    "non calculee": "non calculée",
}


# --------------------------------------------------------------------------
# Lecture des valeurs (aucune correction, aucune conversion des données)
# --------------------------------------------------------------------------

def sans_accents(mot: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", mot) if unicodedata.category(c) != "Mn"
    )


def texte(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, bool):
        return "vrai" if v else "faux"
    if isinstance(v, (datetime, date)):
        return v.strftime("%d/%m/%Y")
    if isinstance(v, float):
        return f"{v:g}"
    return str(v)


def est_vide(v: Any) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "")


def normaliser(v: Any) -> str:
    """Forme comparable d'une valeur : minuscules, sans accents, espaces réduits."""
    return re.sub(r"\s+", " ", sans_accents(texte(v)).lower()).strip()


def nombre(v: Any) -> float | None:
    """Interprète une valeur comme un nombre, sans jamais modifier la donnée.

    Sert uniquement à dire « ce texte est un nombre déguisé », jamais à le convertir.
    """
    if isinstance(v, bool) or v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if not isinstance(v, str):
        return None
    t = v.replace("\u00a0", " ").replace("\u202f", " ").strip()
    if normaliser(t) in VALEURS_ABSENTES:
        return None
    negatif = t.startswith("(") and t.endswith(")")
    if negatif:
        t = t[1:-1]
    facteur = 1.0
    bas = t.lower().replace(" ", "")
    if bas.endswith("k€") or bas.endswith("keur"):
        facteur = 1000.0
        t = t[: t.lower().rfind("k")]
    t = t.replace("€", "").replace("%", "").replace(" ", "").replace(",", ".")
    try:
        valeur = float(t) * facteur
    except ValueError:
        return None
    return -valeur if negatif else valeur


def date_texte(v: Any) -> tuple[date, bool] | None:
    """Interprète une date écrite en texte.

    Le second booléen dit si jour et mois sont indiscernables (les deux ≤ 12) :
    c'est une ambiguïté à signaler, jamais à trancher.
    """
    if not isinstance(v, str):
        return None
    t = normaliser(v)
    m = RE_ISO.match(t)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3))), False
        except ValueError:
            return None
    for motif in (RE_JJMM, RE_JJMM_TIRET):
        m = motif.match(t)
        if m:
            jour, mois, annee = int(m.group(1)), int(m.group(2)), int(m.group(3))
            if annee < 100:
                annee += 2000
            try:
                valeur = date(annee, mois, jour)
            except ValueError:
                return None
            ambigu = jour <= 12 and mois <= 12 and jour != mois
            return valeur, ambigu
    m = RE_JOUR_MOIS.match(t)
    if m:
        mois = MOIS_FR.get(m.group(2))
        if mois:
            try:
                return date(int(m.group(3)), mois, int(m.group(1))), False
            except ValueError:
                return None
    m = RE_MOIS_ANNEE.match(t)
    if m:
        mois = MOIS_FR.get(m.group(1))
        if mois:
            try:
                return date(int(m.group(2)), mois, 1), False
            except ValueError:
                return None
    return None


def type_simple(v: Any) -> str:
    if est_vide(v):
        return "vide"
    if isinstance(v, bool):
        return "booleen"
    if isinstance(v, (datetime, date)):
        return "date"
    if isinstance(v, int):
        return "entier"
    if isinstance(v, float):
        return "decimal"
    if isinstance(v, str):
        return "texte"
    return "autre"


# --------------------------------------------------------------------------
# Détection de la ligne d'en-tête (heuristique annoncée comme telle)
# --------------------------------------------------------------------------

def _lignes_avec_fusion_horizontale(plages: Sequence[Any]) -> set[int]:
    return {p.min_row for p in plages if p.min_row == p.max_row}


def _remplissage_median(rows: Sequence[Sequence[Any]], debut: int) -> float:
    comptes = sorted(
        sum(1 for v in rows[i] if not est_vide(v))
        for i in range(debut, min(debut + 30, len(rows)))
        if any(not est_vide(v) for v in rows[i])
    )
    if not comptes:
        return 0.0
    return float(comptes[len(comptes) // 2])


def detecter_entete(
    rows: Sequence[Sequence[Any]], lignes_fusionnees: set[int]
) -> dict | None:
    """Propose une ligne d'en-tête, avec un score et des candidats concurrents.

    Cinq indices, tous calculés sur les valeurs : la ligne est majoritairement du
    texte, ses valeurs sont distinctes, elle a des données en dessous, le type
    change entre la ligne et les données, et ses valeurs ne réapparaissent pas
    dans la colonne en dessous (un en-tête ne se répète pas comme une donnée).
    Aucune règle ne dépend d'un nom de fichier.
    """
    candidats: list[dict] = []
    limite = min(len(rows), LIGNES_CANDIDATES_ENTETE)
    # Signature de chaque ligne : sert à ne pas compter un en-tête répété comme
    # une donnée qui reprend le nom de la colonne.
    fenetre = min(len(rows), LIGNES_CANDIDATES_ENTETE + LIGNES_REGARD_DESSOUS + 1)
    signatures = [tuple(normaliser(v) for v in ligne) for ligne in rows[:fenetre]]

    for idx in range(limite):
        ligne = rows[idx]
        cellules = [(j, v) for j, v in enumerate(ligne) if not est_vide(v)]
        if len(cellules) < 2:
            continue
        textes = [v for _, v in cellules if isinstance(v, str)]
        ratio_texte = len(textes) / len(cellules)
        if ratio_texte < 0.6:
            continue

        taux_unicite = len({normaliser(v) for _, v in cellules}) / len(cellules)

        # Présence de données en dessous : on ignore les colonnes qui n'ont
        # aucune valeur plus bas (colonnes vides, pas une preuve d'en-tête).
        colonnes_avec_donnees = 0
        colonnes_remplies_dessous = 0
        for j, _ in cellules:
            dessous = [
                rows[k][j]
                for k in range(idx + 1, len(rows))
                if j < len(rows[k]) and not est_vide(rows[k][j])
            ]
            if not dessous:
                continue
            colonnes_avec_donnees += 1
            if any(
                j < len(rows[k]) and not est_vide(rows[k][j])
                for k in range(idx + 1, min(idx + 6, len(rows)))
            ):
                colonnes_remplies_dessous += 1
        taux_dessous = (
            colonnes_remplies_dessous / colonnes_avec_donnees
            if colonnes_avec_donnees
            else 0.0
        )

        bascules, colonnes_texte = 0, 0
        for j, v in cellules:
            if not isinstance(v, str):
                continue
            colonnes_texte += 1
            dessous = [
                rows[k][j]
                for k in range(idx + 1, min(idx + 21, len(rows)))
                if j < len(rows[k]) and not est_vide(rows[k][j])
            ]
            if dessous and sum(1 for x in dessous if not isinstance(x, str)) / len(dessous) >= 0.6:
                bascules += 1
        taux_bascule = bascules / colonnes_texte if colonnes_texte else 0.0

        repetitions = 0
        for j, v in cellules:
            cible = normaliser(v)
            if any(
                j < len(rows[k])
                and normaliser(rows[k][j]) == cible
                and signatures[k] != signatures[idx]
                for k in range(idx + 1, min(idx + 1 + LIGNES_REGARD_DESSOUS, len(rows)))
            ):
                repetitions += 1
        taux_non_repetition = 1 - repetitions / len(cellules)

        score = (
            0.25 * ratio_texte
            + 0.15 * taux_unicite
            + 0.25 * taux_dessous
            + 0.15 * taux_bascule
            + 0.20 * taux_non_repetition
        )
        candidats.append(
            {
                "ligne": idx + 1,
                "score": score,
                "nb_cellules": len(cellules),
                "taux_bascule": taux_bascule,
                "taux_non_repetition": taux_non_repetition,
            }
        )

    if not candidats:
        return None

    candidats.sort(key=lambda c: (-c["score"], c["ligne"]))
    meilleur = candidats[0]
    niveaux = [meilleur["ligne"]]
    deux_niveaux = False

    # En-tête sur deux niveaux : la ligne voisine ressemble aussi à un en-tête.
    # Indices : elle est sous un groupe fusionné, ou bien elle est nettement
    # moins remplie que les lignes de données (médiane du bloc).
    mediane = _remplissage_median(rows, meilleur["ligne"])
    voisine_dessous = next(
        (c for c in candidats if c["ligne"] == meilleur["ligne"] + 1), None
    )
    voisine_dessus = next(
        (c for c in candidats if c["ligne"] == meilleur["ligne"] - 1), None
    )
    if (
        voisine_dessous
        and voisine_dessous["score"] >= 0.6
        and (
            meilleur["ligne"] in lignes_fusionnees
            or (mediane and voisine_dessous["nb_cellules"] <= 0.5 * mediane)
        )
    ):
        deux_niveaux = True
        niveaux = [meilleur["ligne"], voisine_dessous["ligne"]]
    elif (
        voisine_dessus
        and voisine_dessus["score"] >= 0.6
        and (
            voisine_dessus["ligne"] in lignes_fusionnees
            or (mediane and voisine_dessus["nb_cellules"] <= 0.5 * mediane)
        )
    ):
        deux_niveaux = True
        niveaux = [voisine_dessus["ligne"], meilleur["ligne"]]

    # Confiance : ce qui compte, c'est ce qui se trouve AU-DESSUS de la ligne
    # retenue (une ligne de données en dessous n'est pas un concurrent sérieux).
    au_dessus = [c for c in candidats if c["ligne"] < meilleur["ligne"]]
    ecart = meilleur["score"] - (au_dessus[0]["score"] if au_dessus else 0.0)
    suivant = next(
        (c for c in candidats if c["ligne"] == meilleur["ligne"] + 1),
        None,
    )
    if deux_niveaux:
        confiance = "à vérifier"
    elif meilleur["score"] >= 0.72 and ecart >= 0.12 and not (
        suivant and suivant["score"] >= meilleur["score"] - 0.10
    ):
        confiance = "fiable"
    elif meilleur["score"] >= 0.55:
        confiance = "à vérifier"
    else:
        confiance = "ambigu"

    return {
        "ligne": niveaux[0],
        "niveaux": niveaux,
        "deux_niveaux": deux_niveaux,
        "score": meilleur["score"],
        "confiance": confiance,
        "candidats": candidats[:3],
    }


# --------------------------------------------------------------------------
# Classement des lignes : vides, totaux, en-têtes répétés, données retenues
# --------------------------------------------------------------------------

def classer_lignes(
    rows: Sequence[Sequence[Any]],
    entete: dict | None,
    formules: set[tuple[int, int]] | None = None,
) -> dict:
    formules = formules or set()
    fin_entete = entete["niveaux"][-1] if entete else 0
    reference = (
        tuple(normaliser(v) for v in rows[entete["ligne"] - 1]) if entete else None
    )
    nb_colonnes_entete = (
        sum(1 for v in rows[entete["ligne"] - 1] if not est_vide(v)) if entete else 0
    )

    vides: list[int] = []
    totaux: list[tuple[int, str]] = []
    repetees: list[int] = []
    retenues: list[int] = []

    for i in range(fin_entete, len(rows)):
        ligne = rows[i]
        numero = i + 1
        cellules = [v for v in ligne if not est_vide(v)]
        # Une formule sans valeur calculée n'est pas une cellule vide : sans
        # cette distinction, la ligne disparaîtrait dans « lignes vides » et
        # ses formules ne seraient jamais signalées.
        a_une_formule = any((numero, j + 1) in formules for j in range(len(ligne)))
        if not cellules and not a_une_formule:
            vides.append(numero)
            continue
        if reference is not None and tuple(normaliser(v) for v in ligne) == reference:
            repetees.append(numero)
            continue
        libelle = next(
            (v for v in cellules if isinstance(v, str) and RE_TOTAL.match(normaliser(v))),
            None,
        )
        if libelle is not None and len(cellules) <= max(2, nb_colonnes_entete - 1):
            totaux.append((numero, texte(libelle)))
            continue
        retenues.append(numero)

    return {
        "vides": vides,
        "totaux": totaux,
        "repetees": repetees,
        "retenues": retenues,
        "fin_entete": fin_entete,
    }


# --------------------------------------------------------------------------
# Fusions
# --------------------------------------------------------------------------

def analyser_fusions(rows: Sequence[Sequence[Any]], plages: Sequence[Any], fin_entete: int) -> dict:
    """Distingue les fusions d'en-tête (titre, groupe) des fusions de données."""
    en_tete: list[str] = []
    horizontales: list[str] = []
    verticales: dict[int, dict] = defaultdict(
        lambda: {"blocs": 0, "cellules": 0, "valeurs": set()}
    )

    for plage in plages:
        if plage.max_row <= fin_entete:
            en_tete.append(str(plage))
            continue
        if plage.min_row == plage.max_row:
            horizontales.append(str(plage))
            continue
        colonne = plage.min_col
        valeur = rows[plage.min_row - 1][colonne - 1] if plage.min_row - 1 < len(rows) else None
        entree = verticales[colonne]
        entree["blocs"] += 1
        entree["cellules"] += plage.max_row - plage.min_row + 1
        entree["valeurs"].add(normaliser(valeur))

    return {
        "total": len(plages),
        "en_tete": en_tete,
        "horizontales": horizontales,
        "verticales": dict(verticales),
    }


# --------------------------------------------------------------------------
# Profil des colonnes
# --------------------------------------------------------------------------

def intitule_colonne(rows: Sequence[Sequence[Any]], entete: dict | None, j: int) -> str:
    """Intitulé sur un ou deux niveaux, sans jamais inventer de texte."""
    if entete is None:
        return ""
    morceaux: list[str] = []
    for ligne in entete["niveaux"]:
        valeur = rows[ligne - 1][j] if j < len(rows[ligne - 1]) else None
        if not est_vide(valeur):
            libelle = texte(valeur).strip()
            if libelle and libelle not in morceaux:
                morceaux.append(libelle)
    return " > ".join(morceaux)


def _exemples(lignes_valeurs: Sequence[tuple[int, Any]], limite: int = 4) -> str:
    return ", ".join(
        f"ligne {n} « {texte(v)} »" for n, v in lignes_valeurs[:limite]
    )


def _liste_courte(valeurs: Sequence[Any], limite: int = 10) -> str:
    """Liste lisible, tronquée sans mentir sur ce qui suit."""
    liste = ", ".join(str(v) for v in valeurs[:limite])
    return liste + ("…" if len(valeurs) > limite else "")


def profiler_colonnes(
    rows: Sequence[Sequence[Any]],
    entete: dict | None,
    retenues: Sequence[int],
    nb_colonnes: int,
    formules: set[tuple[int, int]] | None = None,
) -> list[dict]:
    formules = formules or set()
    colonnes: list[dict] = []

    for j in range(nb_colonnes):
        valeurs = [(i, rows[i - 1][j]) for i in retenues if j < len(rows[i - 1])]
        remplies = [(i, v) for i, v in valeurs if not est_vide(v)]
        # Cellules qui contiennent une formule ET dont Excel n'a enregistré
        # aucune valeur : leur contenu est inconnu, pas vide. Une formule dont
        # la valeur est en cache est parfaitement connue, elle n'est pas
        # signalée : sinon chaque classeur normal serait couvert d'alertes.
        non_calculees = [
            i
            for i in retenues
            if (i, j + 1) in formules and est_vide(rows[i - 1][j])
        ]
        colonne = {
            "lettre": get_column_letter(j + 1),
            "intitule": intitule_colonne(rows, entete, j),
            "nb_valeurs": len(valeurs),
            "remplies": len(remplies),
            "non_calculees": len(non_calculees),
            "exemples_non_calculees": [
                f"{get_column_letter(j + 1)}{i}" for i in non_calculees[:3]
            ],
            # Complétude : seulement sur les cellules dont la valeur est connue.
            "connues": len(valeurs) - len(non_calculees),
            "distinctes": len({normaliser(v) for _, v in remplies}),
            "type": "vide",
            "alertes": [],
        }

        if not remplies:
            if non_calculees:
                colonne["type"] = "non calculee"
                colonne["alertes"].append(
                    f"{len(non_calculees)} cellule(s) de formule sans valeur calculée "
                    f"({', '.join(colonne['exemples_non_calculees'])}) : aucune valeur "
                    "n'est disponible, la colonne n'est pas vide pour autant"
                )
            else:
                colonne["alertes"].append("entièrement vide")
            colonnes.append(colonne)
            continue

        comptes = Counter(type_simple(v) for _, v in remplies)
        types_presents = set(comptes)
        if types_presents <= {"entier", "decimal"}:
            # Mélanger entiers et décimaux dans une colonne chiffrée n'est pas
            # une anomalie : c'est une colonne numérique.
            colonne["type"] = "entier" if types_presents == {"entier"} else "decimal"
        elif len(comptes) == 1:
            colonne["type"] = next(iter(comptes))
        else:
            colonne["type"] = "mixte"

        numeriques = [(i, v) for i, v in remplies if isinstance(v, (int, float)) and not isinstance(v, bool)]
        dates_reelles = [(i, v) for i, v in remplies if isinstance(v, (datetime, date))]
        textes = [(i, v) for i, v in remplies if isinstance(v, str)]

        nombres_texte = [(i, v) for i, v in textes if nombre(v) is not None]
        non_nombres = [(i, v) for i, v in textes if nombre(v) is None]
        dates_texte = [(i, v, r) for i, v in textes for r in [date_texte(v)] if r is not None]
        lignes_dates = {i for i, _, _ in dates_texte}
        non_dates = [(i, v) for i, v in textes if i not in lignes_dates]
        ambiguës = [(i, v) for i, v, (d, ambigu) in dates_texte if ambigu]
        series = [(i, v) for i, v in numeriques if isinstance(v, int) and 20000 <= v <= 80000]

        if non_calculees:
            colonne["alertes"].append(
                f"{len(non_calculees)} cellule(s) de formule sans valeur calculée "
                f"({', '.join(colonne['exemples_non_calculees'])}) : exclue(s) de la "
                "complétude, qui ne porte que sur les valeurs connues"
            )

        if colonne["type"] == "mixte":
            detail = ", ".join(
                f"{n} {TYPES_LISIBLES.get(t, t)}"
                for t, n in sorted(comptes.items(), key=lambda x: -x[1])
            )
            colonne["alertes"].append(f"types mélangés : {detail}")

        majoritairement_numerique = numeriques and len(numeriques) >= 0.6 * len(remplies)
        majoritairement_date = dates_reelles and len(dates_reelles) >= 0.6 * len(remplies)
        majoritairement_texte = textes and len(textes) >= 0.6 * len(remplies)

        # Colonne numérique contenant des nombres écrits en texte
        if majoritairement_numerique and nombres_texte:
            colonne["alertes"].append(
                f"{len(nombres_texte)} nombre(s) écrit(s) en texte : "
                f"{_exemples(nombres_texte)}"
            )
        # Colonne numérique contenant des valeurs non numériques
        if majoritairement_numerique and non_nombres:
            colonne["alertes"].append(
                f"{len(non_nombres)} valeur(s) non numérique(s) : {_exemples(non_nombres)}"
            )

        # Colonne de dates contenant des dates écrites en texte
        if majoritairement_date and dates_texte:
            exemples = [(i, v) for i, v, _ in dates_texte]
            colonne["alertes"].append(
                f"{len(dates_texte)} date(s) écrite(s) en texte : {_exemples(exemples)}"
            )
        if majoritairement_date and non_dates:
            colonne["alertes"].append(
                f"{len(non_dates)} valeur(s) non date : {_exemples(non_dates)}"
            )

        # Colonne de texte : combien de valeurs sont des nombres ou des dates déguisés
        if majoritairement_texte:
            if len(nombres_texte) >= 0.6 * len(textes):
                colonne["alertes"].append(
                    f"nombres écrits en texte : {len(nombres_texte)}/{len(textes)}"
                )
            if dates_texte and len(dates_texte) >= 0.6 * len(textes):
                colonne["alertes"].append(
                    f"dates écrites en texte : {len(dates_texte)}/{len(textes)}"
                )
            if non_nombres and nombres_texte:
                colonne["alertes"].append(
                    f"{len(non_nombres)} valeur(s) non interprétable(s) : {_exemples(non_nombres)}"
                )
        elif len(comptes) > 1 and not majoritairement_numerique:
            # Colonne mixte : les nombres déguisés et les valeurs fautives restent visibles
            if nombres_texte:
                colonne["alertes"].append(
                    f"{len(nombres_texte)} nombre(s) écrit(s) en texte : {_exemples(nombres_texte)}"
                )
            if numeriques and non_nombres:
                colonne["alertes"].append(
                    f"{len(non_nombres)} valeur(s) non numérique(s) : {_exemples(non_nombres)}"
                )

        # Ambiguïté jour/mois
        if ambiguës:
            colonne["alertes"].append(
                f"dates ambiguës jour/mois : {len(ambiguës)}/{len(dates_texte)} "
                "(jour et mois tous deux ≤ 12 : indiscernables)"
            )

        # Numéros de série Excel restés en nombres
        if series and (dates_reelles or dates_texte):
            colonne["alertes"].append(
                f"{len(series)} nombre(s) entre 20 000 et 80 000, compatibles avec un "
                f"numéro de série Excel (à confirmer) : {_exemples(series)}"
            )

        # Colonnes quasi vides et intitulés absents
        if colonne["non_calculees"]:
            denominateur = colonne["connues"]
            nom_denominateur = "valeurs connues"
        else:
            denominateur = colonne["nb_valeurs"]
            nom_denominateur = "valeurs"
        if denominateur and colonne["remplies"] / denominateur < 0.05:
            colonne["alertes"].append(
                f"quasi vide : {colonne['remplies']}/{denominateur} {nom_denominateur} "
                f"({colonne['remplies'] / denominateur * 100:.0f} %)"
            )
        if not colonne["intitule"]:
            colonne["alertes"].append("aucun intitulé en en-tête")

        # Doublons : seulement sur les colonnes qui ressemblent à des
        # identifiants (valeurs presque toutes uniques) ou qui contiennent des
        # variantes de casse et d'espaces. Une mesure peut légitimement répéter
        # une valeur, on ne la signale pas.
        distinctes_brutes = len({texte(v) for _, v in remplies})
        ressemble_identifiant = colonne["distinctes"] >= 0.99 * len(remplies)
        variantes = distinctes_brutes != colonne["distinctes"]
        if colonne["distinctes"] < len(remplies) and (ressemble_identifiant or variantes):
            occurrences: dict[str, list[int]] = defaultdict(list)
            for i, v in remplies:
                occurrences[normaliser(v)].append(i)
            doublons = {k: v for k, v in occurrences.items() if len(v) > 1}
            if doublons:
                valeur_par_ligne = {i: v for i, v in remplies}
                exemples = "; ".join(
                    f"« {texte(valeur_par_ligne[numeros[0]])} » "
                    f"lignes {', '.join(map(str, numeros[:3]))}"
                    for numeros in list(doublons.values())[:2]
                )
                colonne["alertes"].append(
                    f"{len(doublons)} valeur(s) en double — {exemples}"
                )

        colonnes.append(colonne)

    return colonnes


# --------------------------------------------------------------------------
# Analyse d'un classeur
# --------------------------------------------------------------------------

def analyser_lignes(
    rows: list[list[Any]],
    nom: str,
    etat: str,
    dimensions: str,
    plages: Sequence[Any],
    nb_colonnes: int,
    nb_lignes: int | None = None,
    formules: set[tuple[int, int]] | None = None,
    masquees: dict | None = None,
) -> dict:
    """Analyse commune aux classeurs et aux CSV.

    Les lignes arrivent brutes et sans conversion : une seule chaîne de
    diagnostic pour les deux formats, donc les mêmes pièges cherchés de la même
    façon. Un CSV n'a ni fusion, ni feuille masquée, ni ligne ou colonne
    masquée — on lui passe une liste de fusions vide et aucune zone masquée,
    ce qui est exact, pas une correction.
    """
    nb_colonnes = max(nb_colonnes, 1)
    formules = formules or set()
    rows = [
        list(ligne)[:nb_colonnes] + [None] * max(0, nb_colonnes - len(ligne))
        for ligne in rows
    ]

    # Une feuille remplie uniquement de formules non calculées n'est pas vide.
    vide = not formules and all(
        est_vide(v) for ligne in rows for v in ligne
    )
    entete = None if vide else detecter_entete(rows, _lignes_avec_fusion_horizontale(plages))
    classement = classer_lignes(rows, entete, formules)
    fusions = analyser_fusions(rows, plages, classement["fin_entete"])
    colonnes = (
        []
        if vide
        else profiler_colonnes(
            rows, entete, classement["retenues"], nb_colonnes, formules
        )
    )
    formules_zone = sorted(
        (r, c)
        for (r, c) in formules
        if classement["fin_entete"] < r <= len(rows)
        and 1 <= c <= nb_colonnes
        and est_vide(rows[r - 1][c - 1])
    )

    return {
        "nom": nom,
        "etat": etat,
        "dimensions": dimensions,
        "nb_lignes": nb_lignes if nb_lignes is not None else len(rows),
        "nb_colonnes": nb_colonnes,
        "vide": vide,
        "entete": entete,
        "classement": classement,
        "fusions": fusions,
        "colonnes": colonnes,
        "formules_sans_valeur": {
            "total": len(formules_zone),
            "exemples": [f"{get_column_letter(c)}{r}" for r, c in formules_zone[:8]],
            "colonnes": sorted({get_column_letter(c) for _, c in formules_zone}),
        },
        "masquees": masquees or {"lignes": [], "colonnes": []},
    }


def lignes_et_colonnes_masquees(ws) -> dict:
    """Lignes et colonnes que le classeur cache à l'affichage.

    openpyxl lit quand même leurs valeurs : elles sont donc présentes dans
    l'analyse, simplement invisibles pour qui ouvre le fichier. C'est un écart
    entre ce que contient le classeur et ce qu'un lecteur en voit.
    """
    lignes = sorted(
        int(indice)
        for indice, dimension in ws.row_dimensions.items()
        if dimension.hidden
    )
    colonnes: set[int] = set()
    for dimension in ws.column_dimensions.values():
        if not dimension.hidden:
            continue
        debut = int(dimension.min or 0)
        fin = int(dimension.max or debut)
        for indice in range(debut, fin + 1):
            colonnes.add(indice)
    return {
        "lignes": lignes,
        "colonnes": [get_column_letter(n) for n in sorted(colonnes) if n > 0],
    }


def analyser_feuille(ws, formules: set[tuple[int, int]] | None = None) -> dict:
    nb_colonnes = max(ws.max_column or 0, 1)
    rows = [list(ligne)[:nb_colonnes] for ligne in ws.iter_rows(values_only=True)]
    return analyser_lignes(
        rows,
        nom=ws.title,
        etat="masquée" if ws.sheet_state != "visible" else "visible",
        dimensions=ws.dimensions,
        plages=list(ws.merged_cells.ranges),
        nb_colonnes=nb_colonnes,
        nb_lignes=ws.max_row or 0,
        formules=formules,
        masquees=lignes_et_colonnes_masquees(ws),
    )


# --------------------------------------------------------------------------
# Lecture du CSV (bibliothèque standard uniquement)
# --------------------------------------------------------------------------

def detecter_encodage(brut: bytes) -> tuple[str, str]:
    """Propose un encodage et dit pourquoi, y compris quand c'est indécis."""
    if brut.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig", "marque d'ordre utf-8 (BOM) en tête de fichier"
    if brut.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16", "marque d'ordre utf-16 (BOM) en tête de fichier"

    try:
        brut.decode("utf-8")
    except UnicodeDecodeError:
        pass
    else:
        if all(octet < 128 for octet in brut):
            return (
                "utf-8",
                "fichier entièrement ASCII : utf-8 et cp1252 donneraient le même "
                "texte, le choix n'est donc pas décisif (utf-8 annoncé par défaut)",
            )
        return "utf-8", "suite d'octets valide en utf-8 : les accents se décodent sans erreur"

    try:
        brut.decode("cp1252")
    except UnicodeDecodeError:
        return (
            "latin-1",
            "octets invalides en utf-8 et en cp1252 : lecture en latin-1, seul encodage "
            "qui accepte n'importe quel octet — à vérifier à la main",
        )
    return (
        "cp1252",
        "octets invalides en utf-8 mais valides en cp1252 : encodage habituel des "
        "exports Excel en français",
    )


def _compter_hors_guillemets(ligne: str, separateur: str) -> int:
    """Compte un séparateur en ignorant ce qui est protégé par des guillemets.

    `"Chaise;bois",3` contient un point-virgule, mais ce n'est pas un
    séparateur : le compter ferait choisir le mauvais délimiteur. Les
    guillemets doublés d'un échappement CSV (`""`) se neutralisent deux à
    deux, l'état revient donc au bon endroit.
    """
    compte = 0
    entre_guillemets = False
    for caractere in ligne:
        if caractere == '"':
            entre_guillemets = not entre_guillemets
        elif caractere == separateur and not entre_guillemets:
            compte += 1
    return compte


def detecter_separateur(lignes: Sequence[str]) -> tuple[str | None, str]:
    """Choisit un séparateur en mesurant, et rend la mesure avec son choix."""
    echantillon = [ligne for ligne in lignes if ligne.strip()][:LIGNES_ECHANTILLON]
    if not echantillon:
        return None, "fichier vide : aucun séparateur à proposer"

    mesures: dict[str, tuple[float, int, int, int, int]] = {}
    for candidat in SEPARATEURS_CANDIDATS:
        comptes = [_compter_hors_guillemets(ligne, candidat) for ligne in echantillon]
        presents = [compte for compte in comptes if compte > 0]
        if not presents:
            continue
        regularite = len(presents) / len(echantillon)
        occurrence, repetitions = Counter(presents).most_common(1)[0]
        coherence = repetitions / len(presents)
        mesures[candidat] = (
            regularite * coherence,
            occurrence,
            len(presents),
            len(echantillon),
            repetitions,
        )

    if not mesures:
        return (
            None,
            f"aucun séparateur constant parmi {', '.join(repr(s) for s in SEPARATEURS_CANDIDATS)} "
            "n'apparaît : chaque ligne est lue comme une seule colonne",
        )

    candidat, (_, occurrence, presents, total, repetitions) = max(
        mesures.items(), key=lambda x: x[1][0]
    )
    # Deux conditions, pas une : le séparateur doit être sur toutes les lignes
    # ET le nombre de champs ne doit pas varier. Une ligne plus large qu'une
    # autre reste irrégulière, même si le séparateur est partout.
    if presents == total and repetitions == presents:
        detail = f"{occurrence + 1} champ(s) par ligne (régulier)"
    else:
        detail = (
            f"{occurrence + 1} champ(s) sur {repetitions} des {presents} ligne(s) "
            "où il apparaît (irrégulier, à vérifier)"
        )
    return (
        candidat,
        f"« {candidat} » retenu car présent sur {presents} ligne(s) sur {total}, {detail}",
    )


def lire_csv(chemin: Path) -> tuple[list[list[str]], list[str]]:
    """Lit un CSV sans rien convertir, et explique comment il l'a lu."""
    brut = chemin.read_bytes()
    encodage, raison_encodage = detecter_encodage(brut)
    try:
        contenu = brut.decode(encodage)
    except UnicodeDecodeError:
        encodage = "latin-1"
        contenu = brut.decode("latin-1")
        raison_encodage = "les octets résistent à l'encodage annoncé : lecture en latin-1"

    separateur, raison_separateur = detecter_separateur(contenu.splitlines())
    if separateur is None:
        rows = [[ligne] for ligne in contenu.splitlines()]
    else:
        rows = [list(ligne) for ligne in csv.reader(io.StringIO(contenu, newline=""), delimiter=separateur)]

    notes = [
        f"CSV : séparateur {raison_separateur}",
        f"CSV : encodage « {encodage} » — {raison_encodage}",
        "CSV : aucun type déclaré dans le fichier ; les types du tableau ci-dessous "
        "sont déduits des valeurs, pas lus dans le fichier.",
    ]
    return rows, notes


def analyser_csv(chemin: Path) -> tuple[list[dict], list[str]]:
    rows, notes = lire_csv(chemin)
    nb_colonnes = max((len(ligne) for ligne in rows), default=0)
    dimensions = (
        f"A1:{get_column_letter(max(nb_colonnes, 1))}{len(rows)}" if rows else "A1"
    )
    feuille = analyser_lignes(
        rows,
        nom="tableau",
        etat="visible",
        dimensions=dimensions,
        plages=[],
        nb_colonnes=nb_colonnes,
    )
    return [feuille], notes


def _positions_formules(chemin: Path) -> dict[str, set[tuple[int, int]]]:
    """Coordinate des cellules de formule, feuille par feuille.

    `data_only=True` ne rend que la valeur mise en cache par Excel : quand elle
    manque, la cellule est indiscernable d'une cellule vide. Cette seconde
    lecture, sans `data_only`, dit où sont les formules pour que le rapport les
    nomme au lieu de les compter comme vides.
    """
    positions: dict[str, set[tuple[int, int]]] = {}
    classeur = openpyxl.load_workbook(chemin, data_only=False)
    try:
        for feuille in classeur.worksheets:
            trouvees: set[tuple[int, int]] = set()
            for ligne in feuille.iter_rows():
                for cellule in ligne:
                    if cellule.data_type == "f" or (
                        isinstance(cellule.value, str) and cellule.value.startswith("=")
                    ):
                        trouvees.add((cellule.row, cellule.column))
            positions[feuille.title] = trouvees
    finally:
        classeur.close()
    return positions


def chemin_affiche(chemin: Path, racine: Path, dossier: Path) -> str:
    """Nom affichable d'un fichier : jamais un chemin absolu de la machine.

    Un dossier analysé peut être hors du dépôt (fichier déposé ailleurs, dossier
    temporaire) : `str(chemin)` y écrirait le nom d'utilisateur et l'arborescence
    de la machine dans un rapport destiné à être lu ailleurs. On préfère le
    chemin relatif au dépôt, sinon au dossier analysé, sinon le nom du fichier.
    Les trois se retrouvent depuis le dossier analysé, sans rien inventer.
    """
    for base in (racine, dossier):
        try:
            return chemin.relative_to(base).as_posix()
        except ValueError:
            continue
    return chemin.name


def analyser_fichier(chemin: Path, racine: Path, dossier: Path) -> dict:
    resultat = {
        "chemin": chemin,
        "affiche": chemin_affiche(chemin, racine, dossier),
        "taille": chemin.stat().st_size,
        "erreur": None,
        "feuilles": [],
        "duree": 0.0,
        "csv": chemin.suffix.lower() == ".csv",
        "lecture": [],
        # None pour un CSV : la notion de système de dates n'y existe pas.
        "date1904": None,
    }
    debut = time.perf_counter()
    try:
        if resultat["csv"]:
            resultat["feuilles"], resultat["lecture"] = analyser_csv(chemin)
        else:
            formules = _positions_formules(chemin)
            wb = openpyxl.load_workbook(chemin, data_only=True)
            try:
                # openpyxl lit le drapeau `date1904` du classeur et s'en sert
                # comme point de départ des numéros de série de dates : c'est
                # la seule trace de ce choix dans le fichier.
                resultat["date1904"] = wb.epoch.year == 1904
                resultat["feuilles"] = [
                    analyser_feuille(ws, formules.get(ws.title)) for ws in wb.worksheets
                ]
            finally:
                wb.close()
    except Exception as exc:  # l'erreur est affichée, jamais avalée
        resultat["erreur"] = f"{type(exc).__name__} : {exc}"
    resultat["duree"] = time.perf_counter() - debut
    return resultat


# --------------------------------------------------------------------------
# Rendu du rapport
# --------------------------------------------------------------------------

def alerte_dates_1904(fichier: dict) -> str | None:
    """Signale un classeur dont les dates partent de 1904, sans rien corriger.

    Le drapeau est respecté à la lecture : les dates du rapport sont celles du
    fichier. Le danger est ailleurs — toute copie, tout export ou tout outil qui
    ignore ce drapeau relit les mêmes nombres avec 1 462 jours de plus, sans
    qu'aucune erreur n'apparaisse.
    """
    if not fichier.get("date1904"):
        return None
    return (
        "système de dates 1904 : les dates de ce classeur sont comptées depuis le "
        "1er janvier 1904, soit 1 462 jours (quatre ans) avant le système 1900 par "
        "défaut. L'inventaire respecte ce drapeau, mais toute copie, tout export ou "
        "tout outil qui l'ignore affichera ces dates quatre ans plus tard, sans "
        "aucune erreur visible — à vérifier avant tout calcul"
    )


def nombre_lisible(n: int) -> str:
    return f"{n:,}".replace(",", " ")


def resume_feuille(feuille: dict) -> str:
    entete = feuille["entete"]
    if feuille["vide"]:
        return "feuille vide"
    if entete is None:
        return "aucun en-tête détecté"
    if entete["deux_niveaux"]:
        position = f"en-tête lignes {entete['niveaux'][0]}–{entete['niveaux'][1]}"
    else:
        position = f"en-tête ligne {entete['ligne']}"
    return (
        f"{position} ({entete['confiance']}) — "
        f"{nombre_lisible(len(feuille['classement']['retenues']))} lignes retenues"
    )


def alertes_feuille(feuille: dict) -> list[str]:
    alertes: list[str] = []
    entete = feuille["entete"]
    classement = feuille["classement"]

    if feuille["vide"]:
        return ["feuille entièrement vide"]

    # Le plus grave d'abord : des valeurs manquent sans que rien ne soit vide.
    sans_valeur = feuille.get("formules_sans_valeur") or {}
    if sans_valeur.get("total"):
        colonnes = ", ".join(sans_valeur["colonnes"][:10])
        exemples = ", ".join(sans_valeur["exemples"][:5])
        alertes.append(
            f"{sans_valeur['total']} cellule(s) de formule sans valeur calculée "
            f"(colonne(s) {colonnes} ; ex. {exemples}) : aucune valeur n'est "
            "disponible, elles ne sont ni remplies ni vides — ouvrir le classeur "
            "dans Excel et le recalculer"
        )

    # Puis ce qui existe mais ne se voit pas : lignes et colonnes masquées.
    masquees = feuille.get("masquees") or {}
    if masquees.get("lignes") or masquees.get("colonnes"):
        details = []
        if masquees.get("lignes"):
            details.append(
                f"{len(masquees['lignes'])} ligne(s) : {_liste_courte(masquees['lignes'])}"
            )
        if masquees.get("colonnes"):
            details.append(
                f"{len(masquees['colonnes'])} colonne(s) : "
                f"{_liste_courte(masquees['colonnes'])}"
            )
        alertes.append(
            "lignes ou colonnes masquées — "
            + " ; ".join(details)
            + " : ces valeurs existent dans le fichier et restent comptées ci-dessous, "
            "mais elles n'apparaissent pas à l'écran et aucune erreur n'est affichée"
        )

    if entete is None:
        alertes.append("aucun en-tête détecté : le tableau n'est pas reconnu")
    else:
        if entete["deux_niveaux"]:
            alertes.append(
                f"en-tête sur deux niveaux probable (lignes {entete['niveaux'][0]} et "
                f"{entete['niveaux'][1]})"
            )
        if entete["ligne"] > 1:
            alertes.append(
                f"en-tête décalé : {entete['ligne'] - 1} ligne(s) au-dessus "
                "(titre, commentaire ou ligne vide)"
            )
        if entete["confiance"] != "fiable":
            alertes.append(f"en-tête peu sûr : {entete['confiance']} (score {entete['score']:.2f})")

    if classement["vides"]:
        liste = ", ".join(str(n) for n in classement["vides"][:10])
        suite = "…" if len(classement["vides"]) > 10 else ""
        alertes.append(f"{len(classement['vides'])} ligne(s) vide(s) : {liste}{suite}")
    if classement["totaux"]:
        details = ", ".join(f"{n} « {libelle} »" for n, libelle in classement["totaux"][:6])
        alertes.append(f"{len(classement['totaux'])} ligne(s) de total ou sous-total : {details}")
    if classement["repetees"]:
        alertes.append(
            "en-tête répété dans le corps : ligne(s) "
            + ", ".join(map(str, classement["repetees"][:5]))
        )

    fusions = feuille["fusions"]
    if fusions["total"]:
        details = []
        if fusions["en_tete"]:
            details.append(
                f"{len(fusions['en_tete'])} fusion(s) dans l'en-tête "
                f"({', '.join(fusions['en_tete'][:4])})"
            )
        if fusions["horizontales"]:
            details.append(
                f"{len(fusions['horizontales'])} fusion(s) horizontale(s) de données "
                f"({', '.join(fusions['horizontales'][:3])})"
            )
        for colonne, infos in fusions["verticales"].items():
            details.append(
                f"colonne {get_column_letter(colonne)} : {infos['blocs']} bloc(s) fusionné(s), "
                f"{infos['cellules']} cellules couvertes, "
                f"{len(infos['valeurs'])} valeur(s) distincte(s) après dépliage"
            )
        alertes.append("cellules fusionnées : " + " ; ".join(details))

    vides = [c for c in feuille["colonnes"] if c["type"] == "vide"]
    if vides:
        alertes.append(
            f"{len(vides)} colonne(s) entièrement vide(s) : "
            + ", ".join(c["lettre"] for c in vides[:12])
            + ("…" if len(vides) > 12 else "")
        )

    quasi = [
        c for c in feuille["colonnes"]
        if c["remplies"] and c["nb_valeurs"] and c["remplies"] / c["nb_valeurs"] < 0.05
    ]
    if quasi:
        alertes.append(
            f"{len(quasi)} colonne(s) quasi vide(s) (< 5 % remplies)"
        )

    sans_intitule = [c for c in feuille["colonnes"] if c["remplies"] and not c["intitule"]]
    if sans_intitule:
        alertes.append(
            "colonne(s) remplie(s) sans intitulé : "
            + ", ".join(c["lettre"] for c in sans_intitule)
        )

    return alertes


def ligne_tableau(cellule: Any) -> str:
    return texte(cellule).replace("|", "\\|")


def resume_masquage(feuilles: Sequence[dict]) -> str:
    """Ce qui est masqué dans une feuille : lignes et colonnes, sans mélange.

    Une feuille masquée et une ligne masquée ne sont pas la même chose : les
    compter ensemble ferait un nombre exact mais un libellé faux.
    """
    lignes = sum(len(f.get("masquees", {}).get("lignes", [])) for f in feuilles)
    colonnes = sum(len(f.get("masquees", {}).get("colonnes", [])) for f in feuilles)
    morceaux = []
    if lignes:
        morceaux.append(f"{lignes} ligne(s)")
    if colonnes:
        morceaux.append(f"{colonnes} colonne(s)")
    return " et ".join(morceaux) if morceaux else "—"


def rapport_markdown(fichiers: list[dict], racine: Path) -> str:
    maintenant = datetime.now().strftime("%d/%m/%Y %H:%M")
    lignes: list[str] = []
    ajouter = lignes.append

    ajouter("# Inventaire du corpus Excel")
    ajouter("")
    ajouter(f"*Généré le {maintenant} par `scripts/inventaire.py` (tâche T0.6, phase 0).*")
    ajouter("")
    ajouter(
        "Ce rapport décrit ce que l'outil observe dans chaque classeur. Il ne corrige rien, "
        "ne convertit rien et ne lit aucune fiche : les informations viennent uniquement de "
        "l'analyse des fichiers. Les lignes d'en-tête sont des propositions avec un score, "
        "pas des certitudes."
    )
    ajouter("")
    ajouter(
        "Les formules sont lues par la valeur qu'Excel a calculée et enregistrée. "
        "Une formule sans valeur enregistrée est signalée avec ses coordonnées : "
        "elle n'est jamais comptée comme une cellule vide."
    )
    ajouter("")
    ajouter("## Vue d'ensemble")
    ajouter("")
    ajouter(
        "| Fichier | Feuilles | Feuilles masquées | Lignes/colonnes masquées "
        "| Lignes retenues | Alertes |"
    )
    ajouter("|---|---|---|---|---|---|")
    for fichier in fichiers:
        if fichier["erreur"]:
            ajouter(f"| `{fichier['chemin'].name}` | — | — | — | — | lecture impossible |")
            continue
        total = sum(len(f["classement"]["retenues"]) for f in fichier["feuilles"])
        feuilles_masquees = sum(
            1 for f in fichier["feuilles"] if f["etat"] == "masquée"
        )
        nb_alertes = sum(len(alertes_feuille(f)) for f in fichier["feuilles"])
        if fichier.get("date1904"):
            nb_alertes += 1
        ajouter(
            f"| `{fichier['chemin'].name}` | {len(fichier['feuilles'])} | "
            f"{feuilles_masquees} | {resume_masquage(fichier['feuilles'])} | "
            f"{nombre_lisible(total)} | {nb_alertes} |"
        )
    ajouter("")

    for fichier in fichiers:
        ajouter(f"## {fichier['chemin'].name}")
        ajouter("")
        ajouter(
            f"`{fichier['affiche']}` — {fichier['taille'] / 1024:.1f} Ko — "
            f"analysé en {fichier['duree']:.1f} s"
        )
        ajouter("")
        alerte_1904 = alerte_dates_1904(fichier)
        if alerte_1904:
            ajouter(f"- ⚠ {alerte_1904}")
            ajouter("")
        for note in fichier.get("lecture") or []:
            ajouter(f"- {note}")
        if fichier.get("lecture"):
            ajouter("")
        if fichier["erreur"]:
            ajouter(f"**Lecture impossible.** {fichier['erreur']}")
            ajouter("")
            continue

        for feuille in fichier["feuilles"]:
            if fichier.get("csv"):
                titre = f"Tableau — zone {feuille['dimensions']}"
            else:
                titre = (
                    f"Feuille « {feuille['nom']} » — {feuille['etat']} — "
                    f"zone {feuille['dimensions']}"
                )
            ajouter(
                f"### {titre} "
                f"({nombre_lisible(feuille['nb_lignes'])} lignes × {feuille['nb_colonnes']} colonnes)"
            )
            ajouter("")
            ajouter(f"- Lecture : {resume_feuille(feuille)}")
            classement = feuille["classement"]
            if not feuille["vide"] and feuille["entete"]:
                ajouter(
                    f"- Lignes retenues : {nombre_lisible(len(classement['retenues']))} ; "
                    f"exclues : {len(classement['vides'])} vide(s), "
                    f"{len(classement['totaux'])} total/sous-total, "
                    f"{len(classement['repetees'])} en-tête(s) répété(s)"
                )
            for alerte in alertes_feuille(feuille):
                ajouter(f"- ⚠ {alerte}")
            ajouter("")

            if feuille["colonnes"]:
                ajouter("| Col | Intitulé | Type | Complétude | Distinctes | Alertes |")
                ajouter("|---|---|---|---|---|---|")
                for colonne in feuille["colonnes"]:
                    if colonne["non_calculees"]:
                        # Le dénominateur ne compte que les valeurs connues :
                        # une formule non calculée ne peut ni remplir ni vider.
                        completude = (
                            f"{colonne['remplies'] / colonne['connues'] * 100:.0f} % "
                            f"({colonne['remplies']}/{colonne['connues']} connues)"
                            if colonne["connues"] else "—"
                        )
                    else:
                        completude = (
                            f"{colonne['remplies'] / colonne['nb_valeurs'] * 100:.0f} %"
                            if colonne["nb_valeurs"] else "—"
                        )
                    alertes = " ; ".join(colonne["alertes"]) or "—"
                    ajouter(
                        f"| {colonne['lettre']} | {ligne_tableau(colonne['intitule']) or '—'} | "
                        f"{TYPES_LISIBLES.get(colonne['type'], colonne['type'])} | {completude} | "
                        f"{colonne['distinctes']} | {ligne_tableau(alertes)} |"
                    )
                ajouter("")

    return "\n".join(lignes) + "\n"


# --------------------------------------------------------------------------
# Sortie terminal
# --------------------------------------------------------------------------

def resume_terminal(fichiers: list[dict]) -> None:
    for fichier in fichiers:
        print()
        print(fichier["chemin"].name)
        if fichier["erreur"]:
            print(f"  LECTURE IMPOSSIBLE — {fichier['erreur']}")
            continue
        alerte_1904 = alerte_dates_1904(fichier)
        if alerte_1904:
            print(f"  ! {alerte_1904}")
        for feuille in fichier["feuilles"]:
            entete = feuille["entete"]
            etat = "visible" if feuille["etat"] == "visible" else feuille["etat"]
            if fichier.get("csv"):
                print(f"  tableau ({feuille['dimensions']})")
            else:
                print(f"  feuille « {feuille['nom']} » ({etat}, {feuille['dimensions']})")
            if feuille["vide"]:
                print("    feuille vide")
                continue
            if entete:
                if entete["deux_niveaux"]:
                    position = f"lignes {entete['niveaux'][0]}–{entete['niveaux'][1]}"
                else:
                    position = f"ligne {entete['ligne']}"
                print(
                    f"    {position} — confiance {entete['confiance']} (score {entete['score']:.2f}) — "
                    f"{nombre_lisible(len(feuille['classement']['retenues']))} lignes retenues"
                )
            else:
                print("    aucun en-tête détecté")
            for alerte in alertes_feuille(feuille):
                print(f"    ! {alerte}")
            colonnes_alertees = [c for c in feuille["colonnes"] if c["alertes"]]
            if colonnes_alertees:
                print(f"    colonnes signalées : {len(colonnes_alertees)} (détail dans le rapport)")


# --------------------------------------------------------------------------
# Programme principal
# --------------------------------------------------------------------------

def main(argv: Sequence[str] | None = None) -> int:
    racine = Path(__file__).resolve().parents[1]
    parseur = argparse.ArgumentParser(
        description="Inventaire du corpus Excel (diagnostic, sans correction)."
    )
    parseur.add_argument(
        "--dossier", action="append", metavar="CHEMIN",
        help="dossier à analyser (répétable) ; par défaut le dossier des fichiers réels",
    )
    parseur.add_argument(
        "--sortie", metavar="FICHIER",
        help="chemin du rapport Markdown (par défaut rapports/inventaire-<date>.md)",
    )
    arguments = parseur.parse_args(argv)

    dossiers = (
        [Path(d) for d in arguments.dossier]
        if arguments.dossier
        else [Path(os.environ.get("DASHBOARD_FICHIERS_DIR", racine / "corpus/phase-0/fichiers-utilisateur"))]
    )

    fichiers: list[dict] = []
    ignores: list[str] = []
    for dossier in dossiers:
        if not dossier.is_dir():
            print(f"Dossier absent, ignoré : {dossier}")
            continue
        for chemin in sorted(dossier.iterdir()):
            if not chemin.is_file() or est_verrou_excel(chemin):
                continue
            suffixe = chemin.suffix.lower()
            if suffixe in EXTENSIONS_LUES:
                fichiers.append(analyser_fichier(chemin, racine, dossier))
            elif suffixe in EXTENSIONS_NON_LUES:
                ignores.append(f"{chemin.name} — {EXTENSIONS_NON_LUES[suffixe]}")

    if not fichiers:
        print("Aucun fichier .xlsx, .xlsm ou .csv trouvé dans les dossiers demandés.")
        for ignore in ignores:
            print(f"  ignoré : {ignore}")
        return 2

    print(f"Inventaire du corpus — {datetime.now().strftime('%d/%m/%Y %H:%M')}")
    for dossier in dossiers:
        if dossier.is_dir():
            nb = sum(
                1
                for c in dossier.iterdir()
                if c.is_file()
                and not est_verrou_excel(c)
                and c.suffix.lower() in EXTENSIONS_LUES
            )
            print(f"  dossier : {dossier} ({nb} fichier(s) analysable(s))")
    resume_terminal(fichiers)

    if ignores:
        print()
        for ignore in ignores:
            print(f"ignoré : {ignore}")

    rapport = rapport_markdown(fichiers, racine)
    sortie = (
        Path(arguments.sortie)
        if arguments.sortie
        else Path(os.environ.get("DASHBOARD_RAPPORTS_DIR", racine / "rapports"))
        / f"inventaire-{datetime.now().strftime('%Y%m%d-%H%M')}.md"
    )
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(rapport, encoding="utf-8")

    total_alertes = sum(
        len(alertes_feuille(f))
        for fichier in fichiers if not fichier["erreur"]
        for f in fichier["feuilles"]
    ) + sum(
        1 for fichier in fichiers
        if not fichier["erreur"] and fichier.get("date1904")
    )
    print()
    print(
        f"{len(fichiers)} fichier(s), {total_alertes} alerte(s) — "
        f"rapport écrit dans {sortie}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
