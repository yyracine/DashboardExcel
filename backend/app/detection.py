#!/usr/bin/env python3
"""Détection de la zone utilisée et de la ligne d'en-tête — tâche T1.1.

Ce module est le détecteur du **produit**. Il ne lit que le classeur : aucune
fiche, aucun manifeste, aucun README, aucun nom de fichier n'entre dans la
décision. Deux classeurs au même contenu mais aux noms différents donnent donc
le même résultat.

Il ne corrige rien. La zone utile et la ligne d'en-tête sont des propositions,
avec un score, les indices qui l'ont produit et une confiance. Tout ce qui
gêne la lecture (en-tête décalé, en-tête sur deux niveaux, lignes vides, lignes
de total, colonnes vides, colonnes sans intitulé, bord de zone sans valeur) est
écrit dans `alertes` : le doute se voit, il ne disparaît pas.

Les formules sans valeur calculée ne sont ni des valeurs ni des cellules vides :
une seconde lecture du classeur, sans `data_only`, donne leurs positions. Une
ligne qui n'en contient qu'une n'est donc pas une ligne vide (décision 19) ;
elle est comptée et nommée à part.

Ce que ce module ne fait pas, volontairement :

- il ne profile pas les colonnes (types, cardinalité) : c'est T1.2 ;
- il ne choisit pas de feuille : il décrit chaque feuille, l'appelant choisit.

Usage (depuis la racine du dépôt) :

    .venv/Scripts/python -c "from backend.app.detection import detecter_classeur; print(detecter_classeur('corpus/phase-0/fichiers-utilisateur/VentesAgence.xlsx'))"
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Iterable, Sequence

import openpyxl
from openpyxl.utils import get_column_letter

from backend.app.lecture import est_vide, normaliser, texte

# Un en-tête ne se cherche pas au-delà de la vingt-cinquième ligne : plus bas,
# ce serait un tableau précédé d'un rapport, pas un en-tête de tableau.
LIGNES_CANDIDATES = 25
# Fenêtre de regard sous une ligne candidate : présence des données, puis bascule
# de type texte → nombre.
FENETRE_PRESENCE = 5
FENETRE_BASCULE = 20
# Nombre de lignes plus bas où l'on cherche un libellé répété (un en-tête ne se
# répète pas comme une donnée).
LIGNES_REGARD = 50

RE_TOTAL = re.compile(
    r"^(sous[\s-]?total(?:ux)?|total(?: general)?|totaux?|sommes?|moyennes?)\b"
)

# Seul vocabulaire de confiance du produit : l'écran l'affiche, le contrat
# l'enregistre tel quel (décision 32). Un second vocabulaire demanderait une
# traduction, et une traduction peut se tromper.
FIABLE = "fiable"
A_VERIFIER = "à vérifier"
AMBIGU = "ambigu"
CONFIANCE = (FIABLE, A_VERIFIER, AMBIGU)

# Seuils de confiance : ce sont des conventions, pas des vérités. Elles sont
# écrites ici pour être discutées, pas enfouies dans une condition.
SEUIL_FIABLE = 0.72
SEUIL_ECART_FIABLE = 0.12
SEUIL_A_VERIFIER = 0.55
SEUIL_VOISIN_ENTETE = 0.60


# --------------------------------------------------------------------------
# Lecture des valeurs : `backend/app/lecture.py`, une seule version commune
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# Zone utilisée : la zone qui contient des valeurs, pas celle qu'Excel déclare
# --------------------------------------------------------------------------

def zone_utilisee(grille: Iterable[Sequence[Any]]) -> dict | None:
    """Bornes des cellules qui portent une valeur. `None` si la feuille est vide.

    La zone déclarée par Excel (`ws.dimensions`) peut être plus large : une
    cellule vidée mais encore stylée la prolonge sans ajouter de donnée. Ici
    seule une valeur compte, ce qui donne la zone utile, pas la zone affichée.
    """
    min_ligne = max_ligne = min_colonne = max_colonne = None
    for i, ligne in enumerate(grille):
        for j, valeur in enumerate(ligne):
            if est_vide(valeur):
                continue
            if min_ligne is None or i < min_ligne:
                min_ligne = i
            if max_ligne is None or i > max_ligne:
                max_ligne = i
            if min_colonne is None or j < min_colonne:
                min_colonne = j
            if max_colonne is None or j > max_colonne:
                max_colonne = j
    if min_ligne is None:
        return None
    return {
        "min_ligne": min_ligne + 1,
        "max_ligne": max_ligne + 1,
        "min_colonne": min_colonne + 1,
        "max_colonne": max_colonne + 1,
    }


def reference_zone(zone: dict | None) -> str:
    """Référence Excel d'une zone, par exemple `A1:J29`."""
    if not zone:
        return "—"
    debut = f"{get_column_letter(zone['min_colonne'])}{zone['min_ligne']}"
    fin = f"{get_column_letter(zone['max_colonne'])}{zone['max_ligne']}"
    return f"{debut}:{fin}"


