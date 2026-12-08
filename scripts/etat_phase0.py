#!/usr/bin/env python3
"""État de la phase 0 — ce qui est fait, ce qui manque.

Contrôle en LECTURE SEULE : il regarde les fichiers sur le disque et ne
modifie rien, ne crée rien, ne devine rien. Quand il ne peut pas savoir, il le
dit au lieu de répondre au hasard.

Usage :
    .venv/Scripts/python scripts/etat_phase0.py

Code de sortie : 0 si les points de la phase 0 sont tous remplis, 1 sinon.
"""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
KIT = RACINE / "corpus" / "phase-0" / "kit-de-depart"
REELS = RACINE / "corpus" / "phase-0" / "fichiers-utilisateur"
GABARITS = RACINE / "tests" / "verite-terrain"

EXTENSIONS_LUES = {".xlsx", ".xlsm", ".csv"}
EXTENSIONS_NON_LUES = {
    ".xls": "openpyxl ne lit pas le format 97-2003",
}

# Décision 16 : deux seuils, deux buts. Cinq fichiers réels clôturent la
# phase 0 (quinze au total avec les dix du kit) ; la détection de la phase 1,
# elle, ne pourra pas être jugée sur cinq fichiers. Seul le premier bloque ici.
MINIMUM_REELS = 5
MINIMUM_TOTAL = 15
MINIMUM_REELS_PHASE_1 = 15
MINIMUM_VERITES = 3

COMMANDE_TEST = ".venv/Scripts/python -m unittest discover -s tests -v"


def est_verrou_excel(chemin: Path) -> bool:
    """Vrai pour le fichier de verrou d'un classeur ouvert dans Excel.

    `~$budget.xlsx` n'est pas un classeur : Windows le refuse à la lecture et
    il ne contient rien. Le compter ferait croire à un fichier de plus, voire
    à un kit modifié.
    """
    return chemin.name.startswith("~$")


def classeurs(dossier: Path) -> list[Path]:
    if not dossier.exists():
        return []
    return sorted(
        f
        for f in dossier.rglob("*")
        if f.is_file() and not est_verrou_excel(f) and f.suffix.lower() in EXTENSIONS_LUES
    )


def autres_fichiers(dossier: Path) -> list[Path]:
    if not dossier.exists():
        return []
    connus = EXTENSIONS_LUES | set(EXTENSIONS_NON_LUES)
    return sorted(
        f
        for f in dossier.rglob("*")
        if f.is_file()
        and not est_verrou_excel(f)
        and f.suffix.lower() not in connus
        and f.suffix.lower() != ".md"
        and not f.name.startswith(".")
    )


def fichiers_non_lus(dossier: Path) -> list[Path]:
    """Fichiers déposés dont l'extension est connue mais que rien ne sait lire.

    Un `.xls` (format 97-2003) déposé n'est pas un classeur pour la phase 0 :
    il n'entre dans aucun compteur. Le taire ferait pourtant croire à un
    fichier oublié ou à un compte faux ; il est donc nommé, une fois.
    """
    if not dossier.exists():
        return []
    return sorted(
        f
        for f in dossier.rglob("*")
        if f.is_file()
        and not est_verrou_excel(f)
        and f.suffix.lower() in EXTENSIONS_NON_LUES
    )


def lignes_manquantes(gabarit: dict) -> list[str]:
    """Champs encore vides d'un gabarit, sans interpréter ce qu'il contient."""
    manquants = []
    for champ in ("redige_par", "redige_le", "feuille", "ligne_entete"):
        if gabarit.get(champ) in (None, "", []):
            manquants.append(champ)
    if not gabarit.get("colonnes"):
        manquants.append("colonnes")
    return manquants


