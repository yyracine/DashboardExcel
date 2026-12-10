#!/usr/bin/env python3
"""Tests de la détection T1.1 — zone utilisée et ligne d'en-tête.

Chaque cas fabrique son propre classeur dans un dossier temporaire : les tests
ne dépendent d'aucun fichier du corpus, donc ils passent sur la CI où les
classeurs réels ne sont pas versionnés.

    .venv/Scripts/python -m unittest discover -s tests -p "test_detection.py" -v

Ce qui est vérifié : la ligne d'en-tête proposée, la zone utile (et le fait que
la zone déclarée par Excel peut être plus large), les lignes vides et de total
nommées sans être retirées, les colonnes vides et les colonnes remplies sans
intitulé (nommées par leur lettre), une ligne qui ne contient qu'une formule
sans valeur calculée (jamais une ligne vide, décision 19), l'absence d'en-tête
reconnu sur un tableau de nombres, et l'indépendance vis-à-vis du nom de
fichier.

Ce qui n'est pas vérifié ici : la justesse sur de vrais classeurs — c'est le
rôle de `scripts/mesurer_detection.py`, contre la vérité terrain.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.detection import (  # noqa: E402
    detecter_classeur,
    detecter_feuille,
    zone_utilisee,
)


def fabriquer(
    dossier: Path,
    nom: str,
    lignes: list[list],
    feuille: str = "Donnees",
    fusions: tuple[str, ...] = (),
) -> Path:
    classeur = openpyxl.Workbook()
    onglet = classeur.active
    onglet.title = feuille
    for i, ligne in enumerate(lignes, start=1):
        for j, valeur in enumerate(ligne, start=1):
            if valeur is not None:
                onglet.cell(row=i, column=j, value=valeur)
    for plage in fusions:
        onglet.merge_cells(plage)
    chemin = dossier / nom
    classeur.save(chemin)
    return chemin


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def feuille(self, lignes, **options) -> dict:
        chemin = fabriquer(self.dossier, "essai.xlsx", lignes, **options)
        resultat = detecter_classeur(chemin)
        return resultat["feuilles"][0]


class TestEntete(Base):
    def test_titre_fusionne_sur_toute_la_largeur_n_est_pas_un_niveau(self) -> None:
        feuille = self.feuille(
            [
                ["Ventes 2026", None, None],
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.5],
                ["02/01/2026", "B", 20.0],
            ],
            fusions=("A1:C1",),
        )
        entete = feuille["entete"]
        self.assertEqual(entete["ligne"], 2)
        self.assertFalse(entete["deux_niveaux"])

    def test_entete_en_ligne_1(self) -> None:
        feuille = self.feuille(
            [
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.5],
                ["02/01/2026", "B", 20.0],
                ["03/01/2026", "C", 30.25],
            ]
        )
        self.assertEqual(feuille["entete"]["ligne"], 1)
        self.assertEqual(feuille["entete"]["confiance"], "fiable")
        self.assertEqual(feuille["reference_utilisee"], "A1:C4")
        self.assertEqual(feuille["donnees"]["premiere_ligne"], 2)
        self.assertEqual(feuille["donnees"]["derniere_ligne"], 4)
        self.assertEqual(feuille["donnees"]["nb_retenues"], 3)

    def test_titre_et_commentaire_au_dessus(self) -> None:
        feuille = self.feuille(
            [
                ["Ventes 2026"],
                ["Export du 01/01/2026"],
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.5],
                ["02/01/2026", "B", 20.0],
            ]
        )
        self.assertEqual(feuille["entete"]["ligne"], 3)
        self.assertEqual(feuille["donnees"]["premiere_ligne"], 4)
        self.assertTrue(
            any("en-tête décalé" in alerte for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_entete_en_ligne_2(self) -> None:
        feuille = self.feuille(
            [
                ["Masse salariale — décembre"],
                ["Service", "Effectif", "Montant"],
                ["PARIS", 13, 1234.5],
                ["LYON", 4, 987.0],
            ]
        )
        self.assertEqual(feuille["entete"]["ligne"], 2)
        self.assertEqual(feuille["donnees"]["premiere_ligne"], 3)

    def test_tableau_de_nombres_sans_entete(self) -> None:
        feuille = self.feuille(
            [
                [1.0, 2.0, 3.0],
                [4.0, 5.0, 6.0],
                [7.0, 8.0, 9.0],
            ]
        )
        self.assertIsNone(feuille["entete"])
        self.assertTrue(
            any("aucun en-tête" in alerte for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_entete_deux_niveaux(self) -> None:
        # Deux groupes fusionnés au-dessus des intitulés : le premier niveau
        # porte le groupe, le second le nom de la colonne. Un titre unique
        # fusionné sur toute la largeur n'est pas un en-tête à deux niveaux.
        feuille = self.feuille(
            [
                ["Ventes", None, None, "Objectifs", None, None],
                ["Date", "Client", "Montant", "CA", "Charges", "Marge"],
                ["01/01/2026", "A", 10.5, 1000, 400, 600],
                ["02/01/2026", "B", 20.0, 1500, 500, 1000],
            ],
            fusions=("A1:C1", "D1:F1"),
        )
        entete = feuille["entete"]
        self.assertEqual(entete["niveaux"], [1, 2])
        self.assertTrue(entete["deux_niveaux"])
        self.assertEqual(entete["confiance"], "à vérifier")
        self.assertEqual(feuille["donnees"]["premiere_ligne"], 3)

    def test_nom_de_fichier_sans_effet(self) -> None:
        lignes = [
            ["Date", "Client", "Montant"],
            ["01/01/2026", "A", 10.5],
            ["02/01/2026", "B", 20.0],
        ]
        premier = fabriquer(self.dossier, "sans-importance.xlsx", lignes)
        second = fabriquer(self.dossier, "tout-autre-nom.xlsx", lignes)
        a = detecter_classeur(premier)["feuilles"][0]
        b = detecter_classeur(second)["feuilles"][0]
        self.assertEqual(a["entete"]["ligne"], b["entete"]["ligne"])
        self.assertEqual(a["reference_utilisee"], b["reference_utilisee"])
        self.assertEqual(a["donnees"]["nb_retenues"], b["donnees"]["nb_retenues"])


class TestZone(Base):
    def test_zone_declaree_plus_large_que_la_zone_utile(self) -> None:
        chemin = fabriquer(
            self.dossier,
            "decor.xlsx",
            [
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.5],
                ["02/01/2026", "B", 20.0],
            ],
        )
        # Cellule vidée mais encore stylée : Excel la garde dans ses dimensions,
        # elle ne porte aucune valeur et ne doit pas compter comme une colonne.
        classeur = openpyxl.load_workbook(chemin)
        classeur.active["H9"].number_format = "0.00"
        classeur.save(chemin)

        feuille = detecter_classeur(chemin)["feuilles"][0]
        self.assertEqual(feuille["zone_excel"], "A1:H9")
        self.assertEqual(feuille["reference_utilisee"], "A1:C3")
        self.assertTrue(
            any("zone déclarée par Excel" in alerte for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_feuille_vide(self) -> None:
        feuille = self.feuille([])
        self.assertIsNone(feuille["zone_utilisee"])
        self.assertIsNone(feuille["entete"])
        self.assertIn("feuille entièrement vide", feuille["alertes"][0])

    def test_zone_utilisee_ignore_les_bords_vides(self) -> None:
        grille = [
            [None, None, None],
            [None, "a", None],
            [None, "b", None],
        ]
        self.assertEqual(
            zone_utilisee(grille),
            {"min_ligne": 2, "max_ligne": 3, "min_colonne": 2, "max_colonne": 2},
        )

    def test_detecter_feuille_sans_classeur(self) -> None:
        grille = [["Date", "Montant"], ["01/01/2026", 10.5]]
        feuille = detecter_feuille(grille, dimensions_excel="A1:C5", nom="Essai")
        self.assertEqual(feuille["feuille"], "Essai")
        self.assertEqual(feuille["entete"]["ligne"], 1)
        self.assertEqual(feuille["reference_utilisee"], "A1:B2")


class TestLignesEcartees(Base):
    def test_ligne_de_total_nommee_mais_gardee_dans_la_zone(self) -> None:
        feuille = self.feuille(
            [
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.5],
                ["02/01/2026", "B", 20.0],
                ["03/01/2026", "C", 30.0],
                ["TOTAL", None, 60.5],
            ]
        )
        donnees = feuille["donnees"]
        self.assertEqual(donnees["lignes_de_total"], [{"ligne": 5, "libelle": "TOTAL"}])
        self.assertEqual(donnees["nb_retenues"], 3)
        self.assertEqual(donnees["derniere_ligne"], 5)
        self.assertTrue(
            any("total ou sous-total" in alerte for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_sous_totaux_au_milieu_du_tableau(self) -> None:
        # Cas du fichier 06 du kit : les sous-totaux coupent les données en
        # blocs, et le total général ferme le tableau.
        feuille = self.feuille(
            [
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.0],
                ["02/01/2026", "B", 20.0],
                ["Sous-total", None, 30.0],
                ["03/01/2026", "C", 30.0],
                ["TOTAL GÉNÉRAL", None, 60.0],
            ]
        )
        donnees = feuille["donnees"]
        self.assertEqual(
            donnees["lignes_de_total"],
            [
                {"ligne": 4, "libelle": "Sous-total"},
                {"ligne": 6, "libelle": "TOTAL GÉNÉRAL"},
            ],
        )
        self.assertEqual(donnees["nb_retenues"], 3)

    def test_ligne_vide_au_milieu(self) -> None:
        feuille = self.feuille(
            [
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.5],
                [None, None, None],
                ["03/01/2026", "C", 30.0],
            ]
        )
        donnees = feuille["donnees"]
        self.assertEqual(donnees["lignes_vides"], [3])
        self.assertEqual(donnees["nb_retenues"], 2)
        self.assertEqual(donnees["derniere_ligne"], 4)


class TestColonnes(Base):
    def test_colonne_vide_au_milieu_signalee(self) -> None:
        # La zone commence en B : les lettres rendues doivent être celles
        # d'Excel, pas les indices de la sous-grille.
        feuille = self.feuille(
            [
                [None, "Date", None, "Montant"],
                [None, "01/01/2026", None, 10.5],
                [None, "02/01/2026", None, 20.0],
            ]
        )
        self.assertEqual(feuille["reference_utilisee"], "B1:D3")
        self.assertEqual(feuille["colonnes"]["vides"], ["C"])
        self.assertEqual(feuille["colonnes"]["sans_intitule"], [])
        self.assertTrue(
            any("entièrement vide" in alerte for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_colonne_remplie_sans_intitule(self) -> None:
        feuille = self.feuille(
            [
                ["Date", "Client", None],
                ["01/01/2026", "A", 10.5],
                ["02/01/2026", "B", 20.0],
            ]
        )
        self.assertEqual(feuille["colonnes"]["vides"], [])
        self.assertEqual(feuille["colonnes"]["sans_intitule"], ["C"])
        self.assertTrue(
            any("sans intitulé" in alerte for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_tableau_complet_ne_declenche_aucune_alerte_de_colonne(self) -> None:
        feuille = self.feuille(
            [
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.5],
                ["02/01/2026", "B", 20.0],
            ]
        )
        self.assertEqual(feuille["colonnes"], {"vides": [], "sans_intitule": []})
        self.assertFalse(
            any("colonne" in alerte.lower() for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_feuille_vide_sans_colonne(self) -> None:
        feuille = self.feuille([])
        self.assertEqual(feuille["colonnes"], {"vides": [], "sans_intitule": []})


class TestFormules(Base):
    def test_ligne_de_formule_n_est_pas_vide(self) -> None:
        # Ligne 3 : aucune valeur, une formule sans valeur enregistrée.
        # Ligne 4 : rien du tout. Les deux ne doivent pas être confondues.
        feuille = self.feuille(
            [
                ["Date", "Client", "Montant"],
                ["01/01/2026", "A", 10.0],
                [None, None, "=C2*2"],
                [None, None, None],
                ["04/01/2026", "D", 40.0],
            ]
        )
        donnees = feuille["donnees"]
        self.assertEqual(donnees["lignes_formule"], [3])
        self.assertEqual(donnees["lignes_vides"], [4])
        self.assertEqual(donnees["nb_retenues"], 3)
        self.assertEqual(donnees["derniere_ligne"], 5)
        self.assertTrue(
            any("formule sans valeur" in alerte for alerte in feuille["alertes"]),
            feuille["alertes"],
        )

    def test_colonne_de_formules_n_est_pas_entierement_vide(self) -> None:
        feuille = self.feuille(
            [
                ["Date", "Montant", None, "Autre"],
                ["01/01/2026", 10.0, None, "x"],
                ["02/01/2026", 20.0, "=B2*2", "y"],
                ["03/01/2026", 30.0, "=B3*2", "z"],
            ]
        )
        self.assertEqual(feuille["reference_utilisee"], "A1:D4")
        self.assertEqual(feuille["colonnes"]["vides"], [])

    def test_formule_au_dela_de_la_zone_n_ajoute_aucune_ligne(self) -> None:
        # La zone utile s'arrête à la dernière valeur : une formule seule en
        # dessous n'est pas atteinte, et rien ne doit être inventé pour elle.
        feuille = self.feuille(
            [
                ["Date", "Montant"],
                ["01/01/2026", 10.0],
                ["02/01/2026", 20.0],
                [None, "=B2+B3"],
            ]
        )
        self.assertEqual(feuille["reference_utilisee"], "A1:B3")
        self.assertEqual(feuille["donnees"]["lignes_formule"], [])
        self.assertEqual(feuille["donnees"]["lignes_vides"], [])


class TestClasseur(Base):
    def test_plusieurs_feuilles_dont_une_vide(self) -> None:
        classeur = openpyxl.Workbook()
        premiere = classeur.active
        premiere.title = "Factures"
        premiere.append(["Date", "Client", "Montant"])
        premiere.append(["01/01/2026", "A", 10.5])
        classeur.create_sheet("Feuil2")
        chemin = self.dossier / "deux-feuilles.xlsx"
        classeur.save(chemin)

        resultat = detecter_classeur(chemin)
        noms = [f["feuille"] for f in resultat["feuilles"]]
        self.assertEqual(noms, ["Factures", "Feuil2"])
        self.assertIsNone(resultat["feuilles"][1]["zone_utilisee"])
        self.assertEqual(resultat["feuilles"][0]["entete"]["ligne"], 1)


if __name__ == "__main__":
    unittest.main()
