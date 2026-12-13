#!/usr/bin/env python3
"""Profilage d'une seule colonne — tâche T1.2.

Le profil d'une colonne répond à quatre questions, avec des faits seulement :

1. **type** — ce que contiennent les cellules remplies, une fois interprétées ;
2. **complétude** — combien de cellules portent une valeur, combien sont vides ;
3. **cardinalité** — combien de valeurs distinctes, quelle valeur revient ;
4. **valeurs fautives** — les cellules qui ne ressemblent pas au reste, avec
   leur numéro de ligne et la raison.

Ce module ne convertit rien et ne corrige rien. Il **interprète** une valeur
pour la classer (« ce texte se lit comme un nombre »), il ne la remplace
jamais : la valeur fautive est affichée telle quelle. Une absence écrite
(`-`, `n/a`) n'est ni vide ni une faute : elle est nommée à part, parce que la
cellule n'est pas vide mais ne porte pas de donnée.

Les nombres écrits en texte, les dates écrites en texte et les dates ambiguës
jour/mois sont des fautes de **forme** : la valeur se lit, mais pas comme les
autres. Elles restent listées, jamais écartées en silence.

Usage :

    from backend.app.profilage import profiler_colonne
    profiler_colonne(["1 200,50", "3,5", "4"], intitule="Montant", premiere_ligne=2)
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import date, datetime
from typing import Any, Sequence

from backend.app.lecture import est_vide, normaliser, texte

MOIS_FR = {
    "janvier": 1, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6,
    "juillet": 7, "aout": 8, "septembre": 9, "octobre": 10, "novembre": 11, "decembre": 12,
}

RE_JJMM = re.compile(r"^(\d{1,2})/(\d{1,2})/(\d{2,4})$")
RE_JJMM_TIRET = re.compile(r"^(\d{1,2})-(\d{1,2})-(\d{2,4})$")
RE_ISO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
RE_JOUR_MOIS = re.compile(r"^(\d{1,2})\s+([a-z]+)\s+(\d{4})$")

# Absences écrites : la cellule n'est pas vide, mais elle ne porte pas de
# donnée. Les confondre avec une valeur fausse salirait le compte des fautes.
ABSENCES_ECRITES = {"-", "n/a", "n/d", "na", "nd", "non renseigne", "inconnu"}

# Ordre de lecture d'une date écrite en chiffres : `03/04/2026` est le 3 avril
# ou le 4 mars, et rien dans la cellule ne le dit. L'ordre par défaut est le
# jour d'abord ; la question à poser à l'utilisateur est traitée par `dates.py`
# (tâche T1.7).
ORDRE_JOUR = "jj/mm"
ORDRE_MOIS = "mm/jj"
ORDRES = (ORDRE_JOUR, ORDRE_MOIS)

# Types qu'une colonne peut recevoir. C'est le vocabulaire du produit : le
# contrat de dataset (T1.3) importe cette liste au lieu de la recopier.
TYPES = ("entier", "décimal", "date", "texte", "booléen", "mixte")

SEUIL_MAJORITE = 0.6
SEUIL_QUASI_VIDE = 0.05
LIMITE_EXEMPLES = 10


# --------------------------------------------------------------------------
# Lecture des valeurs : la lecture est commune (`lecture.py`), l'interprétation
# pour classer reste ici — elle ne convertit rien
# --------------------------------------------------------------------------

def type_stockage(valeur: Any) -> str:
    """Type tel qu'Excel le stocke, sans interprétation."""
    if est_vide(valeur):
        return "vide"
    if isinstance(valeur, bool):
        return "booleen"
    if isinstance(valeur, (datetime, date)):
        return "date"
    if isinstance(valeur, int):
        return "entier"
    if isinstance(valeur, float):
        return "decimal"
    if isinstance(valeur, str):
        return "texte"
    return "autre"


