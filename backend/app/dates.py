#!/usr/bin/env python3
"""Dates d'un classeur — numéros de série et question jour/mois (tâche T1.7).

Une date s'écrit de trois façons dans un classeur Excel : une vraie date, un
texte qui se lit comme une date, un nombre qui est un numéro de série. Les deux
premières se lisent avec `profilage.date_ecrite` ; la troisième a besoin du
point de départ du classeur, 1900 ou 1904, que le fichier porte (décision 20).

Ce module ne devine rien :

- un nombre n'est proposé comme date que si la colonne porte **déjà** une date,
  réelle ou écrite : sinon un montant de 46093 deviendrait une date ;
- deux écritures indiscernables (`03/04/2026`) posent une **question** avec les
  deux lectures et leurs dates, jamais une réponse choisie à votre place ;
- la conversion n'a lieu qu'après une réponse. Sans réponse, la valeur reste
  telle quelle et la raison est écrite ;
- aucun fichier n'est modifié : le résultat est une liste de conversions, que
  l'écran et le contrat de dataset garderont (T1.3, T1.8).

Usage :

    from backend.app.dates import analyser_fichier, appliquer_fichier

    analyser_fichier("PANNES.xlsx", "Pannes", "A")
    appliquer_fichier(
        "PANNES.xlsx", "Pannes", "A", {"jour_mois": "jj/mm", "series": True}
    )
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from openpyxl.utils import column_index_from_string
from openpyxl.utils.datetime import from_excel

from backend.app.ecran import lire_fichier
from backend.app.importation import FichierRefuse
from backend.app.lecture import est_vide, texte, valeur
from backend.app.profilage import ORDRE_JOUR, ORDRE_MOIS, ORDRES, date_ecrite

NB_EXEMPLES = 5
MOTIF = "%d/%m/%Y"


def lire_serie(valeur: object, epoch: datetime) -> date | None:
    """Date d'un numéro de série Excel, ou `None` si le nombre n'en est pas un.

    `epoch` vient du classeur : openpyxl lit le drapeau 1900/1904 du fichier.
    La conversion est celle d'Excel, y compris son 29 février 1900 inexistant.
    """
    if isinstance(valeur, bool) or not isinstance(valeur, (int, float)):
        return None
    # Le numéro 1 est le premier jour du classeur. Au-delà de l'an 9999, la
    # conversion déborde : la valeur n'est pas une date, et openpyxl le dit.
    if valeur < 1:
        return None
    try:
        return from_excel(valeur, epoch).date()
    except (ValueError, OverflowError):
        return None


def _jour_mois(valeur: object) -> dict:
    """Les deux lectures d'une date ambiguë, avec leur résultat."""
    jour = date_ecrite(valeur, ORDRE_JOUR)
    mois = date_ecrite(valeur, ORDRE_MOIS)
    return {
        ORDRE_JOUR: jour[0].strftime(MOTIF) if jour else None,
        ORDRE_MOIS: mois[0].strftime(MOTIF) if mois else None,
    }


