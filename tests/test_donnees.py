#!/usr/bin/env python3
"""Tests de la lecture d'un contrat — `backend/app/donnees.py` (tâche T1.13).

Chaque cas fabrique son classeur dans un dossier temporaire : aucun test ne
dépend du corpus réel.

    .venv/Scripts/python -m unittest discover -s tests -p "test_donnees.py" -v

Ce qui est vérifié : la feuille et la zone viennent du contrat ; la ligne
d'en-tête est retrouvée par les intitulés, jamais devinée ; une colonne sans
intitulé se retrouve par sa lettre ; les lignes écartées ne sont pas lues ;
`regle_dates` convertit les dates ambiguës et laisse les autres valeurs avec
leur raison ; un fichier qui ne correspond plus au contrat est refusé ; une
colonne hors du contrat qui porte des valeurs est nommée.

Ce qui n'est pas vérifié ici : le script de bout en bout sur tout le corpus
(`scripts/bout_en_bout.py`), qui se lit à l'écran.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.contrat import ContratInvalide, construire_contrat  # noqa: E402
from backend.app.donnees import lire_contrat  # noqa: E402
from backend.app.importation import FichierRefuse  # noqa: E402
from backend.app.validation import colonnes_fichier, valider_fichier  # noqa: E402

CONTENU = [
    ["Ventes 2026"],
    ["Date", "Client", "Montant"],
    ["03/04/2026", "A", 10.0],
    ["05/06/2026", "B", 20.0],
    ["TOTAL", None, 30.0],
]


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self._tmp.name)
        self.fabriquer()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def fabriquer(self, contenu=CONTENU, fusions=()) -> None:
        classeur = openpyxl.Workbook()
        onglet = classeur.active
        onglet.title = "Ventes"
        for ligne in contenu:
            onglet.append(ligne)
        for plage in fusions:
            onglet.merge_cells(plage)
        chemin = self.dossier / "budget.xlsx"
        classeur.save(chemin)
        classeur.close()

    def contrat(self, **options) -> dict:
        resultat = valider_fichier(
            "budget.xlsx", "Ventes", dossier=self.dossier, **options
        )
        self.assertTrue(resultat["valide"], resultat["problemes"])
        return resultat["contrat"]


class TestLecture(Base):
    def test_feuille_et_zone_du_contrat(self) -> None:
        lu = lire_contrat(self.contrat(), dossier=self.dossier)
        self.assertEqual(lu["feuille"], "Ventes")
        self.assertEqual(lu["zone"], "A1:C5")
        self.assertEqual(lu["entete_ligne"], 2)
        self.assertEqual(lu["premiere_ligne"], 3)
        self.assertEqual(lu["derniere_ligne"], 4)
        self.assertEqual(lu["colonnes"], ["Date", "Client", "Montant"])

    def test_ligne_de_total_ecartee_non_lue(self) -> None:
        contrat = self.contrat()
        self.assertEqual(contrat["lignes_exclues"], [5])
        lu = lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(lu["nb_lignes"], 2)
        self.assertEqual([ligne["Client"] for ligne in lu["lignes"]], ["A", "B"])

    def test_sans_regle_les_dates_restent_du_texte(self) -> None:
        lu = lire_contrat(self.contrat(), dossier=self.dossier)
        self.assertEqual(lu["lignes"][0]["Date"], "03/04/2026")
        self.assertEqual(lu["conversions"], [])
        self.assertEqual(lu["restantes"], [])

    def test_regle_dates_convertit_a_la_lecture(self) -> None:
        contrat = self.contrat(dates={"A": {"jour_mois": "mm/jj"}})
        lu = lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(lu["lignes"][0]["Date"], date(2026, 3, 4))
        self.assertEqual(lu["lignes"][1]["Date"], date(2026, 5, 6))
        self.assertEqual(len(lu["conversions"]), 2)
        self.assertEqual(lu["conversions"][0]["avant"], "03/04/2026")
        self.assertEqual(lu["conversions"][0]["apres"], "04/03/2026")
        self.assertEqual(lu["conversions"][0]["regle"], "date écrite (mm/jj)")
        self.assertEqual(lu["restantes"], [])

    def test_valeur_non_convertie_garde_sa_forme_et_sa_raison(self) -> None:
        self.fabriquer(
            [
                ["Date", "Client", "Montant"],
                ["03/04/2026", "A", 10.0],
                ["pas une date", "B", 20.0],
            ]
        )
        contrat = self.contrat(
            colonnes=[{"lettre": "A", "type": "date"}],
            dates={"A": {"jour_mois": "mm/jj"}},
        )
        lu = lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(lu["lignes"][0]["Date"], date(2026, 3, 4))
        self.assertEqual(lu["lignes"][1]["Date"], "pas une date")
        self.assertEqual(len(lu["restantes"]), 1)
        self.assertEqual(lu["restantes"][0]["colonne"], "Date")
        self.assertEqual(lu["restantes"][0]["ligne"], 3)
        self.assertEqual(
            lu["restantes"][0]["raison"], "valeur non lue comme une date avec ce choix"
        )


class TestColonneSansIntitule(Base):
    def test_retrouvee_par_sa_lettre(self) -> None:
        self.fabriquer(
            [
                ["Date", "", "Montant"],
                ["03/04/2026", "x", 10.0],
                ["05/06/2026", "y", 20.0],
            ]
        )
        contrat = self.contrat()
        noms = [colonne["nom"] for colonne in contrat["colonnes"]]
        self.assertEqual(noms, ["Date", "B", "Montant"])
        lu = lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(lu["entete_ligne"], 1)
        self.assertEqual([ligne["B"] for ligne in lu["lignes"]], ["x", "y"])


class TestEnteteDeuxNiveaux(Base):
    """Un en-tête sur deux lignes : le second niveau n'est pas une donnée."""

    def test_second_niveau_non_lu_comme_donnee(self) -> None:
        self.fabriquer(
            [
                ["Région", "Ville", "Mois", "Ventes", None],
                [None, None, None, "Commandes", "CA"],
                ["Nord", "Lille", "2026-03", 344, 22335.17],
                ["Sud", "Nice", "2026-04", 120, 8000.0],
            ],
            fusions=("A1:A2", "B1:B2", "C1:C2", "D1:E1"),
        )
        contrat = self.contrat()
        noms = [colonne["nom"] for colonne in contrat["colonnes"]]
        self.assertEqual(noms, ["Région", "Ville", "Mois", "Commandes", "CA"])
        lu = lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(lu["entete_ligne"], 1)
        self.assertEqual(lu["premiere_ligne"], 3)
        self.assertEqual(lu["nb_lignes"], 2)
        self.assertEqual(lu["lignes"][0]["Commandes"], 344)