def nombre_ecrit(valeur: Any) -> float | None:
    """Lit un nombre écrit en texte. Rend sa valeur, jamais une donnée neuve.

    Le résultat sert uniquement à dire « ce texte se lit comme un nombre ».
    Les règles d'écriture française sont respectées : espace ou espace
    insécable comme séparateur de milliers, virgule comme séparateur décimal,
    `€` et `%` retirés, parenthèses comme signe négatif. Quand les deux
    séparateurs sont présents, le dernier rencontré est le décimal.
    """
    if not isinstance(valeur, str):
        return None
    t = valeur.replace("\u00a0", " ").replace("\u202f", " ").strip()
    if not t or normaliser(t) in ABSENCES_ECRITES:
        return None
    negatif = t.startswith("(") and t.endswith(")")
    if negatif:
        t = t[1:-1]
    t = t.replace("€", "").replace("%", "").replace(" ", "").strip()
    if "," in t and "." in t:
        if t.rfind(",") > t.rfind("."):
            t = t.replace(".", "").replace(",", ".")
        else:
            t = t.replace(",", "")
    else:
        t = t.replace(",", ".")
    try:
        valeur_lue = float(t)
    except ValueError:
        return None
    return -valeur_lue if negatif else valeur_lue


def date_ecrite(valeur: Any, ordre: str = ORDRE_JOUR) -> tuple[date, bool] | None:
    """Lit une date écrite en texte. Le booléen dit si jour et mois sont ambigus.

    `ordre` vaut `jj/mm` (le défaut) ou `mm/jj` : c'est la réponse de
    l'utilisateur, jamais une supposition. Une date ISO ou en toutes lettres
    ne dépend pas de cet ordre.
    """
    if not isinstance(valeur, str):
        return None
    t = normaliser(valeur)
    m = RE_ISO.match(t)
    if m:
        try:
            return date(int(m.group(1)), int(m.group(2)), int(m.group(3))), False
        except ValueError:
            return None
    for motif in (RE_JJMM, RE_JJMM_TIRET):
        m = motif.match(t)
        if m:
            premier, second, annee = int(m.group(1)), int(m.group(2)), int(m.group(3))
            jour, mois = (
                (second, premier) if ordre == ORDRE_MOIS else (premier, second)
            )
            if annee < 100:
                annee += 2000
            try:
                lue = date(annee, mois, jour)
            except ValueError:
                return None
            ambigu = jour <= 12 and mois <= 12 and jour != mois
            return lue, ambigu
    m = RE_JOUR_MOIS.match(t)
    if m:
        mois = MOIS_FR.get(m.group(2))
        if mois:
            try:
                return date(int(m.group(3)), mois, int(m.group(1))), False
            except ValueError:
                return None
    return None


# --------------------------------------------------------------------------
# Profil
# --------------------------------------------------------------------------

def _absence_ecrite(valeur: Any) -> bool:
    return isinstance(valeur, str) and normaliser(valeur) in ABSENCES_ECRITES


def categorie(valeur: Any) -> str:
    """Famille d'une valeur une fois interprétée : nombre, date, booléen ou texte.

    Un nombre écrit en texte appartient à la famille « nombre » : c'est un
    défaut de forme, pas de contenu.
    """
    brut = type_stockage(valeur)
    if brut in ("entier", "decimal"):
        return "nombre"
    if brut == "date":
        return "date"
    if brut == "booleen":
        return "booleen"
    if brut == "texte":
        if nombre_ecrit(valeur) is not None:
            return "nombre"
        if date_ecrite(valeur) is not None:
            return "date"
    return "texte"


def _type_retenu(categories: Counter, remplies: Sequence[tuple[int, Any]]) -> str:
    """Type de la colonne, choisi par majorité des valeurs interprétées."""
    total = len(remplies)
    if total == 0:
        return "vide"
    part = {famille: n / total for famille, n in categories.items()}
    if part.get("nombre", 0.0) >= SEUIL_MAJORITE:
        stockages = {type_stockage(v) for _, v in remplies if categorie(v) == "nombre"}
        return "entier" if stockages <= {"entier"} else "décimal"
    if part.get("date", 0.0) >= SEUIL_MAJORITE:
        return "date"
    if part.get("booleen", 0.0) >= SEUIL_MAJORITE:
        return "booléen"
    if part.get("texte", 0.0) >= SEUIL_MAJORITE:
        return "texte"
    return "mixte"