def analyser_colonne(
    valeurs: list,
    epoch: datetime,
    intitule: str = "",
    premiere_ligne: int = 1,
    numeros: list[int] | None = None,
    reponses: dict | None = None,
) -> dict:
    """Faits d'une colonne de dates et questions à poser. Aucune conversion.

    `numeros` sert quand les lignes ne se suivent pas (une ligne vide écartée
    au milieu) : chaque exemple porte alors son vrai numéro de ligne.

    `reponses` porte une réponse déjà donnée (`jour_mois`, `series`) : la
    question correspondante n'est plus posée, et une date ambiguë répondue ne
    compte plus comme ambiguë (décision 45). Sans réponse, les faits sont ceux
    du fichier brut.
    """
    ordre = (reponses or {}).get("jour_mois")
    series_repondue = (reponses or {}).get("series")
    if numeros is None:
        numeros = list(range(premiere_ligne, premiere_ligne + len(valeurs)))
    dates_reelles = 0
    dates_texte = 0
    ambigues: list[tuple[int, object]] = []
    series: list[tuple[int, object]] = []
    non_lues: list[tuple[int, object]] = []

    for numero, valeur in zip(numeros, valeurs):
        if est_vide(valeur):
            continue
        if isinstance(valeur, (datetime, date)):
            dates_reelles += 1
            continue
        lue = date_ecrite(valeur, ordre or ORDRE_JOUR)
        if lue is not None:
            dates_texte += 1
            if lue[1] and ordre is None:
                ambigues.append((numero, valeur))
            continue
        if lire_serie(valeur, epoch) is not None:
            series.append((numero, valeur))
            continue
        non_lues.append((numero, valeur))

    questions: list[dict] = []
    if ambigues:
        questions.append(
            {
                "type": "jour_mois",
                "question": "Ces dates se lisent-elles jour puis mois, ou mois "
                "puis jour ?",
                "choix": list(ORDRES),
                "nb": len(ambigues),
                "exemples": [
                    {"ligne": n, "valeur": texte(v), **_jour_mois(v)}
                    for n, v in ambigues[:NB_EXEMPLES]
                ],
            }
        )
    if series and (dates_reelles or dates_texte) and series_repondue is None:
        questions.append(
            {
                "type": "series",
                "question": "Ces nombres sont-ils des dates Excel "
                "(numéros de série) ?",
                "choix": [True, False],
                "nb": len(series),
                "exemples": [
                    {
                        "ligne": n,
                        "valeur": texte(v),
                        "date": lire_serie(v, epoch).strftime(MOTIF),
                    }
                    for n, v in series[:NB_EXEMPLES]
                ],
            }
        )

    alertes: list[str] = []
    if non_lues:
        exemples = ", ".join(f"ligne {n} « {texte(v)} »" for n, v in non_lues[:3])
        alertes.append(
            f"{len(non_lues)} valeur(s) non lue(s) comme une date : {exemples}"
        )
    if series and not (dates_reelles or dates_texte):
        alertes.append(
            f"{len(series)} nombre(s) pourraient être des dates, mais la colonne ne "
            "porte aucune date : rien n'est proposé"
        )
    heures = [v for _, v in series if isinstance(v, float) and v != int(v)]
    if heures:
        alertes.append(
            f"{len(heures)} numéro(s) de série portent une heure : l'heure ne sera "
            "pas gardée"
        )

    return {
        "intitule": intitule,
        "nb_lignes": len(valeurs),
        "dates_reelles": dates_reelles,
        "dates_texte": dates_texte,
        "ambigues": len(ambigues),
        "series": len(series),
        "non_lues": len(non_lues),
        "questions": questions,
        "alertes": alertes,
    }


def _conversion(numero: int, avant: object, apres: date, regle: str) -> dict:
    return {
        "ligne": numero,
        "avant": texte(avant),
        "apres": apres.strftime(MOTIF),
        "regle": regle,
    }


def verifier_reponses(reponses: dict | None) -> None:
    """Vérifie une réponse aux dates. Lève `FichierRefuse` si elle est inconnue.

    Une seule vérification pour tout le produit : `appliquer`, `POST /dates`,
    `POST /colonne` et `POST /colonnes` refusent donc la même valeur avec la
    même phrase. Une réponse inconnue ne doit pas passer pour « pas encore
    répondu ».
    """
    ordre = (reponses or {}).get("jour_mois")
    if ordre is not None and ordre not in ORDRES:
        raise FichierRefuse(
            "reponse",
            f"« {ordre} » n'est pas un ordre de lecture : {' ou '.join(ORDRES)}",
        )
    series = (reponses or {}).get("series")
    if series is not None and not isinstance(series, bool):
        raise FichierRefuse(
            "reponse", "la réponse aux numéros de série vaut oui ou non"
        )


def convertir(
    valeur: object, epoch: datetime, reponses: dict
) -> tuple[date | None, str]:
    """Date d'une valeur selon les réponses, ou la raison de la laisser telle quelle.

    Une seule règle pour tout le produit : `appliquer` et la lecture d'un
    contrat (`donnees.lire_contrat`) passent par ici, donc une valeur ne peut
    pas être convertie d'une façon à l'écran et d'une autre à la lecture.

    Le second membre est la règle appliquée quand une date est rendue, la
    raison du refus sinon. Une valeur vide ou déjà une vraie date n'est pas
    une conversion : c'est au lecteur de la garder telle quelle.
    """
    verifier_reponses(reponses)
    ordre = reponses.get("jour_mois")
    series = reponses.get("series")

    serie = lire_serie(valeur, epoch)
    if serie is not None:
        if series is True:
            return serie, "numéro de série Excel"
        return None, (
            "nombre laissé tel quel : la question des numéros de série n'a pas "
            "reçu « oui »"
        )
    # Sans réponse, le jour d'abord sert seulement à reconnaître l'ambiguïté,
    # pas à convertir : voir la branche ci-dessous.
    lue = date_ecrite(valeur, ordre or ORDRE_JOUR)
    if lue is None:
        return None, "valeur non lue comme une date avec ce choix"
    jour, ambigu = lue
    if ambigu and ordre is None:
        return None, "date ambiguë : la question jour/mois n'a pas reçu de réponse"
    return jour, f"date écrite ({ordre})" if ordre else "date écrite, sans ambiguïté"


