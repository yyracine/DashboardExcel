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
- les **conflits bloquants** (tâche T1.10) : ce que la colonne ne peut pas
  tenir, et la correction attendue, en clair ;
- les **lignes écartées par vous** (tâche T1.12) : la détection propose, vous
  ajoutez ou retirez les vôtres, et le profil se recalcule sans elles ;
- la **validation** : le contrat de dataset (tâche T1.3) est construit avec les
  choix de l'écran, ou refusé avec la liste de tout ce qui bloque ; une colonne
  sans aucune valeur sort du contrat et la réponse la nomme (décision 47).

Trois règles tenues :

- **proposer n'est pas décider** : le type et le rôle viennent d'une règle
  écrite (`ROLE_PAR_TYPE`), la confiance de faits mesurés, et l'écran peut
  tout changer ;
- **un intitulé ne s'invente pas** : une colonne sans intitulé garde sa lettre
  et une alerte, jamais un nom fabriqué ;
- **le profil décrit les lignes de données** : les lignes écartées sont
  listées à part, et le profil se calcule sans elles.

La validation n'écrit aucun fichier : c'est la route `POST /colonnes` qui
enregistre le contrat obtenu dans l'historique (tâche T1.11).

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

from backend.app.contrat import ROLES, ContratInvalide, construire_contrat
from backend.app.dates import analyser_colonne, verifier_reponses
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


def _erreur_type(valeur: str) -> str:
    """Phrase d'un type inconnu : la même partout, donc une seule ici."""
    return f"« {valeur} » n'est pas un type connu ({', '.join(TYPES)})"


def _erreur_role(valeur: str) -> str:
    """Phrase d'un rôle inconnu, la même partout."""
    return f"« {valeur} » n'est pas un rôle connu ({', '.join(ROLES)})"


def _lettre(entree: dict) -> str:
    """Lettre de colonne d'un choix de l'écran, en majuscules."""
    return str(entree.get("lettre") or "").strip().upper()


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
    """Première et dernière ligne lues : sous l'en-tête jusqu'à la dernière valeur.

    La première ligne vient de la détection, qui connaît le **dernier** niveau
    de l'en-tête : un en-tête sur deux lignes ne fait pas de sa seconde ligne
    une donnée (correction trouvée par T1.13). Sans en-tête reconnu, toute la
    zone est donnée. Un en-tête sans aucune ligne de données rend une zone
    vide, et la validation refuse.
    """
    donnees = etat["donnees"]
    if etat["entete"] is None:
        return zone["min_ligne"], zone["max_ligne"]
    if not donnees["derniere_ligne"]:
        return zone["max_ligne"] + 1, zone["max_ligne"]
    return donnees["premiere_ligne"], donnees["derniere_ligne"]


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


def _bloquants(
    type_retenu: str, role: str, dates_lues: int, remplies: int
) -> list[str]:
    """Conflits qui empêchent la validation, avec la correction attendue.

    Un conflit est un choix que la colonne ne peut pas tenir : le type « date »
    sans aucune date lisible, une mesure qui ne s'additionne pas, le rôle date
    sur un autre type. Une colonne « ignorée » sort du dataset : rien de ce
    qu'elle porte ne bloque la validation.

    Une date écrite en texte n'est pas un conflit : elle se lit comme une date,
    elle reste une faute de forme, et l'alerte de la colonne le dit (T1.9).
    """
    if role == "ignorée":
        return []
    bloquants: list[str] = []
    if type_retenu == "date" and dates_lues == 0:
        bloquants.append(
            f"le type « date » ne lit aucune date dans {remplies} valeur(s) "
            "remplie(s) : choisissez un autre type, ou corrigez la colonne"
        )
    if role == "mesure" and type_retenu not in ("entier", "décimal"):
        bloquants.append(
            f"une mesure doit être entier ou décimal, pas « {type_retenu} » : "
            "choisissez un type numérique, ou le rôle dimension"
        )
    if role == "date" and type_retenu != "date":
        bloquants.append(
            f"le rôle date demande le type « date », pas « {type_retenu} » : "
            "choisissez ce type, ou un autre rôle"
        )
    return bloquants


