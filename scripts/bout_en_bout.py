#!/usr/bin/env python3
"""Test de bout en bout du parcours — tâche T1.13.

Pour chaque classeur du corpus, le script fait le parcours complet, dans
l'ordre, sans rien modifier :

1. **import** : le fichier est listé et ses feuilles sont nommées
   (`importation.lister_feuilles`) ;
2. **détection** : la zone et la ligne d'en-tête sont proposées, et la feuille
   la plus remplie est retenue (`detection.detecter_classeur`) ;
3. **profilage** : chaque colonne reçoit son type, son rôle, sa confiance et ses
   alertes (`validation.colonnes_fichier`) ;
4. **contrat** : le contrat est construit ou refusé avec ses raisons
   (`validation.valider_fichier`) ;
5. **lecture** : le fichier est relu **avec le contrat** (`donnees.lire_contrat`),
   qui retrouve la ligne d'en-tête et applique `regle_dates` aux valeurs.

Aucun fichier n'est écrit, aucune valeur n'est corrigée, aucun intitulé n'est
renommé : un contrat refusé est un résultat, pas une panne.

Code de sortie :
  0  chaque classeur est allé au bout, chaque contrat est valide
  1  au moins une erreur non gérée (plantage)
  2  aucun plantage, mais un contrat refusé ou une chaîne interrompue

Usage :
  .venv/Scripts/python scripts/bout_en_bout.py
  .venv/Scripts/python scripts/bout_en_bout.py --dossier corpus/phase-0/kit-de-depart
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.detection import (  # noqa: E402
    CONFIANCE,
    detecter_classeur,
    feuille_la_plus_remplie,
)
from backend.app.donnees import lire_contrat  # noqa: E402
from backend.app.importation import FichierRefuse, lister_feuilles  # noqa: E402
from backend.app.profilage import ORDRES  # noqa: E402
from backend.app.validation import colonnes_fichier, valider_fichier  # noqa: E402

CORPUS = RACINE / "corpus" / "phase-0"
DOSSIERS = (
    CORPUS / "kit-de-depart",
    CORPUS / "fichiers-utilisateur",
    CORPUS / "classeurs-fabriques",
)
EXTENSIONS = {".xlsx", ".xlsm"}


def classeurs(dossier: Path) -> list[Path]:
    if not dossier.is_dir():
        return []
    return sorted(
        chemin
        for chemin in dossier.iterdir()
        if chemin.is_file()
        and chemin.suffix.lower() in EXTENSIONS
        and not chemin.name.startswith("~$")
    )


def reponses(table: dict, ordre: str | None) -> tuple[dict[str, dict], int]:
    """Réponse de mesure à la question jour/mois, et questions laissées en attente.

    Sans `--ordre`, aucune réponse n'est inventée : une date ambiguë reste du
    texte à la lecture, avec sa raison. Avec `--ordre`, la réponse est la même
    pour toutes les colonnes qui posent la question — c'est une mesure, pas un
    choix du produit. Les autres questions (numéros de série) restent en
    attente, parce que l'option n'y répond pas.
    """
    donnees: dict[str, dict] = {}
    en_attente = 0
    for colonne in table["colonnes"]:
        if not colonne["dates"]:
            continue
        for question in colonne["dates"]["questions"]:
            if ordre and question["type"] == "jour_mois" and colonne["type"] == "date":
                donnees[colonne["lettre"]] = {"jour_mois": ordre}
            else:
                en_attente += 1
    return donnees, en_attente


def mesurer(chemin: Path, ordre: str | None = None) -> dict:
    """Parcours complet d'un classeur. Aucune exception n'est avalée ici."""
    dossier = chemin.parent
    feuilles = lister_feuilles(chemin)["feuilles"]
    resultat = detecter_classeur(chemin)
    feuille = feuille_la_plus_remplie(resultat)
    if feuille is None:
        return {"fichier": chemin, "refus": "aucune feuille ne porte de valeur"}

    nom = feuille["feuille"]
    table = colonnes_fichier(chemin.name, nom, dossier=dossier)
    donnees, en_attente = reponses(table, ordre)
    validation = valider_fichier(
        chemin.name, nom, dossier=dossier, dates=donnees or None
    )
    lecture = None
    if validation["valide"]:
        lecture = lire_contrat(validation["contrat"], dossier=dossier)
    return {
        "fichier": chemin,
        "feuilles": len(feuilles),
        "feuille": nom,
        "zone": table["zone"],
        "entete_ligne": table["entete_ligne"],
        "nb_lignes": table["nb_lignes"],
        "colonnes": table["colonnes"],
        "questions": en_attente,
        "reponses": len(donnees),
        "validation": validation,
        "lecture": lecture,
    }


def confiances(colonnes: list[dict]) -> str:
    """Compte des colonnes par niveau de confiance, dans l'ordre de `CONFIANCE`."""
    compte = {niveau: 0 for niveau in CONFIANCE}
    for colonne in colonnes:
        compte[colonne["confiance"]] = compte.get(colonne["confiance"], 0) + 1
    return ", ".join(f"{niveau} {compte[niveau]}" for niveau in CONFIANCE)