def _faute(numero: int, valeur: Any, raison: str) -> dict:
    return {"ligne": numero, "valeur": texte(valeur), "raison": raison}


def _fautes(
    type_retenu: str,
    remplies: Sequence[tuple[int, Any]],
) -> list[dict]:
    """Valeurs qui ne ressemblent pas au type retenu, avec la raison."""
    fautes: list[dict] = []
    for numero, valeur in remplies:
        famille = categorie(valeur)
        ecrit_en_texte = isinstance(valeur, str)
        if type_retenu in ("entier", "décimal"):
            if famille != "nombre":
                fautes.append(
                    _faute(numero, valeur, "valeur non numérique dans une colonne numérique")
                )
            elif ecrit_en_texte:
                fautes.append(
                    _faute(
                        numero,
                        valeur,
                        "nombre écrit en texte : même contenu, autre format",
                    )
                )
            elif (
                type_retenu == "entier"
                and isinstance(valeur, float)
                and not valeur.is_integer()
            ):
                # Un type entier choisi par l'utilisateur (T1.9) : 10.5 ne passe pas.
                fautes.append(_faute(numero, valeur, "décimal dans une colonne d'entiers"))
        elif type_retenu == "date":
            if famille != "date":
                fautes.append(
                    _faute(numero, valeur, "valeur non date dans une colonne de dates")
                )
            elif ecrit_en_texte:
                fautes.append(_faute(numero, valeur, "date écrite en texte"))
        elif type_retenu == "booléen":
            if famille != "booleen":
                fautes.append(
                    _faute(numero, valeur, "valeur non booléenne dans une colonne de vrai/faux")
                )
        elif type_retenu == "texte":
            if famille in ("nombre", "date"):
                fautes.append(
                    _faute(
                        numero,
                        valeur,
                        f"{famille} dans une colonne de texte : à examiner",
                    )
                )
        else:  # mixte : le type minoritaire est la faute, et il est nommé
            if famille != categories_majoritaires(remplies):
                fautes.append(
                    _faute(numero, valeur, f"type {famille} minoritaire dans une colonne mixte")
                )
    return fautes


def categories_majoritaires(remplies: Sequence[tuple[int, Any]]) -> str:
    """Famille la plus fréquente d'une colonne, pour nommer les minoritaires."""
    comptes = Counter(categorie(v) for _, v in remplies)
    return comptes.most_common(1)[0][0] if comptes else "texte"