class TestLettreEtTexte(Base):
    """Une lettre qui désigne une autre colonne que le texte du même nom."""

    def test_ambiguite_refusee(self) -> None:
        self.fabriquer(
            [
                ["Date", "", "B"],
                ["03/04/2026", "x", 10.0],
                ["05/06/2026", "y", 20.0],
            ]
        )
        table = colonnes_fichier("budget.xlsx", "Ventes", dossier=self.dossier)
        contrat = construire_contrat(
            fichier="budget.xlsx",
            feuille="Ventes",
            zone=table["zone"],
            colonnes=[
                {
                    "nom": "Date",
                    "intitule": "Date",
                    "type": "date",
                    "role": "date",
                    "confiance": "fiable",
                },
                {
                    "nom": "B",
                    "intitule": "B",
                    "type": "texte",
                    "role": "dimension",
                    "confiance": "fiable",
                },
                {
                    "nom": "B",
                    "intitule": "B2",
                    "type": "texte",
                    "role": "dimension",
                    "confiance": "fiable",
                },
            ],
        )
        with self.assertRaises(FichierRefuse) as capture:
            lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(capture.exception.code, "entete")
        self.assertIn("ne dit pas laquelle lire", str(capture.exception))


class TestRefus(Base):
    def test_intitule_du_contrat_absent_du_fichier(self) -> None:
        contrat = self.contrat()
        contrat["colonnes"][1]["nom"] = "Inconnu"
        with self.assertRaises(FichierRefuse) as capture:
            lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(capture.exception.code, "entete")
        self.assertIn("« Inconnu »", str(capture.exception))

    def test_ligne_ecartee_hors_des_donnees(self) -> None:
        contrat = self.contrat()
        contrat["lignes_exclues"] = [99]
        with self.assertRaises(FichierRefuse) as capture:
            lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(capture.exception.code, "ligne")
        self.assertIn("la ligne 99", str(capture.exception))

    def test_contrat_invalide_refuse_avant_lecture(self) -> None:
        contrat = self.contrat()
        del contrat["source"]["zone"]
        with self.assertRaises(ContratInvalide) as capture:
            lire_contrat(contrat, dossier=self.dossier)
        self.assertIn("contrat.source.zone", str(capture.exception))


class TestColonneHorsContrat(Base):
    def test_colonne_avec_valeurs_nommee(self) -> None:
        table = colonnes_fichier("budget.xlsx", "Ventes", dossier=self.dossier)
        gardees = [
            {
                cle: colonne[cle]
                for cle in ("nom", "intitule", "type", "role", "confiance")
            }
            for colonne in table["colonnes"][:2]
        ]
        contrat = construire_contrat(
            fichier="budget.xlsx",
            feuille="Ventes",
            zone=table["zone"],
            colonnes=gardees,
            lignes_exclues=[5],
        )
        lu = lire_contrat(contrat, dossier=self.dossier)
        self.assertEqual(lu["colonnes_hors_contrat"], ["C"])
        self.assertEqual(len(lu["alertes"]), 1)
        self.assertIn("hors du contrat", lu["alertes"][0])


if __name__ == "__main__":
    unittest.main()
