#!/usr/bin/env python3
"""Tests des dates — `backend/app/dates.py` (tâche T1.7).

Chaque cas fabrique son classeur dans un dossier temporaire : aucun test ne
dépend du corpus.

    .venv/Scripts/python -m unittest discover -s tests -p "test_dates.py" -v

Ce qui est vérifié : la lecture d'un numéro de série avec le point de départ du
classeur (1900, 1904, et le 29 février 1900 d'Excel), les bornes, la perte de
l'heure ; les faits d'une colonne mêlant vraie date, date écrite, date ambiguë,
numéro de série et valeur illisible ; les deux questions, avec les deux lectures
possibles ; l'absence de question quand rien n'est ambigu ; et surtout qu'aucune
conversion n'a lieu sans réponse, chaque valeur laissée telle quelle portant sa
raison.

Ce qui n'est pas vérifié ici : la question à l'écran (elle vient avec E3,
tâche T1.8) ni un classeur Mac réel — le point de départ 1904 est testé par
`lire_serie` seulement.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.dates import (  # noqa: E402
    analyser_colonne,
    analyser_fichier,
    appliquer,
    appliquer_fichier,
    lire_serie,
)
from backend.app.importation import FichierRefuse  # noqa: E402
from backend.app.profilage import ORDRE_JOUR, ORDRE_MOIS  # noqa: E402

# Point de départ d'un classeur Windows : openpyxl le lit dans le fichier.
BASE_1900 = datetime(1899, 12, 30)
BASE_1904 = datetime(1904, 1, 1)

VALEURS = [
    datetime(2026, 3, 1),  # vraie date
    "31/12/2026",  # date écrite, sans ambiguïté
    "03/04/2026",  # date écrite, ambiguë
    46093,  # numéro de série (12/03/2026)
    "pas une date",
]


class TestReponsesDonnees(unittest.TestCase):
    """Décision 45 : une réponse donnée retire sa question et son ambiguïté."""

    def test_sans_reponse_les_deux_questions(self) -> None:
        faits = analyser_colonne(VALEURS, BASE_1900)
        self.assertEqual([q["type"] for q in faits["questions"]], ["jour_mois", "series"])
        self.assertEqual(faits["ambigues"], 1)

    def test_reponse_jour_mois_leve_l_ambiguite(self) -> None:
        faits = analyser_colonne(VALEURS, BASE_1900, reponses={"jour_mois": ORDRE_MOIS})
        self.assertEqual(faits["ambigues"], 0)
        self.assertEqual([q["type"] for q in faits["questions"]], ["series"])

    def test_reponse_series_retire_sa_question(self) -> None:
        faits = analyser_colonne(VALEURS, BASE_1900, reponses={"series": True})
        self.assertEqual([q["type"] for q in faits["questions"]], ["jour_mois"])
        self.assertEqual(faits["ambigues"], 1)


class TestLireSerie(unittest.TestCase):
    def test_numero_de_serie_ordinaire(self) -> None:
        # 46 093 jours après le 30/12/1899 : le 12 mars 2026, calculé sans openpyxl.
        self.assertEqual(lire_serie(46093, BASE_1900), date(2026, 3, 12))
        self.assertEqual(
            lire_serie(46093, BASE_1900), (BASE_1900 + timedelta(days=46093)).date()
        )

    def test_le_29_fevrier_1900_est_celui_d_excel(self) -> None:
        # Excel croit que 1900 est bissextile : le numéro 60 vaut le 28 février,
        # et tout le reste de la série décale d'un jour. On suit Excel.
        self.assertEqual(lire_serie(1, BASE_1900), date(1900, 1, 1))
        self.assertEqual(lire_serie(60, BASE_1900), date(1900, 2, 28))

    def test_point_de_depart_1904(self) -> None:
        self.assertEqual(lire_serie(1, BASE_1904), date(1904, 1, 2))

    def test_heure_perdue_et_bornees(self) -> None:
        self.assertEqual(lire_serie(46093.5, BASE_1900), date(2026, 3, 12))
        for valeur in (0, -1, 2958466, "46093", None, True, 3.5e9):
            self.assertIsNone(lire_serie(valeur, BASE_1900), valeur)


class TestAnalyserColonne(unittest.TestCase):
    def test_faits_comptes(self) -> None:
        faits = analyser_colonne(VALEURS, BASE_1900, "Date", premiere_ligne=2)
        self.assertEqual(faits["intitule"], "Date")
        self.assertEqual(faits["nb_lignes"], 5)
        self.assertEqual(faits["dates_reelles"], 1)
        self.assertEqual(faits["dates_texte"], 2)
        self.assertEqual(faits["ambigues"], 1)
        self.assertEqual(faits["series"], 1)
        self.assertEqual(faits["non_lues"], 1)
        self.assertEqual(faits["questions"][0]["type"], "jour_mois")
        self.assertEqual(faits["questions"][1]["type"], "series")

    def test_question_jour_mois_montre_les_deux_lectures(self) -> None:
        question = analyser_colonne(VALEURS, BASE_1900)["questions"][0]
        self.assertEqual(question["choix"], [ORDRE_JOUR, ORDRE_MOIS])
        self.assertEqual(question["nb"], 1)
        self.assertEqual(
            question["exemples"],
            [
                {
                    "ligne": 3,
                    "valeur": "03/04/2026",
                    ORDRE_JOUR: "03/04/2026",
                    ORDRE_MOIS: "04/03/2026",
                }
            ],
        )

    def test_question_series_donne_la_date_lue(self) -> None:
        question = analyser_colonne(VALEURS, BASE_1900)["questions"][1]
        self.assertEqual(question["exemples"][0]["valeur"], "46093")
        self.assertEqual(question["exemples"][0]["date"], "12/03/2026")

    def test_aucune_question_sans_date_dans_la_colonne(self) -> None:
        faits = analyser_colonne([46093, 46096], BASE_1900)
        self.assertEqual(faits["questions"], [])
        self.assertTrue(
            any("rien n'est proposé" in alerte for alerte in faits["alertes"]),
            faits["alertes"],
        )

    def test_aucune_question_sans_ambiguite(self) -> None:
        faits = analyser_colonne([datetime(2026, 3, 1), "31/12/2026"], BASE_1900)
        self.assertEqual(faits["questions"], [])
        self.assertEqual(faits["alertes"], [])


class TestAppliquer(unittest.TestCase):
    def test_sans_reponse_seule_la_date_claire_est_convertie(self) -> None:
        resultat = appliquer(VALEURS, BASE_1900, {})
        self.assertEqual(resultat["nb_converties"], 1)
        self.assertEqual(resultat["conversions"][0]["avant"], "31/12/2026")
        # Sans question posée, la règle ne nomme aucun ordre.
        self.assertEqual(
            resultat["conversions"][0]["regle"], "date écrite, sans ambiguïté"
        )
        raisons = [reste["raison"] for reste in resultat["restantes"]]
        self.assertEqual(len(raisons), 3)
        self.assertTrue(any("jour/mois" in raison for raison in raisons), raisons)
        self.assertTrue(any("série" in raison for raison in raisons), raisons)
        self.assertTrue(any("non lue" in raison for raison in raisons), raisons)

    def test_reponses_completes_convertissent_tout_le_lisible(self) -> None:
        resultat = appliquer(
            VALEURS, BASE_1900, {"jour_mois": ORDRE_JOUR, "series": True}
        )
        # Trois conversions : deux dates écrites et le numéro de série. La date
        # déjà vraie n'est pas une conversion, elle est déjà une date.
        self.assertEqual(resultat["nb_converties"], 3)
        obtenu = {c["avant"]: c["apres"] for c in resultat["conversions"]}
        self.assertEqual(obtenu["03/04/2026"], "03/04/2026")
        self.assertEqual(obtenu["46093"], "12/03/2026")
        self.assertEqual(obtenu["31/12/2026"], "31/12/2026")
        self.assertEqual(resultat["restantes"][0]["valeur"], "pas une date")

    def test_mois_d_abord_change_la_lecture(self) -> None:
        resultat = appliquer(VALEURS, BASE_1900, {"jour_mois": ORDRE_MOIS})
        obtenu = {c["avant"]: c["apres"] for c in resultat["conversions"]}
        self.assertEqual(obtenu["03/04/2026"], "04/03/2026")
        # 31/12 n'a pas de mois 31 : la valeur est nommée, pas corrigée.
        self.assertNotIn("31/12/2026", obtenu)
        self.assertTrue(
            any(
                reste["valeur"] == "31/12/2026" and "non lue" in reste["raison"]
                for reste in resultat["restantes"]
            ),
            resultat["restantes"],
        )

    def test_ordre_inconnu_refuse(self) -> None:
        with self.assertRaises(FichierRefuse) as contexte:
            appliquer(VALEURS, BASE_1900, {"jour_mois": "JJ/MM"})
        self.assertEqual(contexte.exception.code, "reponse")
        self.assertIn("jj/mm ou mm/jj", str(contexte.exception))

    def test_reponse_series_non_booleenne_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as contexte:
            appliquer(VALEURS, BASE_1900, {"series": "oui"})
        self.assertEqual(contexte.exception.code, "reponse")

    def test_serie_refusee_laisse_le_nombre(self) -> None:
        resultat = appliquer(VALEURS, BASE_1900, {"series": False})
        self.assertNotIn("46093", [c["avant"] for c in resultat["conversions"]])
        self.assertTrue(
            any(
                reste["valeur"] == "46093" and "série" in reste["raison"]
                for reste in resultat["restantes"]
            ),
            resultat["restantes"],
        )


class TestFichier(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self._tmp.name)
        classeur = openpyxl.Workbook()
        onglet = classeur.active
        onglet.title = "Ventes"
        onglet.append(["Date", "Facture"])
        onglet.append([datetime(2026, 3, 1), "F1"])
        onglet.append(["03/04/2026", "F2"])
        onglet.append([46093, "F3"])
        onglet.append(["pas une date", "F4"])
        classeur.save(self.dossier / "dates.xlsx")
        classeur.close()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_faits_d_une_colonne_du_classeur(self) -> None:
        faits = analyser_fichier(
            "dates.xlsx", "Ventes", "A", dossier=self.dossier
        )
        self.assertEqual(faits["colonne"], "A")
        self.assertEqual(faits["intitule"], "Date")
        self.assertEqual(faits["premiere_ligne"], 2)
        self.assertEqual(faits["series"], 1)
        self.assertEqual(faits["ambigues"], 1)

    def test_reponses_appliquees_au_fichier(self) -> None:
        resultat = appliquer_fichier(
            "dates.xlsx",
            "Ventes",
            "A",
            {"jour_mois": ORDRE_JOUR, "series": True},
            dossier=self.dossier,
        )
        # Une date écrite et un numéro de série ; la vraie date reste une date.
        self.assertEqual(resultat["nb_converties"], 2)
        self.assertEqual(resultat["reponses"]["jour_mois"], ORDRE_JOUR)

    def test_colonne_hors_zone_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as contexte:
            analyser_fichier("dates.xlsx", "Ventes", "Z", dossier=self.dossier)
        self.assertEqual(contexte.exception.code, "colonne")
        self.assertIn("sort de la zone utile", str(contexte.exception))

    def test_colonne_invalide_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as contexte:
            analyser_fichier("dates.xlsx", "Ventes", "1", dossier=self.dossier)
        self.assertEqual(contexte.exception.code, "colonne")


if __name__ == "__main__":
    unittest.main()