def appliquer(
    valeurs: list,
    epoch: datetime,
    reponses: dict,
    premiere_ligne: int = 1,
) -> dict:
    """Applique les réponses : conversions nommées, valeurs laissées telles quelles.

    `reponses` porte `jour_mois` (`jj/mm`, `mm/jj` ou `None`) et `series`
    (`True`, `False` ou `None`). Une réponse absente n'est pas une réponse
    par défaut : la valeur reste telle quelle, avec sa raison.
    """
    verifier_reponses(reponses)

    conversions: list[dict] = []
    restantes: list[dict] = []
    for numero, valeur in enumerate(valeurs, start=premiere_ligne):
        if est_vide(valeur) or isinstance(valeur, (datetime, date)):
            continue
        jour, motif = convertir(valeur, epoch, reponses)
        if jour is None:
            restantes.append(
                {"ligne": numero, "valeur": texte(valeur), "raison": motif}
            )
        else:
            conversions.append(_conversion(numero, valeur, jour, motif))

    alertes = []
    if restantes:
        alertes.append(
            f"{len(restantes)} valeur(s) laissée(s) telle(s) quelle(s) : les raisons "
            "sont dans `restantes`"
        )
    return {
        "nb_converties": len(conversions),
        "conversions": conversions,
        "restantes": restantes,
        "alertes": alertes,
    }


def _colonne(
    fichier: str, feuille: str, colonne: str, dossier: str | Path | None
) -> dict:
    """Valeurs brutes d'une colonne, sur les lignes de données de la feuille."""
    lu = lire_fichier(fichier, feuille, dossier=dossier)
    etat = lu["etat"]
    grille = lu["grille"]

    lettre = colonne.strip().upper()
    try:
        index = column_index_from_string(lettre)
    except ValueError:
        raise FichierRefuse(
            "colonne", f"« {colonne} » n'est pas une lettre de colonne"
        ) from None

    zone = etat["zone_utilisee"]
    if zone is None or etat["donnees"]["nb_retenues"] == 0:
        raise FichierRefuse(
            "donnees", f"« {feuille} » : aucune ligne de données à analyser"
        )
    if not zone["min_colonne"] <= index <= zone["max_colonne"]:
        raise FichierRefuse(
            "colonne",
            f"« {feuille} » : la colonne {lettre} sort de la zone utile "
            f"{etat['reference_utilisee']}",
        )

    entete = etat["entete"]
    # La détection connaît le dernier niveau de l'en-tête : un en-tête sur deux
    # lignes ne fait pas de sa seconde ligne une donnée (correction T1.13).
    premiere = etat["donnees"]["premiere_ligne"] or zone["min_ligne"]
    derniere = etat["donnees"]["derniere_ligne"] or zone["max_ligne"]
    if premiere > derniere:
        raise FichierRefuse(
            "donnees", f"« {feuille} » : aucune ligne de données sous l'en-tête"
        )

    intitule = texte(valeur(grille, entete["ligne"], index)) if entete else ""
    return {
        "lettre": lettre,
        "intitule": intitule,
        "premiere_ligne": premiere,
        "valeurs": [valeur(grille, n, index) for n in range(premiere, derniere + 1)],
        "epoch": lu["epoch"],
    }


def analyser_fichier(
    fichier: str,
    feuille: str,
    colonne: str,
    dossier: str | Path | None = None,
) -> dict:
    """Faits et questions d'une colonne, sans rien convertir."""
    lu = _colonne(fichier, feuille, colonne, dossier)
    return {
        "fichier": fichier,
        "feuille": feuille,
        "colonne": lu["lettre"],
        "premiere_ligne": lu["premiere_ligne"],
        **analyser_colonne(
            lu["valeurs"], lu["epoch"], lu["intitule"], lu["premiere_ligne"]
        ),
    }


def appliquer_fichier(
    fichier: str,
    feuille: str,
    colonne: str,
    reponses: dict,
    dossier: str | Path | None = None,
) -> dict:
    """Applique les réponses à une colonne. Le fichier n'est pas touché."""
    lu = _colonne(fichier, feuille, colonne, dossier)
    return {
        "fichier": fichier,
        "feuille": feuille,
        "colonne": lu["lettre"],
        "intitule": lu["intitule"],
        "reponses": {
            "jour_mois": reponses.get("jour_mois"),
            "series": reponses.get("series"),
        },
        **appliquer(lu["valeurs"], lu["epoch"], reponses, lu["premiere_ligne"]),
    }