def afficher(resultat: dict) -> None:
    chemin: Path = resultat["fichier"]
    dossier = chemin.parent.name
    print("")
    print(f"## {chemin.name} ({dossier})")

    if "refus" in resultat:
        print(f"   refus : {resultat['refus']}")
        return

    print(
        f"   import : {resultat['feuilles']} feuille(s) — « {resultat['feuille']} » "
        f"retenue (la plus remplie)"
    )
    print(
        f"   détection : zone {resultat['zone']} — en-tête ligne "
        f"{resultat['entete_ligne']} — {resultat['nb_lignes']} ligne(s) de données"
    )
    print(
        f"   profilage : {len(resultat['colonnes'])} colonne(s) — "
        f"{confiances(resultat['colonnes'])}"
    )
    if resultat["reponses"]:
        print(
            f"   dates : réponse jour/mois donnée sur {resultat['reponses']} "
            "colonne(s) (option de mesure)"
        )
    elif resultat["questions"]:
        print(
            f"   dates : {resultat['questions']} question(s) en attente — sans "
            "réponse, aucune date n'est convertie"
        )

    validation = resultat["validation"]
    vides = validation.get("colonnes_vides") or []
    if not validation["valide"]:
        print(f"   contrat : refusé — {len(validation['problemes'])} problème(s)")
        for probleme in validation["problemes"]:
            print(f"     ! {probleme}")
        if vides:
            print(f"     · colonnes vides laissées dehors : {', '.join(vides)}")
        return

    contrat = validation["contrat"]
    print(
        f"   contrat : valide — {len(contrat['colonnes'])} colonne(s), "
        f"{len(contrat['lignes_exclues'])} ligne(s) exclue(s)"
        + (f", colonnes vides dehors : {', '.join(vides)}" if vides else "")
    )

    lecture = resultat["lecture"]
    print(
        f"   lecture : {lecture['nb_lignes']} ligne(s), "
        f"{len(lecture['conversions'])} date(s) convertie(s), "
        f"{len(lecture['restantes'])} valeur(s) laissée(s) telle(s) quelle(s)"
    )
    for alerte in lecture["alertes"]:
        print(f"     · {alerte}")


def bilan(resultats: list[dict], plantages: list[tuple[Path, str]]) -> int:
    valides = [r for r in resultats if "validation" in r and r["validation"]["valide"]]
    refuses = [
        r for r in resultats if "validation" in r and not r["validation"]["valide"]
    ]
    interrompus = [r for r in resultats if "refus" in r]
    en_attente = sum(r.get("questions", 0) for r in resultats)
    conversions = sum(len(r["lecture"]["conversions"]) for r in valides)
    laissees = sum(len(r["lecture"]["restantes"]) for r in valides)
    total = len(resultats) + len(plantages)
    taux = (100 * len(valides) / total) if total else 0

    print("")
    print("## Bilan")
    print(f"   classeurs trouvés       : {total}")
    print(f"   chaîne complète         : {len(resultats)}")
    print(f"   contrats valides        : {len(valides)} ({taux:.0f} %)")
    print(f"   contrats refusés        : {len(refuses)}")
    print(f"   chaîne interrompue      : {len(interrompus)}")
    print(f"   erreurs non gérées      : {len(plantages)}")
    print(f"   dates converties        : {conversions}")
    print(f"   valeurs laissées        : {laissees}")
    print(f"   questions de dates      : {en_attente}")

    if plantages:
        print("")
        print("   Erreurs non gérées :")
        for chemin, message in plantages:
            print(f"   ! {chemin.name} : {message}")
        print("   code 1 : au moins une erreur non gérée")
        return 1
    if refuses or interrompus:
        print("   code 2 : chaîne complète, mais tout n'est pas validé sans correction")
        return 2
    print("   code 0 : chaque classeur est allé au bout, chaque contrat est valide")
    return 0


def main() -> int:
    analyseur = argparse.ArgumentParser(
        description="Test de bout en bout : import → détection → profilage → contrat → lecture (T1.13)."
    )
    analyseur.add_argument(
        "--dossier",
        type=Path,
        action="append",
        default=None,
        help="dossier de classeurs à mesurer (répétable ; défaut : tout le corpus)",
    )
    analyseur.add_argument(
        "--ordre",
        choices=ORDRES,
        default=None,
        help="réponse de mesure à la question jour/mois, sur toutes les colonnes qui la posent",
    )
    options = analyseur.parse_args()

    dossiers = [d if d.is_absolute() else RACINE / d for d in (options.dossier or DOSSIERS)]

    fichiers = [chemin for dossier in dossiers for chemin in classeurs(dossier)]
    print("Test de bout en bout — import → détection → profilage → contrat → lecture")
    print(f"Classeurs : {len(fichiers)}")

    resultats: list[dict] = []
    plantages: list[tuple[Path, str]] = []
    for chemin in fichiers:
        try:
            resultat = mesurer(chemin, options.ordre)
        except FichierRefuse as refus:
            resultat = {"fichier": chemin, "refus": f"{refus.code} — {refus}"}
        except Exception as erreur:  # noqa: BLE001 — une erreur non gérée doit être vue
            plantages.append((chemin, f"{type(erreur).__name__} : {erreur}"))
            continue
        resultats.append(resultat)
        afficher(resultat)

    return bilan(resultats, plantages)


if __name__ == "__main__":
    sys.exit(main())