def _apercu_valeurs(
    valeurs: Sequence[object], numeros: Sequence[int], profil: dict
) -> list[dict]:
    """Valeurs de la colonne, bornées, avec la raison des valeurs fautives.

    `valeurs` arrive dans l'ordre de `numeros` : la grille n'est pas relue. La
    raison vient du profil : une valeur fautive n'est jamais reformatée ni
    corrigée, elle est affichée telle quelle avec ce qui cloche.
    """
    raisons = {faute["ligne"]: faute["raison"] for faute in profil["valeurs_fautives"]}
    raisons.update(
        {absence["ligne"]: "absence écrite" for absence in profil["absences_ecrites"]}
    )
    return [
        {"ligne": numero, "valeur": texte(contenu), "raison": raisons.get(numero)}
        for numero, contenu in zip(numeros[:NB_VALEURS], valeurs)
    ]


def _colonne(
    grille: Sequence[Sequence[object]],
    epoch: datetime,
    colonne: int,
    niveaux: Sequence[int],
    numeros: Sequence[int],
    type_impose: str | None = None,
    role_impose: str | None = None,
    reponses: dict | None = None,
) -> dict:
    """Profil proposé d'une colonne, ses faits de dates et ses conflits.

    Les faits de dates ne sont calculés que si la colonne porte **déjà** une
    date, réelle ou écrite : une colonne de montants ne reçoit pas d'alerte
    « ces nombres pourraient être des dates » (décision 36).
    `type_impose` et `role_impose` remplacent la proposition par les choix de
    l'écran (tâches T1.9 et T1.10) : les fautes, la confiance et les conflits
    décrivent alors ces choix.
    `reponses` porte la réponse aux dates déjà donnée (décision 45) : la
    confiance et les alertes décrivent alors la colonne **avec** cette règle,
    plus avec l'ambiguïté qu'elle lève.
    """
    intitule = _intitule(grille, niveaux, colonne)
    valeurs = [valeur(grille, numero, colonne) for numero in numeros]
    ordre = (reponses or {}).get("jour_mois")
    # Toutes les fautes, pas seulement les dix premiers exemples : l'aperçu
    # affiche vingt valeurs et chacune doit porter sa raison.
    profil = profiler_colonne(
        valeurs,
        intitule,
        numeros=numeros,
        limite=len(valeurs),
        type_impose=type_impose,
        ordre=ordre,
    )
    faits = analyser_colonne(valeurs, epoch, intitule, numeros=numeros, reponses=reponses)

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

    type_retenu = profil["type"]
    role = role_impose or ROLE_PAR_TYPE.get(type_retenu, "dimension")
    return {
        "lettre": lettre,
        "intitule": intitule,
        "nom": intitule or lettre,
        "type": type_retenu,
        "role": role,
        "confiance": _confiance(intitule, profil, faits["questions"]),
        "completude": profil["completude"],
        "remplies": profil["nb_remplies"],
        "nb_lignes": profil["nb_lignes"],
        "fautives_total": profil["fautives_total"],
        "bloquants": _bloquants(
            type_retenu,
            role,
            faits["dates_reelles"]
            + faits["dates_texte"]
            # Une réponse « oui » sur les numéros de série en fait des dates
            # lisibles : le type date ne bloque plus.
            + (faits["series"] if (reponses or {}).get("series") is True else 0),
            profil["nb_remplies"],
        ),
        "alertes": alertes,
        "dates": dates,
        "valeurs": _apercu_valeurs(valeurs, numeros, profil),
        "valeurs_totales": len(numeros),
    }


# Raison écrite sur une ligne que vous écartez : elle se distingue de la
# raison de la détection, donc l'écran peut la nommer et la retirer.
RAISON_VOUS = "exclue par vous"


