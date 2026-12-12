#!/usr/bin/env python3
"""Écran E3 — validation des colonnes (tâche T1.8).

Ce module prépare ce que l'écran E3 affiche, et rien de plus :

- une ligne par colonne de la zone utile : sa lettre, son intitulé, le type et
  le rôle **proposés**, la complétude, la confiance et ses alertes ;
- pour chaque colonne, un aperçu borné de ses valeurs, avec la raison de chaque
  valeur fautive ;
- les lignes que la détection écarte (vides, total, en-tête répété), nommées ;
- la question des dates quand la colonne en pose une (tâche T1.7) ;
- le **recalcul** d'une colonne pour le type que vous choisissez (tâche
  T1.9) : les valeurs qui ne passent pas ce type, avec leur raison ;
- la **validation** : le contrat de dataset (tâche T1.3) est construit avec les
  choix de l'écran, ou refusé avec la liste de tout ce qui bloque.

Trois règles tenues :

- **proposer n'est pas décider** : le type et le rôle viennent d'une règle
  écrite (`ROLE_PAR_TYPE`), la confiance de faits mesurés, et l'écran peut
  tout changer ;
- **un intitulé ne s'invente pas** : une colonne sans intitulé garde sa lettre
  et une alerte, jamais un nom fabriqué ;
- **le profil décrit les lignes de données** : les lignes écartées sont
  listées à part, et le profil se calcule sans elles.

La validation n'écrit aucun fichier : l'enregistrement du contrat est la tâche
T1.11, l'exclusion de lignes par vous la tâche T1.12.

Usage :

    from backend.app.validation import colonnes_fichier, profil_type, valider_fichier

    colonnes_fichier("PANNES.xlsx", "Pannes")
    profil_type("PANNES.xlsx", "Pannes", "C", "texte")
    valider_fichier("PANNES.xlsx", "Pannes")
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Sequence

from openpyxl.utils import column_index_from_string, get_column_letter

from backend.app.contrat import ContratInvalide, construire_contrat
from backend.app.dates import analyser_colonne
from backend.app.detection import A_VERIFIER, AMBIGU, FIABLE
from backend.app.ecran import CHAMPS, lire_fichier
from backend.app.importation import FichierRefuse
from backend.app.lecture import est_vide, texte, valeur
from backend.app.profilage import TYPES, profiler_colonne

# Rôle proposé pour un type de colonne. C'est une convention, écrite ici pour
# être discutée, pas une vérité : l'écran peut changer chaque rôle.
ROLE_PAR_TYPE = {
    "date": "date",
    "entier": "mesure",
    "décimal": "mesure",
    "texte": "dimension",
    "booléen": "dimension",
    "mixte": "dimension",
    "vide": "ignorée",
}

# L'écran affiche au plus ces valeurs par colonne. Au-delà, l'aperçu coûte cher
# et n'apprend rien : les comptes disent le reste.
NB_VALEURS = 20


# --------------------------------------------------------------------------
# Lecture de la feuille : une seule lecture, celle de l'écran E2
# --------------------------------------------------------------------------

def _intitule(
    grille: Sequence[Sequence[object]], niveaux: Sequence[int], colonne: int
) -> str:
    """Intitulé lu dans l'en-tête : le dernier niveau qui porte un texte.

    Dans un en-tête à deux niveaux, le niveau bas est le plus précis. Si aucun
    niveau ne nomme la colonne, le résultat est vide : c'est une observation,
    pas une raison d'inventer un nom.
    """
    for ligne in reversed(niveaux):
        contenu = valeur(grille, ligne, colonne)
        if not est_vide(contenu):
            return texte(contenu).strip()
    return ""


def zone_demandee(valeurs: dict | None) -> dict | None:
    """Zone corrigée demandée, ou refus nommé si les cinq nombres manquent.

    Une zone est un tout : quatre nombres sur cinq décriraient une plage que
    personne n'a demandée.
    """
    if not valeurs:
        return None
    remplis = {champ: valeurs.get(champ) for champ in CHAMPS}
    donnes = [champ for champ, contenu in remplis.items() if contenu is not None]
    if not donnes:
        return None
    if len(donnes) != len(CHAMPS):
        manquants = ", ".join(champ for champ in CHAMPS if remplis[champ] is None)
        raise FichierRefuse(
            "zone",
            f"les cinq nombres de la zone vont ensemble ; il manque : {manquants}",
        )
    return dict(remplis)


def _lignes(etat: dict, zone: dict) -> tuple[int, int]:
    """Première et dernière ligne lues : sous l'en-tête jusqu'à la dernière valeur."""
    entete = etat["entete"]
    premiere = (entete["ligne"] + 1) if entete else zone["min_ligne"]
    derniere = etat["donnees"]["derniere_ligne"] or zone["max_ligne"]
    return premiere, derniere


def _ecartees(etat: dict) -> list[dict]:
    """Lignes que la détection nomme hors données, avec leur raison."""
    donnees = etat["donnees"]
    lignes = [{"ligne": n, "raison": "ligne vide"} for n in donnees["lignes_vides"]]
    lignes += [
        {"ligne": total["ligne"], "raison": f"ligne de total « {total['libelle']} »"}
        for total in donnees["lignes_de_total"]
    ]
    lignes += [
        {"ligne": n, "raison": "en-tête répété dans le corps"}
        for n in donnees["lignes_entete_repete"]
    ]
    return sorted(lignes, key=lambda ligne: ligne["ligne"])


# --------------------------------------------------------------------------
# Une colonne : profil, faits de dates, confiance
# --------------------------------------------------------------------------

def _confiance(intitule: str, profil: dict, questions: list) -> str:
    """Confiance d'une colonne, dans le seul vocabulaire du produit.

    `ambigu` quand une question attend une réponse : la colonne ne peut pas
    être validée en silence. `à vérifier` quand un fait empêche de la dire
    fiable : pas d'intitulé, aucune valeur, ou des valeurs fautives.
    """
    if questions:
        return AMBIGU
    if not intitule or profil["nb_remplies"] == 0 or profil["fautives_total"]:
        return A_VERIFIER
    return FIABLE


def _apercu_valeurs(
    grille: Sequence[Sequence[object]],
    colonne: int,
    numeros: Sequence[int],
    profil: dict,
) -> list[dict]:
    """Valeurs de la colonne, bornées, avec la raison des valeurs fautives.

    La raison vient du profil : une valeur fautive n'est jamais reformatée ni
    corrigée, elle est affichée telle quelle avec ce qui cloche.
    """
    raisons = {faute["ligne"]: faute["raison"] for faute in profil["valeurs_fautives"]}
    raisons.update(
        {absence["ligne"]: "absence écrite" for absence in profil["absences_ecrites"]}
    )
    return [
        {
            "ligne": numero,
            "valeur": texte(valeur(grille, numero, colonne)),
            "raison": raisons.get(numero),
        }
        for numero in numeros[:NB_VALEURS]
    ]


def _colonne(
    grille: Sequence[Sequence[object]],
    epoch: datetime,
    colonne: int,
    niveaux: Sequence[int],
    numeros: Sequence[int],
    type_impose: str | None = None,
) -> dict:
    """Profil proposé d'une colonne et ses faits de dates.

    Les faits de dates ne sont calculés que si la colonne porte **déjà** une
    date, réelle ou écrite : une colonne de montants ne reçoit pas d'alerte
    « ces nombres pourraient être des dates » (décision 36).
    `type_impose` remplace le type proposé par le type choisi (tâche T1.9) :
    les fautes, la confiance et les alertes décrivent alors ce type.
    """
    intitule = _intitule(grille, niveaux, colonne)
    valeurs = [valeur(grille, numero, colonne) for numero in numeros]
    # Toutes les fautes, pas seulement les dix premiers exemples : l'aperçu
    # affiche vingt valeurs et chacune doit porter sa raison.
    profil = profiler_colonne(
        valeurs, intitule, numeros=numeros, limite=len(valeurs), type_impose=type_impose
    )
    faits = analyser_colonne(valeurs, epoch, intitule, numeros=numeros)

    lettre = get_column_letter(colonne)
    alertes = list(profil["alertes"])
    if not intitule:
        alertes.insert(
            0, f"colonne sans intitulé dans le fichier : nommée « {lettre} »"
        )
    if faits["dates_reelles"] + faits["dates_texte"] > 0:
        alertes.extend(faits["alertes"])
        dates = {
            cle: faits[cle]
            for cle in (
                "dates_reelles",
                "dates_texte",
                "ambigues",
                "series",
                "non_lues",
                "questions",
            )
        }
    else:
        dates = None

    return {
        "lettre": lettre,
        "intitule": intitule,
        "nom": intitule or lettre,
        "type": profil["type"],
        "role": ROLE_PAR_TYPE.get(profil["type"], "dimension"),
        "confiance": _confiance(intitule, profil, faits["questions"]),
        "completude": profil["completude"],
        "remplies": profil["nb_remplies"],
        "nb_lignes": profil["nb_lignes"],
        "fautives_total": profil["fautives_total"],
        "alertes": alertes,
        "dates": dates,
        "valeurs": _apercu_valeurs(grille, colonne, numeros, profil),
        "valeurs_totales": len(numeros),
    }


def _lecture(
    fichier: str, feuille: str, zone: dict | None, dossier: str | Path | None
) -> dict:
    """Grille, en-tête, numéros des lignes de données et lignes écartées.

    Une seule lecture sert l'écran, le recalcul d'une colonne et la validation.
    """
    lu = lire_fichier(fichier, feuille, correction=zone, dossier=dossier)
    etat = lu["etat"]
    bornes = etat["zone_utilisee"]
    if bornes is None:
        raise FichierRefuse(
            "donnees", f"« {feuille} » : la feuille ne porte aucune valeur"
        )

    premiere, derniere = _lignes(etat, bornes)
    ecartees = _ecartees(etat)
    exclues = {ligne["ligne"] for ligne in ecartees}
    numeros = [n for n in range(premiere, derniere + 1) if n not in exclues]
    if not numeros:
        raise FichierRefuse(
            "donnees", f"« {feuille} » : aucune ligne de données à valider"
        )
    return {
        "etat": etat,
        "grille": lu["grille"],
        "epoch": lu["epoch"],
        "niveaux": etat["entete"]["niveaux"] if etat["entete"] else (),
        "numeros": numeros,
        "ecartees": ecartees,
        "bornes": bornes,
    }


def _table(
    fichier: str,
    feuille: str,
    lecture: dict,
    imposes: dict[str, str] | None = None,
) -> dict:
    """Colonnes de la zone, profilées ; `imposes` donne un type par lettre."""
    etat = lecture["etat"]
    bornes = lecture["bornes"]
    colonnes = [
        _colonne(
            lecture["grille"],
            lecture["epoch"],
            index,
            lecture["niveaux"],
            lecture["numeros"],
            type_impose=(imposes or {}).get(get_column_letter(index)),
        )
        for index in range(bornes["min_colonne"], bornes["max_colonne"] + 1)
    ]
    numeros = lecture["numeros"]
    return {
        "fichier": fichier,
        "feuille": feuille,
        "zone": etat["reference_utilisee"],
        "origine": etat["origine"],
        "entete_ligne": etat["entete"]["ligne"] if etat["entete"] else None,
        "premiere_ligne": numeros[0],
        "derniere_ligne": numeros[-1],
        "nb_lignes": len(numeros),
        "colonnes": colonnes,
        "lignes_exclues": lecture["ecartees"],
    }


def colonnes_fichier(
    fichier: str,
    feuille: str,
    zone: dict | None = None,
    dossier: str | Path | None = None,
) -> dict:
    """Colonnes proposées pour la validation, avec leurs profils et leurs alertes.

    `zone` est la correction de l'écran E2 (cinq nombres) : sans elle, la
    détection propose. Les lignes écartées ne sont pas profilées, mais elles
    sont listées : rien ne disparaît en silence.
    """
    return _table(fichier, feuille, _lecture(fichier, feuille, zone, dossier))


def profil_type(
    fichier: str,
    feuille: str,
    colonne: str,
    type_impose: str,
    zone: dict | None = None,
    dossier: str | Path | None = None,
) -> dict:
    """Profil d'une colonne recalculé pour le type choisi (tâche T1.9).

    Rend la même forme qu'une colonne de `colonnes_fichier`, pour que l'écran
    remplace la ligne sans rien recomposer : le type, les fautes, la confiance
    et les alertes décrivent le type demandé. Un type inconnu ou une lettre
    hors zone est refusé, jamais deviné.
    """
    if type_impose not in TYPES:
        raise FichierRefuse(
            "type",
            f"« {type_impose} » n'est pas un type connu ({', '.join(TYPES)})",
        )
    lecture = _lecture(fichier, feuille, zone, dossier)
    lettre = str(colonne or "").strip().upper()
    try:
        index = column_index_from_string(lettre)
    except ValueError:
        index = None
    bornes = lecture["bornes"]
    if index is None or not bornes["min_colonne"] <= index <= bornes["max_colonne"]:
        raise FichierRefuse(
            "colonne",
            f"« {colonne} » n'est pas une colonne de la zone "
            f"{lecture['etat']['reference_utilisee']}",
        )
    return _colonne(
        lecture["grille"],
        lecture["epoch"],
        index,
        lecture["niveaux"],
        lecture["numeros"],
        type_impose=type_impose,
    )


# --------------------------------------------------------------------------
# Validation : le contrat de dataset, ou la liste de ce qui bloque
# --------------------------------------------------------------------------

def _choix(propose: dict, colonnes: Sequence[dict] | None) -> tuple[dict, list[str]]:
    """Choix par lettre de colonne : proposition, corrigée par l'écran.

    `confiance` vient toujours de la mesure, jamais du navigateur : l'écran
    n'a aucun fait à ajouter. Une lettre inconnue ou donnée deux fois est
    refusée, parce qu'elle ne désigne aucune colonne du fichier.
    """
    problemes: list[str] = []
    demandes: dict[str, dict] = {}
    for entree in colonnes or []:
        lettre = str(entree.get("lettre") or "").strip().upper()
        if lettre not in propose:
            problemes.append(f"colonne {lettre or '?'} : absente du fichier")
            continue
        if lettre in demandes:
            problemes.append(f"colonne {lettre} : donnée deux fois")
            continue
        demandes[lettre] = entree

    # Une seule construction, pour les colonnes demandées et les autres : le
    # nom d'origine, la confiance et les alertes viennent de la mesure, faite
    # pour le type retenu (le type choisi, ou celui du fichier).
    choix: dict[str, dict] = {}
    for lettre, base in propose.items():
        demande = demandes.get(lettre, {})
        choix[lettre] = {
            "nom": base["nom"],
            "intitule": (demande.get("intitule") or "").strip()
            or base["intitule"]
            or base["nom"],
            "type": demande.get("type") or base["type"],
            "role": demande.get("role") or base["role"],
            "confiance": base["confiance"],
            "alertes": base["alertes"],
        }
    # Deux intitulés identiques rendraient toute requête ambiguë : c'est le
    # contrat qui le refuse, et lui seul, pour que la règle ne diverge pas.
    return choix, problemes


def valider_fichier(
    fichier: str,
    feuille: str,
    colonnes: Sequence[dict] | None = None,
    lignes_exclues: Sequence[int] | None = None,
    zone: dict | None = None,
    dossier: str | Path | None = None,
) -> dict:
    """Contrat de dataset construit avec les choix de l'écran.

    Rend `valide: False` et la liste des problèmes quand le contrat refuse :
    un refus est une réponse normale de la validation, pas une panne. Aucun
    fichier n'est écrit : l'enregistrement est la tâche T1.11.
    """
    # Un type choisi change les fautes : le profil est recalculé avant le
    # contrat, pour que ses alertes décrivent le type retenu (tâche T1.9). Un
    # type inconnu n'est pas imposé : le contrat le refuse avec son message.
    imposes: dict[str, str] = {}
    for entree in colonnes or []:
        lettre = str(entree.get("lettre") or "").strip().upper()
        if lettre and entree.get("type") in TYPES:
            imposes[lettre] = entree["type"]
    table = _table(
        fichier, feuille, _lecture(fichier, feuille, zone, dossier), imposes
    )
    propose = {colonne["lettre"]: colonne for colonne in table["colonnes"]}
    choix, problemes = _choix(propose, colonnes)
    if problemes:
        return {"valide": False, "contrat": None, "problemes": problemes}

    if lignes_exclues is None:
        lignes_exclues = [ligne["ligne"] for ligne in table["lignes_exclues"]]
    try:
        contrat = construire_contrat(
            fichier=fichier,
            feuille=feuille,
            zone=table["zone"],
            colonnes=[choix[lettre] for lettre in propose],
            lignes_exclues=lignes_exclues,
        )
    except ContratInvalide as erreur:
        return {"valide": False, "contrat": None, "problemes": erreur.problemes}
    return {"valide": True, "contrat": contrat, "problemes": []}