def profiler_colonne(
    valeurs: Sequence[Any],
    intitule: str = "",
    premiere_ligne: int = 1,
    numeros: Sequence[int] | None = None,
    limite: int = LIMITE_EXEMPLES,
    type_impose: str | None = None,
    ordre: str | None = None,
) -> dict:
    """Profil d'une colonne. `valeurs` arrive dans l'ordre des lignes de données.

    `premiere_ligne` est le numéro de ligne de `valeurs[0]` dans la feuille :
    il sert à désigner une valeur fautive par son vrai numéro de ligne.
    `numeros` sert quand les lignes ne se suivent pas (une ligne vide écartée
    au milieu) : chaque valeur garde alors son vrai numéro de ligne.
    `limite` borne les exemples rendus, fautes et absences écrites ; l'écran E3
    demande tout, pour donner la raison de chaque valeur qu'il affiche.
    `type_impose` remplace le type majoritaire par le type choisi par
    l'utilisateur (tâche T1.9) : les fautes sont alors celles de ce type.
    `ordre` est la réponse jour/mois déjà donnée (décision 45) : les dates ne
    sont plus ambiguës, donc l'alerte qui les dit indiscernables disparaît.
    Elles restent des dates écrites en texte, donc des fautes de forme.
    """
    if type_impose is not None and type_impose not in TYPES:
        raise ValueError(f"type inconnu : {type_impose!r}")
    valeurs = list(valeurs)
    if numeros is None:
        numeros = range(premiere_ligne, premiere_ligne + len(valeurs))
    numerotees = list(zip(numeros, valeurs))
    remplies = [(n, v) for n, v in numerotees if not est_vide(v)]
    nb_vides = len(valeurs) - len(remplies)
    completude = len(remplies) / len(valeurs) if valeurs else None

    absences = [(n, v) for n, v in remplies if _absence_ecrite(v)]
    utiles = [(n, v) for n, v in remplies if not _absence_ecrite(v)]

    familles = Counter(categorie(v) for _, v in utiles)
    types_observes = Counter(type_stockage(v) for _, v in remplies)
    type_retenu = type_impose or _type_retenu(familles, utiles)

    fautes = _fautes(type_retenu, utiles)

    distinctes: dict[str, list[int]] = {}
    for numero, valeur in utiles:
        distinctes.setdefault(normaliser(valeur), []).append(numero)
    cardinalite = len(distinctes)
    frequente = None
    if distinctes:
        cle, numeros = max(distinctes.items(), key=lambda x: len(x[1]))
        valeur_frequente = next(v for n, v in utiles if normaliser(v) == cle)
        frequente = {"valeur": texte(valeur_frequente), "occurrences": len(numeros)}

    # Une réponse jour/mois lève l'ambiguïté : la colonne a une règle de
    # lecture, il n'y a plus rien d'indiscernable à signaler.
    ambiguës = (
        []
        if ordre is not None
        else [
            (n, v)
            for n, v in utiles
            if isinstance(v, str) and (date_ecrite(v) or (None, False))[1]
        ]
    )

    alertes: list[str] = []
    if not valeurs:
        alertes.append("aucune ligne à profiler : colonne non mesurable")
    elif not remplies:
        alertes.append("colonne entièrement vide : aucun type, aucune valeur")
    else:
        if len(remplies) / len(valeurs) < SEUIL_QUASI_VIDE:
            alertes.append(
                f"quasi vide : {len(remplies)}/{len(valeurs)} valeur(s) "
                f"({len(remplies) / len(valeurs) * 100:.0f} %)"
            )
        if nb_vides:
            alertes.append(
                f"{nb_vides} valeur(s) manquante(s) sur {len(valeurs)} : "
                f"complétude {completude * 100:.0f} %"
            )
        if absences:
            exemples = ", ".join(f"ligne {n} « {texte(v)} »" for n, v in absences[:3])
            alertes.append(
                f"{len(absences)} absence(s) écrite(s) ({exemples}) : la cellule n'est "
                "pas vide, elle ne porte pas de donnée"
            )
        if cardinalite == 1 and len(utiles) > 1:
            alertes.append("une seule valeur distincte : la colonne est constante")
        variants = len({texte(v) for _, v in utiles}) - cardinalite
        if variants > 0:
            alertes.append(
                f"{variants} libellé(s) en double après normalisation "
                "(casse, accents ou espaces) : à examiner"
            )
        if ambiguës:
            exemples = ", ".join(f"ligne {n} « {texte(v)} »" for n, v in ambiguës[:3])
            alertes.append(
                f"dates ambiguës jour/mois : {len(ambiguës)} — jour et mois tous deux "
                f"≤ 12, indiscernables ({exemples})"
            )
        if type_retenu == "mixte":
            detail = ", ".join(
                f"{n} {famille}" for famille, n in familles.most_common()
            )
            alertes.append(f"types mélangés : {detail}")
        if fautes:
            exemples = ", ".join(
                f"ligne {f['ligne']} « {f['valeur']} »" for f in fautes[:3]
            )
            alertes.append(
                f"{len(fautes)} valeur(s) fautive(s) : {exemples}"
            )
        if any(isinstance(v, str) and v.strip().endswith("%") for _, v in utiles):
            alertes.append(
                "pourcentage(s) écrit(s) en texte : le signe « % » est retiré pour "
                "lire la valeur, il n'est pas converti"
            )

    return {
        "intitule": intitule,
        "nb_lignes": len(valeurs),
        "nb_remplies": len(remplies),
        "nb_vides": nb_vides,
        "completude": completude,
        "type": type_retenu,
        "types_observes": dict(types_observes),
        "cardinalite": cardinalite,
        "valeur_frequente": frequente,
        "valeurs_fautives": fautes[:limite],
        "fautives_total": len(fautes),
        "absences_ecrites": [
            {"ligne": n, "valeur": texte(v)} for n, v in absences[:limite]
        ],
        "alertes": alertes,
    }
