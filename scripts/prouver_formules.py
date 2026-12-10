#!/usr/bin/env python3
"""Preuve : une formule sans valeur calculée n'est pas une ligne vide.

Fabrique un classeur dans le dossier temporaire du système, le fait lire par
`detecter_classeur`, affiche les alertes, puis compare la sortie à ce que la
décision 19 demande. Le classeur est effacé ensuite : rien n'entre au corpus.

Le classeur porte trois cas sur une feuille : ligne 3 avec une formule seule,
ligne 4 vraiment vide, colonne D avec des formules seulement.

Usage :
    .venv/Scripts/python scripts/prouver_formules.py

Code de sortie : 0 si les cinq contrôles tiennent, 1 sinon.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.detection import detecter_classeur  # noqa: E402

FEUILLE = "Ventes"


def fabriquer(chemin: Path) -> None:
    """Écrit le classeur de preuve. openpyxl n'enregistre aucune valeur calculée."""
    classeur = openpyxl.Workbook()
    onglet = classeur.active
    onglet.title = FEUILLE
    for ligne in (
        ["Date", "Client", "Montant", None, "Autre"],
        ["01/01/2026", "A", 10.0, "=C2*2", "x"],
        [None, None, "=C2*3", None, None],
        [None, None, None, None, None],
        ["05/01/2026", "D", 40.0, "=C5*2", "z"],
    ):
        onglet.append(ligne)
    classeur.save(chemin)
    classeur.close()


def controler(chemin: Path, feuille: dict) -> list[tuple[bool, str]]:
    """Compare la sortie de la détection à ce que la décision 19 demande."""
    classeur = openpyxl.load_workbook(chemin, data_only=True)
    valeurs = [classeur[FEUILLE][reference].value for reference in ("C3", "D2")]
    classeur.close()

    donnees = feuille["donnees"]
    vides = feuille["colonnes"]["vides"]
    return [
        (
            valeurs == [None, None],
            f"sans valeur enregistrée, C3 et D2 lus avec data_only = {valeurs}",
        ),
        (
            donnees["lignes_formule"] == [3],
            f"ligne de formule nommée : {donnees['lignes_formule']}",
        ),
        (
            donnees["lignes_vides"] == [4],
            f"ligne vraiment vide : {donnees['lignes_vides']}",
        ),
        ("D" not in vides, f"colonne de formules non dite vide : vides = {vides}"),
        (
            any("formule sans valeur" in alerte for alerte in feuille["alertes"]),
            "alerte de formule présente",
        ),
    ]


def main() -> int:
    dossier = Path(tempfile.mkdtemp(prefix="preuve-formule-"))
    chemin = dossier / "formule-sans-valeur.xlsx"
    try:
        fabriquer(chemin)
        feuille = detecter_classeur(chemin)["feuilles"][0]

        print("Preuve : formule sans valeur calculée (décision 19)")
        print(f"Classeur fabriqué, lu, puis effacé : {chemin}")
        print("— ce que dit detecter_classeur —")
        print(f"   zone utile {feuille['reference_utilisee']}")
        print(f"   lignes_formule : {feuille['donnees']['lignes_formule']}")
        print(f"   lignes_vides : {feuille['donnees']['lignes_vides']}")
        print(f"   colonnes vides : {feuille['colonnes']['vides']}")
        for alerte in feuille["alertes"]:
            print(f"   ⚠ {alerte}")

        print("— contrôle —")
        essais = controler(chemin, feuille)
        for reussi, texte in essais:
            print(f"   {'=' if reussi else '≠'} {texte}")
        rates = sum(1 for reussi, _ in essais if not reussi)
        tenus = len(essais) - rates
        print(f"## Bilan : {tenus} contrôle(s) tenu(s), {rates} raté(s)")
        if rates:
            print("   code 1 : la détection ne dit plus ce que la décision 19 veut")
            return 1
        print("   code 0 : la preuve tient")
        return 0
    finally:
        chemin.unlink(missing_ok=True)
        dossier.rmdir()


if __name__ == "__main__":
    sys.exit(main())