def _lignes_demandees(
    demandees: Sequence[int] | None,
    premiere: int,
    derniere: int,
    ecartees: Sequence[dict],
) -> list[dict]:
    """Lignes écartées par vous, vérifiées : dans la zone, une seule fois.

    Une ligne hors de la zone de données, déjà écartée par la détection ou
    demandée deux fois est refusée : elle ne disparaîtrait pas pour la raison
    que vous croyez.
    """
    if not demandees:
        return []
    deja = {ligne["ligne"]: ligne["raison"] for ligne in ecartees}
    ajoutees: list[dict] = []
    vues: set[int] = set()
    for brute in demandees:
        if not isinstance(brute, int) or isinstance(brute, bool):
            raise FichierRefuse("ligne", f"« {brute} » n'est pas un numéro de ligne")
        if brute in vues:
            raise FichierRefuse("ligne", f"la ligne {brute} est exclue deux fois")
        vues.add(brute)
        if brute in deja:
            raise FichierRefuse(
                "ligne", f"la ligne {brute} est déjà écartée ({deja[brute]})"
            )
        if not premiere <= brute <= derniere:
            raise FichierRefuse(
                "ligne",
                f"la ligne {brute} sort de la zone de données "
                f"({premiere} à {derniere})",
            )
        ajoutees.append({"ligne": brute, "raison": RAISON_VOUS})
    return ajoutees