def etat_gabarits(noms_du_kit: set[str]) -> tuple[list[tuple[str, list[str], bool]], list[str]]:
    """(fichier, champs manquants, est-ce un fichier réel ?) et les erreurs lues."""
    resultats = []
    erreurs = []
    if not GABARITS.exists():
        return resultats, [f"{GABARITS.relative_to(RACINE)} est absent"]

    for fichier in sorted(GABARITS.glob("*.json")):
        if fichier.name.startswith("_"):
            continue
        try:
            donnees = json.loads(fichier.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as erreur:
            erreurs.append(f"{fichier.name} : illisible ({erreur})")
            continue
        nom_classeur = str(donnees.get("fichier") or "")
        resultats.append(
            (fichier.name, lignes_manquantes(donnees), nom_classeur not in noms_du_kit)
        )
    return resultats, erreurs


def marque(ok: bool) -> str:
    return "OK  " if ok else "MANQUE"


def main() -> int:
    blocages: list[str] = []
    actions: list[str] = []

    print(f"État de la phase 0 — {date.today().isoformat()}")
    print(f"Racine : {RACINE}")
    print()

    # 1. Kit
    fichiers_kit = classeurs(KIT)
    kit_ok = len(fichiers_kit) == 10
    print(f"[{marque(kit_ok)}] Kit de départ : {len(fichiers_kit)} classeur(s) sur 10")
    if not kit_ok:
        blocages.append("Le kit de départ est incomplet : il est la référence des tests.")

    # 2. Fichiers réels
    fichiers_reels = classeurs(REELS)
    total = len(fichiers_kit) + len(fichiers_reels)
    reels_ok = len(fichiers_reels) >= MINIMUM_REELS
    total_ok = total >= MINIMUM_TOTAL
    print(
        f"[{marque(reels_ok and total_ok)}] Fichiers réels : {len(fichiers_reels)} déposé(s) "
        f"(minimum {MINIMUM_REELS}) ; total {total} (minimum {MINIMUM_TOTAL})"
    )
    if not fichiers_reels:
        blocages.append(
            "Aucun fichier réel déposé : la phase 0 ne peut pas se clore sans eux "
            "(les dix du kit ne comptent pas)."
        )
        actions.append(f"Déposer vos classeurs dans {REELS.relative_to(RACINE)}/ sous leur nom d'origine.")
    elif not reels_ok:
        blocages.append(
            f"Il manque {MINIMUM_REELS - len(fichiers_reels)} fichier(s) réel(s) "
            f"pour atteindre le minimum de {MINIMUM_REELS}."
        )

    # Décision 16 : ce second seuil appartient à la phase 1 ; il informe ici,
    # il n'ajoute aucun blocage à la phase 0.
    seuil_phase1 = len(fichiers_reels) >= MINIMUM_REELS_PHASE_1
    print(
        f"        · phase 1 (décision 16) : {len(fichiers_reels)}/{MINIMUM_REELS_PHASE_1} "
        "fichier(s) réel(s), "
        + ("seuil de la détection atteint" if seuil_phase1 else "trop peu pour juger la détection")
        + " — indicatif, ne bloque pas la phase 0."
    )

    for fichier in fichiers_non_lus(REELS):
        raison = EXTENSIONS_NON_LUES[fichier.suffix.lower()]
        print(
            f"        ! {fichier.name} : {raison} — déposé mais non compté, "
            "l'inventaire le signale sans l'analyser."
        )
    for fichier in autres_fichiers(REELS):
        print(f"        ! {fichier.name} : extension inattendue, l'inventaire l'ignorera.")

    # 3. Fiches des fichiers réels
    fiches = [
        f
        for f in (REELS.rglob("*.md") if REELS.exists() else [])
        if f.stem != "LISEZ-MOI"
    ]
    sans_fiche = [
        f.name
        for f in fichiers_reels
        if not any(fiche.stem == f.stem for fiche in fiches)
    ]
    fiches_ok = bool(fichiers_reels) and not sans_fiche
    print(
        f"[{marque(fiches_ok)}] Fiches des fichiers réels : {len(fiches)} fiche(s) "
        f"pour {len(fichiers_reels)} classeur(s)"
    )
    if fichiers_reels and sans_fiche:
        blocages.append(
            f"{len(sans_fiche)} fichier(s) réel(s) sans fiche : "
            + ", ".join(sans_fiche[:5])
            + ("…" if len(sans_fiche) > 5 else "")
        )
        actions.append(
            "Écrire une fiche par fichier réel (le piège, ce que l'application devrait répondre) : "
            "je les rédige après l'inventaire, sur votre accord."
        )

    # 4. Vérité terrain
    noms_du_kit = {f.name for f in fichiers_kit}
    gabarits, erreurs = etat_gabarits(noms_du_kit)
    remplis = [g for g in gabarits if not g[1]]
    remplis_reels = [g for g in remplis if g[2]]
    verite_ok = len(remplis) >= MINIMUM_VERITES and bool(remplis_reels)
    print(
        f"[{marque(verite_ok)}] Vérité terrain : {len(remplis)} gabarit(s) rempli(s) "
        f"sur {MINIMUM_VERITES} demandés, dont {len(remplis_reels)} sur un fichier réel"
    )
    for nom, manquants, _ in gabarits:
        if manquants:
            print(f"        · {nom} : à remplir ({', '.join(manquants)})")
        else:
            print(f"        · {nom} : rempli")
    for erreur in erreurs:
        print(f"        ! {erreur}")
    if not verite_ok:
        if len(remplis) < MINIMUM_VERITES:
            blocages.append(
                f"{MINIMUM_VERITES - len(remplis)} gabarit(s) de vérité terrain encore à remplir "
                "(à la main, avant de lire la fiche)."
            )
        if not remplis_reels:
            blocages.append(
                "Aucune vérité terrain ne porte sur un fichier réel : il en faut au moins une."
            )
        actions.append(f"Remplir tests/verite-terrain/*.json (mode d'emploi : tests/verite-terrain/LISEZ-MOI.md).")

    # 5. Ce que ce contrôle ne peut pas savoir
    print()
    print("Vérifié par la commande de test, pas ici :")
    print(f"  {COMMANDE_TEST}")
    print("  → /health répond ; l'inventaire retrouve les 5 pièges et ne modifie pas le kit ;")
    print("    aucun fichier du produit ne contient un chemin vers le kit ; la page répond via /health.")

    print()
    if blocages:
        print(f"Phase 0 non close : {len(blocages)} point(s) bloquant(s).")
        for blocage in blocages:
            print(f"  - {blocage}")
        if actions:
            print()
            print("Prochaines actions :")
            for numero, action in enumerate(actions, start=1):
                print(f"  {numero}. {action}")
        return 1

    print("Phase 0 close : tout ce que ce contrôle sait vérifier est rempli.")
    print(f"Il reste à lancer la commande de test pour la partie technique.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
