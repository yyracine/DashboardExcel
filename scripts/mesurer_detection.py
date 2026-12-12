#!/usr/bin/env python3
"""Mesure la détection T1.1 : zone utilisée et ligne d'en-tête.

Trois sources sont mises côte à côte, jamais fondues :

1. le **détecteur du produit** (`backend/app/detection.py`) ;
2. la **vérité terrain** écrite à la main dans `tests/verite-terrain/*.json`,
   remplie classeur ouvert, avant toute lecture de la sortie du détecteur ;
3. l'**inventaire** (`scripts/inventaire.py`), outil de diagnostic, dont
   l'heuristique d'en-tête est indépendante de celle du produit.

Ce que le script ne fait jamais : il ne modifie aucun fichier, il ne corrige
aucun écart et il ne remplit pas un gabarit. Il montre les trois versions.

Niveaux affichés :
  = identique       les deux sources disent la même chose
  ≠ écart           les deux sources se contredisent
  … non mesurable   le gabarit est vide, le fichier absent, la feuille inconnue

Code de sortie :
  0  tout ce qui était comparable est identique
  1  au moins un écart
  2  rien d'écarté, mais la mesure est incomplète

Usage :
  .venv/Scripts/python scripts/mesurer_detection.py
  .venv/Scripts/python scripts/mesurer_detection.py --kit
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))
if str(RACINE / "scripts") not in sys.path:
    sys.path.insert(0, str(RACINE / "scripts"))

from backend.app.detection import (  # noqa: E402
    detecter_classeur,
    feuille_la_plus_remplie,
    reference_zone,
)
import inventaire  # noqa: E402
from openpyxl.utils import get_column_letter  # noqa: E402

DOSSIER_REEL = RACINE / "corpus" / "phase-0" / "fichiers-utilisateur"
DOSSIER_KIT = RACINE / "corpus" / "phase-0" / "kit-de-depart"
TERRAIN = RACINE / "tests" / "verite-terrain"
EXTENSIONS = {".xlsx", ".xlsm"}

# Fichiers du kit qui ont un gabarit rempli à la main : la mesure de T1.1 sur le
# corpus difficile, demandée par le plan.
CLES_KIT = (
    "01-titre-et-commentaire.xlsx",
    "05-nombres-en-texte.xlsx",
    "06-sous-totaux-au-milieu.xlsx",
)


def classbooks(dossier: Path, seulement: tuple[str, ...] | None = None) -> list[Path]:
    if not dossier.exists():
        return []
    fichiers = sorted(
        p
        for p in dossier.iterdir()
        if p.is_file() and p.suffix.lower() in EXTENSIONS and not p.name.startswith("~$")
    )
    if seulement is not None:
        voulus = {n.lower() for n in seulement}
        fichiers = [p for p in fichiers if p.name.lower() in voulus]
    return fichiers


def gabarits(dossier: Path = TERRAIN) -> dict[str, tuple[Path, dict]]:
    """Gabarits indexés par nom de classeur. Les clés `_` sont des commentaires."""
    index: dict[str, tuple[Path, dict]] = {}
    for chemin in sorted(dossier.glob("*.json")):
        if chemin.name.startswith("_"):
            continue
        try:
            contenu = json.loads(chemin.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        nom = contenu.get("fichier")
        if isinstance(nom, str) and nom:
            index[nom.lower()] = (chemin, contenu)
    return index


def terrain_rempli(gabarit: dict) -> bool:
    """Un gabarit est rempli s'il a un rédacteur et une ligne d'en-tête."""
    return bool(gabarit.get("redige_par")) and isinstance(gabarit.get("ligne_entete"), int)


def feuille_lue(resultat: dict, gabarit: dict | None) -> tuple[dict | None, str]:
    """Feuille mesurée, et la raison du choix.

    La feuille nommée par le gabarit l'emporte : c'est le choix humain. À défaut,
    la feuille la plus remplie est retenue, et la raison est écrite.
    """
    nom = (gabarit or {}).get("feuille")
    if isinstance(nom, str) and nom:
        trouvee = next((f for f in resultat["feuilles"] if f["feuille"] == nom), None)
        if trouvee is not None:
            return trouvee, "feuille nommée par le gabarit"
        return None, f"feuille « {nom} » absente du classeur"
    choisi = feuille_la_plus_remplie(resultat)
    if choisi is None:
        return None, "aucune feuille ne porte de valeur"
    return choisi, "feuille la plus remplie (aucun gabarit ne la nomme)"


def ecart(champ: str, detecteur: Any, autre: Any, source: str) -> tuple[str, str]:
    niveau = "=" if detecteur == autre else "≠"
    return niveau, f"{champ} {niveau} {detecteur} (détecteur) / {autre} ({source})"


def comparer_terrain(feuille: dict, gabarit: dict) -> list[tuple[str, str]]:
    lignes: list[tuple[str, str]] = []
    entete = feuille["entete"]
    donnees = feuille["donnees"]
    detecte_entete = entete["ligne"] if entete else None

    lignes.append(ecart("en-tête", detecte_entete, gabarit.get("ligne_entete"), "gabarit"))
    lignes.append(
        ecart(
            "première ligne de données",
            donnees["premiere_ligne"],
            gabarit.get("premiere_ligne_donnees"),
            "gabarit",
        )
    )
    lignes.append(
        ecart(
            "dernière ligne de données",
            donnees["derniere_ligne"],
            gabarit.get("derniere_ligne_donnees"),
            "gabarit",
        )
    )

    if entete:
        lignes.append(
            (
                "·",
                f"confiance annoncée par le détecteur : {entete['confiance']} "
                f"(score {entete['score']:.2f}) — le gabarit ne la note pas",
            )
        )

    exclues = gabarit.get("lignes_a_exclure") or []
    numeros = {e.get("ligne") for e in exclues if isinstance(e, dict)}
    if numeros:
        detectees = {t["ligne"] for t in donnees["lignes_de_total"]}
        if numeros <= detectees | {donnees["derniere_ligne"]}:
            lignes.append(
                (
                    "·",
                    "lignes exclues par le gabarit "
                    f"{sorted(n for n in numeros if n)} : "
                    f"totaux vus par le détecteur {sorted(detectees)}",
                )
            )
        else:
            lignes.append(
                (
                    "?",
                    "à examiner : lignes exclues par le gabarit "
                    f"{sorted(numeros)} — totaux vus par le détecteur {sorted(detectees)}",
                )
            )
    return lignes


def _derniere_colonne(colonnes: list[dict]) -> str | None:
    from openpyxl.utils import column_index_from_string
    remplies = [
        c["lettre"]
        for c in colonnes
        if c.get("remplies") or c.get("non_calculees")
    ]
    if not remplies:
        return None
    return max(remplies, key=column_index_from_string)


def comparer_inventaire(feuille: dict, analyse: dict) -> list[tuple[str, str]]:
    # L'inventaire nomme la feuille `nom` ; le détecteur la nomme `feuille`.
    cible = next((f for f in analyse["feuilles"] if f["nom"] == feuille["feuille"]), None)
    if cible is None or analyse.get("erreur"):
        return [("…", f"inventaire : {analyse.get('erreur') or 'feuille absente'}")]

    entete_inv = cible["entete"]
    classement = cible["classement"]
    entete = feuille["entete"]
    donnees = feuille["donnees"]

    lignes = [
        ecart(
            "en-tête",
            entete["ligne"] if entete else None,
            entete_inv["ligne"] if entete_inv else None,
            "inventaire",
        ),
        ecart(
            "lignes retenues",
            donnees["nb_retenues"],
            len(classement["retenues"]),
            "inventaire",
        ),
    ]

    derniere_inv = max(
        list(classement["retenues"]) + [t[0] for t in classement["totaux"]],
        default=None,
    )
    lignes.append(ecart("dernière ligne", donnees["derniere_ligne"], derniere_inv, "inventaire"))
    lignes.append(
        ecart(
            "dernière colonne",
            get_column_letter(feuille["zone_utilisee"]["max_colonne"]),
            _derniere_colonne(cible["colonnes"]),
            "inventaire",
        )
    )
    return lignes


def titre_fichier(chemin: Path, feuille: dict, raison: str) -> None:
    print("")
    print(f"## {chemin.name}")
    print(f"   feuille « {feuille['feuille']} » ({raison}) — zone Excel {feuille['zone_excel']}")
    entete = feuille["entete"]
    if entete:
        niveaux = "–".join(map(str, entete["niveaux"]))
        deux = " (deux niveaux)" if entete["deux_niveaux"] else ""
        print(
            f"   en-tête ligne {niveaux}{deux} — confiance {entete['confiance']} "
            f"(score {entete['score']:.2f})"
        )
        for candidat in entete["candidats"][:3]:
            titres = ", ".join(candidat["titres"])
            print(f"     candidat ligne {candidat['ligne']} : {candidat['score']:.2f} — {titres}")
    else:
        print("   en-tête : aucun reconnu")
    donnees = feuille["donnees"]
    print(
        f"   zone utile {feuille['reference_utilisee']} — données "
        f"{donnees['premiere_ligne']}–{donnees['derniere_ligne']} — "
        f"{donnees['nb_retenues']} ligne(s) retenue(s)"
    )
    for alerte in feuille["alertes"]:
        print(f"   ⚠ {alerte}")


def mesurer(dossier: Path, seulement: tuple[str, ...] | None, index: dict) -> tuple[int, int, int]:
    fichiers = classbooks(dossier, seulement)
    print(f"Classeurs : {len(fichiers)} dans {dossier.relative_to(RACINE).as_posix()}")
    if not fichiers:
        return 0, 0, 1

    accords = ecarts = non_mesurables = 0

    for chemin in fichiers:
        gabarit = index.get(chemin.name.lower())
        contenu = gabarit[1] if gabarit else None
        resultat = detecter_classeur(chemin)
        feuille, raison = feuille_lue(resultat, contenu)
        if feuille is None:
            print("")
            print(f"## {chemin.name}")
            print(f"   … non mesurable : {raison}")
            non_mesurables += 1
            continue

        titre_fichier(chemin, feuille, raison)

        if contenu is None:
            print("   … vérité terrain : aucun gabarit pour ce classeur")
            non_mesurables += 1
        elif not terrain_rempli(contenu):
            chemin_gabarit = gabarit[0].relative_to(RACINE).as_posix()
            print(f"   … vérité terrain : gabarit vide ({chemin_gabarit})")
            non_mesurables += 1
        else:
            print("   — contre la vérité terrain —")
            for niveau, texte_ligne in comparer_terrain(feuille, contenu):
                print(f"   {niveau} {texte_ligne}")
                if niveau == "≠":
                    ecarts += 1
                elif niveau in ("=", "·"):
                    accords += 1

        print("   — contre scripts/inventaire.py —")
        analyse = inventaire.analyser_fichier(chemin, RACINE, dossier)
        for niveau, texte_ligne in comparer_inventaire(feuille, analyse):
            print(f"   {niveau} {texte_ligne}")
            if niveau == "≠":
                ecarts += 1
            elif niveau in ("=", "·"):
                accords += 1

    return accords, ecarts, non_mesurables


def main() -> int:
    analyseur = argparse.ArgumentParser(
        description="Mesure la détection de zone et d'en-tête (T1.1)."
    )
    analyseur.add_argument(
        "--dossier",
        type=Path,
        default=None,
        help="dossier de classeurs à mesurer (défaut : corpus réel, ou le kit avec --kit)",
    )
    analyseur.add_argument(
        "--kit",
        action="store_true",
        help="mesure les classeurs du kit qui ont un gabarit rempli (01, 05, 06)",
    )
    options = analyseur.parse_args()

    dossier = options.dossier or (DOSSIER_KIT if options.kit else DOSSIER_REEL)
    # Un chemin relatif part de la racine du dépôt, comme les autres scripts.
    if not dossier.is_absolute():
        dossier = RACINE / dossier
    seulement = CLES_KIT if options.kit and options.dossier is None else None
    index = gabarits()

    print("Mesure de la détection T1.1 — zone utilisée et ligne d'en-tête")
    print("Niveaux : = identique, ≠ écart, … non mesurable, · information")
    accords, ecarts, non_mesurables = mesurer(dossier, seulement, index)

    print("")
    print("## Bilan")
    print(f"   concordances : {accords}")
    print(f"   écarts       : {ecarts}")
    print(f"   non mesurables : {non_mesurables}")
    if ecarts:
        print("   code 1 : au moins un écart entre deux sources")
        return 1
    if non_mesurables:
        print("   code 2 : mesure incomplète, aucun écart constaté")
        return 2
    print("   code 0 : tout ce qui était comparable est identique")
    return 0


if __name__ == "__main__":
    sys.exit(main())