def _lecture(
    fichier: str,
    feuille: str,
    zone: dict | None,
    dossier: str | Path | None,
    exclues: Sequence[int] | None = None,
) -> dict:
    """Grille, en-tête, numéros des lignes de données et lignes écartées.

    Une seule lecture sert l'écran, le recalcul d'une colonne et la validation.
    `exclues` ajoute vos lignes à celles de la détection (tâche T1.12).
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
    ecartees = sorted(
        [*ecartees, *_lignes_demandees(exclues, premiere, derniere, ecartees)],
        key=lambda ligne: ligne["ligne"],
    )
    hors = {ligne["ligne"] for ligne in ecartees}
    numeros = [n for n in range(premiere, derniere + 1) if n not in hors]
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
    imposes: dict[str, dict] | None = None,
) -> dict:
    """Colonnes de la zone, profilées ; `imposes` donne un type et un rôle par lettre."""
    etat = lecture["etat"]
    bornes = lecture["bornes"]
    imposes = imposes or {}
    colonnes = []
    for index in range(bornes["min_colonne"], bornes["max_colonne"] + 1):
        choix = imposes.get(get_column_letter(index), {})
        colonnes.append(
            _colonne(
                lecture["grille"],
                lecture["epoch"],
                index,
                lecture["niveaux"],
                lecture["numeros"],
                type_impose=choix.get("type"),
                role_impose=choix.get("role"),
            )
        )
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
    exclues: Sequence[int] | None = None,
) -> dict:
    """Colonnes proposées pour la validation, avec leurs profils et leurs alertes.

    `zone` est la correction de l'écran E2 (cinq nombres) : sans elle, la
    détection propose. Les lignes écartées ne sont pas profilées, mais elles
    sont listées : rien ne disparaît en silence.
    """
    return _table(
        fichier,
        feuille,
        _lecture(fichier, feuille, zone, dossier, exclues=exclues),
    )


def profil_type(
    fichier: str,
    feuille: str,
    colonne: str,
    type_impose: str,
    role: str | None = None,
    zone: dict | None = None,
    dossier: str | Path | None = None,
    reponses: dict | None = None,
    exclues: Sequence[int] | None = None,
) -> dict:
    """Profil d'une colonne recalculé pour le type et le rôle choisis (T1.9, T1.10).

    Rend la même forme qu'une colonne de `colonnes_fichier`, pour que l'écran
    remplace la ligne sans rien recomposer : le type, le rôle, les fautes, la
    confiance, les alertes et les conflits décrivent les choix demandés. Un
    type ou un rôle inconnu, une lettre hors zone, est refusé, jamais deviné.
    """
    if type_impose not in TYPES:
        raise FichierRefuse("type", _erreur_type(type_impose))
    if role is not None and role not in ROLES:
        raise FichierRefuse("role", _erreur_role(role))
    # Une réponse aux dates inconnue est refusée ici comme par `POST /dates` et
    # par le contrat : sans cela, « aa/bb » se lirait comme jj/mm en silence.
    verifier_reponses(reponses)
    lecture = _lecture(fichier, feuille, zone, dossier, exclues=exclues)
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
        role_impose=role,
        reponses=reponses,
    )


# --------------------------------------------------------------------------
# Validation : le contrat de dataset, ou la liste de ce qui bloque
# --------------------------------------------------------------------------

def _choix(
    propose: dict, colonnes: Sequence[dict] | None
) -> tuple[dict, list[str], list[str]]:
    """Choix par lettre de colonne : proposition, corrigée par l'écran.

    `confiance` vient toujours de la mesure, jamais du navigateur : l'écran
    n'a aucun fait à ajouter. Une lettre inconnue ou donnée deux fois est
    refusée, parce qu'elle ne désigne aucune colonne du fichier.

    Une colonne sans aucune valeur n'a pas de type : elle sort du contrat et
    sa lettre est rendue à part, pour que la validation puisse la nommer
    (décision 47).
    """
    problemes: list[str] = []
    demandes: dict[str, dict] = {}
    for entree in colonnes or []:
        lettre = _lettre(entree)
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
    vides: list[str] = []
    for lettre, base in propose.items():
        demande = demandes.get(lettre, {})
        if (demande.get("type") or base["type"]) == "vide":
            vides.append(lettre)
            continue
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
    return choix, problemes, vides


def _regles_dates(
    dates: dict[str, dict] | None,
    types: dict[str, str],
    problemes: list[str],
) -> dict[str, dict]:
    """Réponses aux dates par lettre de colonne, vérifiées (décision 44).

    Une réponse ne s'applique qu'à une colonne du fichier et à une colonne de
    type `date` : ailleurs, elle ne convertirait rien. Le contrat le refuse
    aussi ; ici le message nomme la colonne, pas un chemin de schéma.
    """
    regles: dict[str, dict] = {}
    for brute, reponse in (dates or {}).items():
        lettre = str(brute).strip().upper()
        if lettre not in types:
            problemes.append(
                f"colonne {lettre or '?'} : réponse aux dates sur une colonne "
                "absente du fichier"
            )
            continue
        propre = {
            cle: valeur
            for cle, valeur in (reponse or {}).items()
            if valeur is not None
        }
        if not propre:
            problemes.append(f"colonne {lettre} : réponse aux dates vide")
            continue
        # Le vocabulaire de `dates.appliquer` : une valeur inconnue est refusée
        # avec la même phrase que sur `POST /dates` et `POST /colonne`.
        verifier_reponses(propre)
        if types[lettre] != "date":
            problemes.append(
                f"colonne {lettre} : la réponse aux dates ne s'applique qu'à une "
                f"colonne de type date, pas « {types[lettre]} »"
            )
            continue
        regles[lettre] = propre
    return regles


def _refus(problemes: Sequence[str], vides: Sequence[str] = ()) -> dict:
    """Réponse d'un refus : pas de contrat, les problèmes, et les colonnes vides.

    Les colonnes vides sont nommées même quand la validation échoue pour une
    autre raison : elles ne disparaissent d'aucune réponse (décision 47).
    """
    return {
        "valide": False,
        "contrat": None,
        "problemes": list(problemes),
        "colonnes_vides": list(vides),
    }


def valider_fichier(
    fichier: str,
    feuille: str,
    colonnes: Sequence[dict] | None = None,
    exclues: Sequence[int] | None = None,
    zone: dict | None = None,
    dossier: str | Path | None = None,
    dates: dict[str, dict] | None = None,
) -> dict:
    """Contrat de dataset construit avec les choix de l'écran.

    Rend `valide: False` et la liste des problèmes quand le contrat refuse :
    un refus est une réponse normale de la validation, pas une panne. Aucun
    fichier n'est écrit ici : la route `POST /colonnes` enregistre le contrat
    valide (tâche T1.11). `colonnes_vides` nomme les colonnes laissées hors du
    contrat parce qu'elles n'ont aucune valeur (décision 47).
    """
    # Un type choisi change les fautes : le profil est recalculé avant le
    # contrat, pour que ses alertes décrivent le type retenu (tâche T1.9). Un
    # type ou un rôle inconnu est refusé, jamais remplacé en silence par la
    # proposition du fichier.
    imposes: dict[str, dict] = {}
    problemes_choix: list[str] = []
    for entree in colonnes or []:
        lettre = _lettre(entree)
        if not lettre:
            continue
        choisie: dict[str, str] = {}
        for champ, connus, message in (
            ("type", TYPES, _erreur_type),
            ("role", ROLES, _erreur_role),
        ):
            choisie_valeur = entree.get(champ)
            if not choisie_valeur:
                continue
            # L'écran renvoie le type proposé : « vide » n'est pas un choix,
            # c'est l'absence de valeur, et la colonne sort du contrat plus bas
            # (décision 47).
            if champ == "type" and choisie_valeur == "vide":
                continue
            if choisie_valeur in connus:
                choisie[champ] = choisie_valeur
            else:
                problemes_choix.append(f"colonne {lettre} : {message(choisie_valeur)}")
        imposes[lettre] = choisie
    if problemes_choix:
        return _refus(problemes_choix)
    lecture = _lecture(fichier, feuille, zone, dossier, exclues=exclues)
    table = _table(fichier, feuille, lecture, imposes)
    propose = {colonne["lettre"]: colonne for colonne in table["colonnes"]}
    problemes: list[str] = []
    # Une réponse aux dates change la confiance et les alertes de sa colonne :
    # la colonne est reprofilée avec la règle, avant les conflits et le contrat.
    regles = _regles_dates(
        dates,
        {
            lettre: imposes.get(lettre, {}).get("type") or colonne["type"]
            for lettre, colonne in propose.items()
        },
        problemes,
    )
    for lettre, regle in regles.items():
        index = column_index_from_string(lettre)
        choix_impose = imposes.get(lettre, {})
        propose[lettre] = _colonne(
            lecture["grille"],
            lecture["epoch"],
            index,
            lecture["niveaux"],
            lecture["numeros"],
            type_impose=choix_impose.get("type"),
            role_impose=choix_impose.get("role"),
            reponses=regle,
        )
    # Un conflit bloquant est refusé ici aussi : l'écran désactive son bouton,
    # mais le serveur ne dépend pas de l'écran (tâche T1.10).
    blocages = [
        f"colonne {colonne['lettre']} : {message}"
        for colonne in propose.values()
        for message in colonne["bloquants"]
    ]
    if blocages:
        return _refus(blocages)
    choix, problemes_choix, vides = _choix(propose, colonnes)
    problemes.extend(problemes_choix)
    if problemes:
        return _refus(problemes, vides)

    try:
        contrat = construire_contrat(
            fichier=fichier,
            feuille=feuille,
            zone=table["zone"],
            colonnes=[
                {**choix[lettre], "regle_dates": regles[lettre]}
                if lettre in regles
                else choix[lettre]
                for lettre in propose
                if lettre in choix
            ],
            lignes_exclues=[ligne["ligne"] for ligne in table["lignes_exclues"]],
        )
    except ContratInvalide as erreur:
        return _refus(erreur.problemes, vides)
    return {
        "valide": True,
        "contrat": contrat,
        "problemes": [],
        "colonnes_vides": vides,
    }