def extraire(grille: Sequence[Sequence[Any]], zone: dict) -> list[list[Any]]:
    """Sous-grille de la zone, complétée à droite pour avoir des lignes égales."""
    nb_colonnes = zone["max_colonne"] - zone["min_colonne"] + 1
    resultat: list[list[Any]] = []
    for i in range(zone["min_ligne"] - 1, zone["max_ligne"]):
        ligne = grille[i] if i < len(grille) else []
        resultat.append(
            [
                ligne[j] if j < len(ligne) else None
                for j in range(zone["min_colonne"] - 1, zone["max_colonne"])
            ]
        )
    for ligne in resultat:
        if len(ligne) < nb_colonnes:
            ligne.extend([None] * (nb_colonnes - len(ligne)))
    return resultat


# --------------------------------------------------------------------------
# Ligne d'en-tête : cinq indices calculés sur les valeurs, aucun sur le nom
# --------------------------------------------------------------------------

def _lignes_fusionnees_horizontales(fusions: Sequence[dict]) -> set[int]:
    return {f["min_ligne"] for f in fusions if f["min_ligne"] == f["max_ligne"]}


def _mediane_remplissage(sous: Sequence[Sequence[Any]], debut: int) -> float:
    comptes = sorted(
        sum(1 for v in sous[i] if not est_vide(v))
        for i in range(debut, min(debut + 30, len(sous)))
        if any(not est_vide(v) for v in sous[i])
    )
    if not comptes:
        return 0.0
    return float(comptes[len(comptes) // 2])


def candidats_entete(
    sous: Sequence[Sequence[Any]],
    decalage: int,
    fusions: Sequence[dict] = (),
) -> list[dict]:
    """Note chaque ligne candidate et rend les candidates triées.

    `decalage` est le numéro de la première ligne de `sous` dans la feuille :
    il permet de rendre des numéros de ligne vrais, pas des indices.
    """
    if len(sous) < 2:
        return []
    limite = min(len(sous) - 1, LIGNES_CANDIDATES)
    signatures = [
        tuple(normaliser(v) for v in ligne) for ligne in sous[: limite + LIGNES_REGARD + 1]
    ]
    candidats: list[dict] = []

    for idx in range(limite):
        ligne = sous[idx]
        cellules = [(j, v) for j, v in enumerate(ligne) if not est_vide(v)]
        if len(cellules) < 2:
            continue
        if not any(
            not est_vide(v) for autre in sous[idx + 1 : idx + 1 + FENETRE_PRESENCE] for v in autre
        ):
            continue

        textes = [v for _, v in cellules if isinstance(v, str)]
        ratio_texte = len(textes) / len(cellules)
        if ratio_texte < 0.6:
            continue

        taux_unicite = len({normaliser(v) for _, v in cellules}) / len(cellules)

        colonnes_avec_donnees = 0
        colonnes_remplies = 0
        for j, _ in cellules:
            dessous = [
                sous[k][j]
                for k in range(idx + 1, len(sous))
                if not est_vide(sous[k][j])
            ]
            if not dessous:
                continue
            colonnes_avec_donnees += 1
            if any(
                not est_vide(sous[k][j])
                for k in range(idx + 1, min(idx + 1 + FENETRE_PRESENCE, len(sous)))
            ):
                colonnes_remplies += 1
        taux_dessous = (
            colonnes_remplies / colonnes_avec_donnees if colonnes_avec_donnees else 0.0
        )

        bascules = 0
        colonnes_texte = 0
        for j, v in cellules:
            if not isinstance(v, str):
                continue
            colonnes_texte += 1
            dessous = [
                sous[k][j]
                for k in range(idx + 1, min(idx + 1 + FENETRE_BASCULE, len(sous)))
                if not est_vide(sous[k][j])
            ]
            if dessous and sum(1 for x in dessous if not isinstance(x, str)) / len(dessous) >= 0.6:
                bascules += 1
        taux_bascule = bascules / colonnes_texte if colonnes_texte else 0.0

        repetitions = 0
        for j, v in cellules:
            cible = normaliser(v)
            if any(
                normaliser(sous[k][j]) == cible and signatures[k] != signatures[idx]
                for k in range(idx + 1, min(idx + 1 + LIGNES_REGARD, len(sous)))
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
        titres = [texte(v).strip() for j, v in cellules if j is not None and isinstance(v, str)]
        candidats.append(
            {
                "ligne": decalage + idx,
                "score": score,
                "nb_cellules": len(cellules),
                "taux_texte": ratio_texte,
                "taux_bascule": taux_bascule,
                "taux_non_repetition": taux_non_repetition,
                "titres": titres[:6],
                "sous_une_fusion": decalage + idx in _lignes_fusionnees_horizontales(fusions),
            }
        )

    candidats.sort(key=lambda c: (-c["score"], c["ligne"]))
    return candidats


def detecter_entete(
    sous: Sequence[Sequence[Any]],
    decalage: int,
    fusions: Sequence[dict] = (),
) -> dict | None:
    """Propose une ligne d'en-tête avec son score, ses indices et sa confiance.

    `None` veut dire « aucun en-tête reconnaissable » : ce n'est pas une erreur,
    c'est une observation qui sera écrite dans les alertes.
    """
    candidats = candidats_entete(sous, decalage, fusions)
    if not candidats:
        return None

    meilleur = candidats[0]
    niveaux = [meilleur["ligne"]]
    deux_niveaux = False
    mediane = _mediane_remplissage(sous, meilleur["ligne"] - decalage + 1)

    def voisin(numero: int) -> dict | None:
        return next((c for c in candidats if c["ligne"] == numero), None)

    dessous = voisin(meilleur["ligne"] + 1)
    dessus = voisin(meilleur["ligne"] - 1)
    if (
        dessous
        and dessous["score"] >= SEUIL_VOISIN_ENTETE
        and (
            meilleur["sous_une_fusion"]
            or (mediane and dessous["nb_cellules"] <= 0.5 * mediane)
        )
    ):
        deux_niveaux = True
        niveaux = [meilleur["ligne"], dessous["ligne"]]
    elif (
        dessus
        and dessus["score"] >= SEUIL_VOISIN_ENTETE
        and (
            dessus["sous_une_fusion"]
            or (mediane and dessus["nb_cellules"] <= 0.5 * mediane)
        )
    ):
        deux_niveaux = True
        niveaux = [dessus["ligne"], meilleur["ligne"]]

    au_dessus = [c for c in candidats if c["ligne"] < meilleur["ligne"]]
    ecart = meilleur["score"] - (au_dessus[0]["score"] if au_dessus else 0.0)
    suivant = voisin(meilleur["ligne"] + 1)
    if deux_niveaux:
        confiance = A_VERIFIER
    elif (
        meilleur["score"] >= SEUIL_FIABLE
        and ecart >= SEUIL_ECART_FIABLE
        and not (suivant and suivant["score"] >= meilleur["score"] - 0.10)
    ):
        confiance = FIABLE
    elif meilleur["score"] >= SEUIL_A_VERIFIER:
        confiance = A_VERIFIER
    else:
        confiance = AMBIGU

    return {
        "ligne": niveaux[0],
        "niveaux": niveaux,
        "deux_niveaux": deux_niveaux,
        "score": meilleur["score"],
        "ecart_avec_le_suivant": ecart,
        "confiance": confiance,
        "candidats": [
            {
                "ligne": c["ligne"],
                "score": c["score"],
                "titres": c["titres"],
                "sous_une_fusion": c["sous_une_fusion"],
            }
            for c in candidats[:3]
        ],
    }


# --------------------------------------------------------------------------
# Lignes de données : ce qui reste après l'en-tête, rien d'écarté en silence
# --------------------------------------------------------------------------

def _entete_impose(sous: Sequence[Sequence[Any]], decalage: int, ligne: int) -> dict:
    """En-tête fixé par l'utilisateur, à la ligne qu'il a indiquée.

    Aucun score, aucune confiance calculée : la détection n'est pas consultée.
    La confiance reste un mot du seul vocabulaire du produit, `à vérifier`,
    parce que l'application n'a rien vérifié (décision 32).
    """
    index = ligne - decalage
    valeurs = sous[index] if 0 <= index < len(sous) else ()
    return {
        "ligne": ligne,
        "niveaux": [ligne],
        "deux_niveaux": False,
        "score": None,
        "ecart_avec_le_suivant": None,
        "confiance": A_VERIFIER,
        "candidats": [],
        "titres": [texte(v) for v in valeurs if not est_vide(v)],
        "impose": True,
    }


def analyser_donnees(
    sous: Sequence[Sequence[Any]],
    decalage: int,
    entete: dict | None,
    formules: Iterable[tuple[int, int]] = (),
) -> dict:
    """Compte les lignes de données et nomme celles qui gênent.

    `derniere_ligne` est la dernière ligne qui porte une valeur, même si elle
    est un total : constater la fin de la zone et décider quoi exclure sont deux
    choses différentes. Les lignes écartées sont listées, jamais retirées en
    silence.

    `formules` donne les positions (ligne, colonne) des formules sans valeur
    calculée, dans les coordonnées de `sous`. Une ligne qui n'en contient qu'une
    n'est pas vide : elle est comptée et nommée à part (décision 19).
    """
    if entete is None:
        return {
            "premiere_ligne": None,
            "derniere_ligne": None,
            "nb_retenues": 0,
            "lignes_vides": [],
            "lignes_de_total": [],
            "lignes_entete_repete": [],
            "lignes_formule": [],
            "nb_colonnes_entete": 0,
        }

    lignes_de_formule = {ligne for ligne, _ in formules}

    fin_entete = entete["niveaux"][-1]
    nb_colonnes_entete = sum(
        1 for v in sous[fin_entete - decalage] if not est_vide(v)
    )
    reference = tuple(normaliser(v) for v in sous[fin_entete - decalage])

    vides: list[int] = []
    totaux: list[dict] = []
    repetees: list[int] = []
    formules_seules: list[int] = []
    retenues = 0
    derniere = None

    for i in range(fin_entete - decalage + 1, len(sous)):
        numero = decalage + i
        ligne = sous[i]
        cellules = [v for v in ligne if not est_vide(v)]
        if not cellules:
            if i in lignes_de_formule:
                # Sans valeur, mais pas vide : la ligne est gardée et nommée.
                formules_seules.append(numero)
                retenues += 1
                continue
            vides.append(numero)
            continue
        derniere = numero
        if tuple(normaliser(v) for v in ligne) == reference:
            repetees.append(numero)
            continue
        libelle = next(
            (v for v in cellules if isinstance(v, str) and RE_TOTAL.match(normaliser(v))),
            None,
        )
        if libelle is not None and len(cellules) <= max(2, nb_colonnes_entete - 1):
            totaux.append({"ligne": numero, "libelle": texte(libelle)})
            continue
        retenues += 1

    return {
        "premiere_ligne": fin_entete + 1 if derniere else None,
        "derniere_ligne": derniere,
        "nb_retenues": retenues,
        "lignes_vides": vides,
        "lignes_de_total": totaux,
        "lignes_entete_repete": repetees,
        "lignes_formule": formules_seules,
        "nb_colonnes_entete": nb_colonnes_entete,
    }


def analyser_colonnes(
    sous: Sequence[Sequence[Any]],
    entete: dict | None,
    decalage: int,
    colonne_debut: int = 1,
    formules: Iterable[tuple[int, int]] = (),
) -> dict:
    """Colonnes entièrement vides, et colonnes remplies sans intitulé.

    La zone utile écarte les bords vides : une colonne vide ne peut donc être
    qu'à l'intérieur, entre deux colonnes qui portent des valeurs. Elle est
    nommée par sa lettre Excel, jamais retirée : l'utilisateur décide (A2).

    Un intitulé se cherche sur tous les niveaux de l'en-tête : dans un en-tête
    à deux niveaux, le nom d'une colonne peut être au-dessus, sur une fusion.

    Une colonne qui ne porte que des formules sans valeur calculée n'est pas
    vide : dire « entièrement vide » serait faux (décision 19).
    """
    if not sous:
        return {"vides": [], "sans_intitule": []}

    colonnes_formule = {j for _, j in formules}

    intitules: set[int] = set()
    if entete is not None:
        for niveau in entete["niveaux"]:
            index = niveau - decalage
            if 0 <= index < len(sous):
                intitules.update(
                    j for j, valeur in enumerate(sous[index]) if not est_vide(valeur)
                )

    vides: list[str] = []
    sans_intitule: list[str] = []
    for j in range(max(len(ligne) for ligne in sous)):
        lettre = get_column_letter(colonne_debut + j)
        remplies = any(
            j < len(ligne) and not est_vide(ligne[j]) for ligne in sous
        )
        if not remplies:
            if j not in colonnes_formule:
                vides.append(lettre)
        elif entete is not None and j not in intitules:
            sans_intitule.append(lettre)
    return {"vides": vides, "sans_intitule": sans_intitule}


def _liste_courte(lettres: Sequence[str]) -> str:
    """Douze lettres de colonnes au plus, la suite annoncée par `…`.

    Une liste coupée sans le dire ferait croire à une colonne de moins.
    """
    return ", ".join(lettres[:12]) + ("…" if len(lettres) > 12 else "")


# --------------------------------------------------------------------------
# Analyse d'une feuille
# --------------------------------------------------------------------------

def detecter_feuille(
    grille: Sequence[Sequence[Any]],
    dimensions_excel: str = "—",
    fusions: Sequence[dict] = (),
    nom: str = "",
    etat: str = "visible",
    formules: Iterable[tuple[int, int]] = (),
    entete_ligne: int | None = None,
    plage: dict | None = None,
) -> dict:
    """Zone utilisée, zone utile, en-tête, lignes de données, alertes.

    `formules` donne les positions (ligne, colonne) des formules sans valeur
    calculée, dans les coordonnées de la feuille.

    `plage` et `entete_ligne` servent la correction manuelle de l'écran E2
    (tâche T1.6) : `plage` remplace la zone lue dans les valeurs et s'applique
    telle quelle, `entete_ligne` fixe l'en-tête au lieu de le chercher. Le score
    de l'en-tête vaut alors `None` : aucune détection n'a eu lieu, et un score
    repris d'une autre zone serait un chiffre inventé.
    """
    zone = plage if plage is not None else zone_utilisee(grille)
    if zone is None:
        return {
            "feuille": nom,
            "etat": etat,
            "zone_excel": dimensions_excel,
            "zone_utilisee": None,
            "reference_utilisee": "—",
            "entete": None,
            "donnees": analyser_donnees([], 0, None),
            "colonnes": {"vides": [], "sans_intitule": []},
            "alertes": ["feuille entièrement vide : aucune zone, aucun en-tête"],
        }

    sous = extraire(grille, zone)
    hauteur = len(sous)
    largeur = zone["max_colonne"] - zone["min_colonne"] + 1
    dans_zone = [
        (ligne - zone["min_ligne"], colonne - zone["min_colonne"])
        for ligne, colonne in formules
        if 0 <= ligne - zone["min_ligne"] < hauteur
        and 0 <= colonne - zone["min_colonne"] < largeur
    ]
    entete = (
        _entete_impose(sous, zone["min_ligne"], entete_ligne)
        if entete_ligne is not None
        else detecter_entete(sous, zone["min_ligne"], fusions)
    )
    donnees = analyser_donnees(sous, zone["min_ligne"], entete, dans_zone)
    colonnes = analyser_colonnes(
        sous, entete, zone["min_ligne"], zone["min_colonne"], dans_zone
    )
    alertes: list[str] = []

    if entete is None:
        alertes.append(
            "aucun en-tête reconnaissable : aucune ligne ne ressemble à une ligne "
            "d'intitulés (texte majoritaire, valeurs distinctes, données en dessous)"
        )
    elif entete.get("impose"):
        alertes.append(
            "en-tête fixé par vous : aucune détection d'en-tête n'a été faite"
        )
        if donnees["nb_retenues"] == 0:
            alertes.append("aucune ligne de données après l'en-tête")
    else:
        if entete["deux_niveaux"]:
            alertes.append(
                f"en-tête sur deux niveaux probable (lignes {entete['niveaux'][0]} et "
                f"{entete['niveaux'][1]})"
            )
        if entete["ligne"] > 1:
            alertes.append(
                f"en-tête décalé : {entete['ligne'] - 1} ligne(s) au-dessus de lui "
                "(titre, commentaire ou ligne vide)"
            )
        if entete["confiance"] != FIABLE:
            alertes.append(
                f"en-tête peu sûr : {entete['confiance']} (score {entete['score']:.2f})"
            )
        if donnees["nb_retenues"] == 0:
            alertes.append("aucune ligne de données après l'en-tête")

    if donnees["lignes_vides"]:
        alertes.append(
            f"{len(donnees['lignes_vides'])} ligne(s) vide(s) dans la zone : "
            + ", ".join(map(str, donnees["lignes_vides"][:10]))
        )
    if donnees["lignes_de_total"]:
        alertes.append(
            f"{len(donnees['lignes_de_total'])} ligne(s) de total ou sous-total : "
            + ", ".join(
                f"{t['ligne']} « {t['libelle']} »" for t in donnees["lignes_de_total"][:6]
            )
        )
    if donnees["lignes_entete_repete"]:
        alertes.append(
            "en-tête répété dans le corps : ligne(s) "
            + ", ".join(map(str, donnees["lignes_entete_repete"][:5]))
        )
    if donnees["lignes_formule"]:
        alertes.append(
            f"{len(donnees['lignes_formule'])} ligne(s) avec une formule sans valeur "
            "calculée : "
            + ", ".join(map(str, donnees["lignes_formule"][:10]))
            + " — gardée(s) comme données, aucune valeur inventée"
        )
    if colonnes["vides"]:
        alertes.append(
            f"{len(colonnes['vides'])} colonne(s) entièrement vide(s) : "
            + _liste_courte(colonnes["vides"])
        )
    if colonnes["sans_intitule"]:
        alertes.append(
            "colonne(s) remplie(s) sans intitulé : "
            + _liste_courte(colonnes["sans_intitule"])
        )

    if plage is None and dimensions_excel not in ("—", reference_zone(zone)):
        alertes.append(
            f"zone déclarée par Excel {dimensions_excel}, zone qui porte des valeurs "
            f"{reference_zone(zone)} : le bord sans valeur n'est pas une donnée"
        )

    return {
        "feuille": nom,
        "etat": etat,
        "zone_excel": dimensions_excel,
        "zone_utilisee": zone,
        "reference_utilisee": reference_zone(zone),
        "entete": entete,
        "donnees": donnees,
        "colonnes": colonnes,
        "alertes": alertes,
    }


# --------------------------------------------------------------------------
# Analyse d'un classeur
# --------------------------------------------------------------------------

def _formules(ws) -> list[tuple[int, int]]:
    """Positions des cellules qui portent une formule, en coordonnées de feuille.

    À lire sur un classeur ouvert **sans** `data_only` : c'est le seul moyen de
    voir une formule dont Excel n'a enregistré aucune valeur.
    """
    return [
        (cellule.row, cellule.column)
        for ligne in ws.iter_rows()
        for cellule in ligne
        if isinstance(cellule.value, str) and cellule.value.startswith("=")
    ]


def _fusions(ws) -> list[dict]:
    return [
        {
            "min_ligne": plage.min_row,
            "max_ligne": plage.max_row,
            "min_colonne": plage.min_col,
            "max_colonne": plage.max_col,
            "reference": str(plage),
        }
        for plage in ws.merged_cells.ranges
    ]


def _lire_onglet(formules, onglet) -> dict:
    """Matière d'une feuille : grille, fusions, formules, dimensions, état."""
    return {
        "nom": onglet.title,
        "grille": [list(ligne) for ligne in onglet.iter_rows(values_only=True)],
        "fusions": _fusions(onglet),
        "formules": _formules(formules[onglet.title]),
        "dimensions": onglet.dimensions,
        "etat": "masquée" if onglet.sheet_state != "visible" else "visible",
        # Point de départ des numéros de série de dates : 1900 pour un classeur
        # Windows, 1904 pour un classeur Mac. Il est dans le fichier, il ne se
        # suppose pas (décision 20).
        "epoch": onglet.parent.epoch,
    }


def lire_feuille(chemin: str | Path, feuille: str) -> dict | None:
    """Matière d'une feuille désignée par son nom. `None` si elle n'existe pas.

    Sert à l'écran E2 (tâche T1.6), qui analyse une seule feuille, celle que
    l'utilisateur a choisie, et au traitement des dates (T1.7), qui a besoin
    des valeurs brutes d'une colonne. Les deux lectures sont fermées.
    """
    chemin = Path(chemin)
    valeurs = openpyxl.load_workbook(chemin, data_only=True)
    formules = openpyxl.load_workbook(chemin, data_only=False)
    try:
        if feuille not in valeurs.sheetnames:
            return None
        return _lire_onglet(formules, valeurs[feuille])
    finally:
        valeurs.close()
        formules.close()


def detecter_classeur(chemin: str | Path) -> dict:
    """Décrit chaque feuille d'un classeur, sans en choisir une.

    Les valeurs sont lues par ce qu'Excel a enregistré (`data_only`). Une seconde
    lecture, sans `data_only`, donne les positions des formules : une formule sans
    valeur enregistrée n'est donc ni une valeur, ni une cellule vide (décision 19).
    """
    chemin = Path(chemin)
    valeurs = openpyxl.load_workbook(chemin, data_only=True)
    formules = openpyxl.load_workbook(chemin, data_only=False)
    try:
        feuilles = [
            detecter_feuille(
                lu["grille"],
                dimensions_excel=lu["dimensions"],
                fusions=lu["fusions"],
                nom=lu["nom"],
                etat=lu["etat"],
                formules=lu["formules"],
            )
            for lu in (_lire_onglet(formules, ws) for ws in valeurs.worksheets)
        ]
    finally:
        valeurs.close()
        formules.close()
    return {"fichier": chemin.name, "feuilles": feuilles}


def feuille_la_plus_remplie(resultat: dict) -> dict | None:
    """Feuille qui porte le plus de cellules remplies, en cas d'absence de choix.

    C'est une heuristique d'affichage, annoncée comme telle : elle ne remplace
    pas le choix de l'utilisateur. À égalité, la première feuille l'emporte.
    """
    candidates = [f for f in resultat["feuilles"] if f["zone_utilisee"]]
    if not candidates:
        return None

    def volume(feuille: dict) -> int:
        zone = feuille["zone_utilisee"]
        return (zone["max_ligne"] - zone["min_ligne"] + 1) * (
            zone["max_colonne"] - zone["min_colonne"] + 1
        )

    return max(candidates, key=volume)
