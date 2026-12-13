#!/usr/bin/env python3
"""Tests du profilage de colonne — tâche T1.2.

Aucun classeur, aucun corpus : les valeurs sont écrites dans le test. Les
attendus sont donc lisibles et ne dépendent d'aucun fichier de la machine.

    .venv/Scripts/python -m unittest discover -s tests -p "test_profilage.py" -v

Ce qui est vérifié : le type retenu (entier, décimal, date, texte, booléen,
mixte, vide), la complétude, la cardinalité, la valeur la plus fréquente, et
les valeurs fautives avec leur numéro de ligne — nombres écrits en texte,
textes dans une colonne numérique, dates écrites en texte, dates ambiguës.
Ce qui n'est pas vérifié ici : le profil d'une vraie colonne d'un vrai
classeur, qui se lit en phase 1 sur le corpus.
"""

from __future__ import annotations

import sys
import unittest
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.profilage import (  # noqa: E402
    ORDRE_MOIS,
    date_ecrite,
    nombre_ecrit,
    profiler_colonne,
)


class TestOrdreDonne(unittest.TestCase):
    """Décision 45 : une règle de lecture connue retire l'alerte d'ambiguïté."""

    def test_ordre_donne_supprime_l_alerte_d_ambiguite(self) -> None:
        valeurs = ["03/04/2026", "05/04/2026", "15/04/2026"]
        sans = profiler_colonne(valeurs, "Date")
        self.assertTrue(any("ambigu" in a for a in sans["alertes"]), sans["alertes"])
        avec = profiler_colonne(valeurs, "Date", ordre=ORDRE_MOIS)
        self.assertFalse(any("ambigu" in a for a in avec["alertes"]), avec["alertes"])
        # Les dates écrites restent des fautes de forme : la règle les lit, elle
        # ne les rend pas natives.
        self.assertEqual(avec["fautives_total"], sans["fautives_total"])
        self.assertTrue(avec["fautives_total"] > 0)


class TestLectureDesValeurs(unittest.TestCase):
    def test_nombres_ecrits_en_texte(self) -> None:
        self.assertEqual(nombre_ecrit("1 200,50"), 1200.5)
        self.assertEqual(nombre_ecrit("1\u00a0200,50"), 1200.5)
        self.assertEqual(nombre_ecrit("3,5"), 3.5)
        self.assertEqual(nombre_ecrit("(12,5)"), -12.5)
        self.assertEqual(nombre_ecrit("15 %"), 15.0)
        self.assertIsNone(nombre_ecrit("n/a"))
        self.assertIsNone(nombre_ecrit("douze"))
        self.assertIsNone(nombre_ecrit(12))

    def test_dates_ecrites_en_texte(self) -> None:
        self.assertEqual(date_ecrite("31/12/2026"), (date(2026, 12, 31), False))
        self.assertEqual(date_ecrite("2026-12-31"), (date(2026, 12, 31), False))
        self.assertEqual(date_ecrite("3 avril 2026"), (date(2026, 4, 3), False))
        self.assertEqual(date_ecrite("03/04/2026"), (date(2026, 4, 3), True))
        self.assertIsNone(date_ecrite("32/13/2026"))
        self.assertIsNone(date_ecrite("pas une date"))

    def test_date_lue_mois_d_abord(self) -> None:
        # Réponse « mois/jour » (tâche T1.7) : la cellule ne change pas, seule
        # sa lecture change. 31/12 n'a pas de mois 31 : illisible ainsi.
        self.assertEqual(
            date_ecrite("03/04/2026", ORDRE_MOIS), (date(2026, 3, 4), True)
        )
        self.assertIsNone(date_ecrite("31/12/2026", ORDRE_MOIS))


class TestTypeEtCompletude(unittest.TestCase):
    def test_colonne_de_decimaux(self) -> None:
        profil = profiler_colonne([10.5, 20.0, 30.25], intitule="Montant")
        self.assertEqual(profil["type"], "décimal")
        self.assertEqual(profil["nb_remplies"], 3)
        self.assertEqual(profil["nb_vides"], 0)
        self.assertEqual(profil["completude"], 1.0)
        self.assertEqual(profil["cardinalite"], 3)
        self.assertEqual(profil["valeurs_fautives"], [])
        self.assertEqual(profil["alertes"], [])

    def test_entiers_et_decimaux_ne_font_pas_une_colonne_mixte(self) -> None:
        profil = profiler_colonne([1, 2.5, 3])
        self.assertEqual(profil["type"], "décimal")
        self.assertEqual(profil["valeurs_fautives"], [])

    def test_entiers_seuls(self) -> None:
        profil = profiler_colonne([1, 2, 3])
        self.assertEqual(profil["type"], "entier")

    def test_completude_avec_trous(self) -> None:
        profil = profiler_colonne([10.0, None, 30.0, "", 50.0])
        self.assertEqual(profil["nb_vides"], 2)
        self.assertEqual(profil["nb_remplies"], 3)
        self.assertAlmostEqual(profil["completude"], 0.6)
        self.assertTrue(
            any("manquante" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )

    def test_colonne_entierement_vide(self) -> None:
        profil = profiler_colonne([None, None, None])
        self.assertEqual(profil["type"], "vide")
        self.assertEqual(profil["completude"], 0.0)
        self.assertEqual(profil["cardinalite"], 0)
        self.assertIn("entièrement vide", profil["alertes"][0])

    def test_colonne_sans_ligne(self) -> None:
        profil = profiler_colonne([])
        self.assertEqual(profil["type"], "vide")
        self.assertIsNone(profil["completude"])

    def test_colonne_de_textes(self) -> None:
        profil = profiler_colonne(["PARIS", "LYON", "PARIS"])
        self.assertEqual(profil["type"], "texte")
        self.assertEqual(profil["cardinalite"], 2)
        self.assertEqual(profil["valeur_frequente"], {"valeur": "PARIS", "occurrences": 2})

    def test_colonne_de_dates(self) -> None:
        profil = profiler_colonne([date(2026, 1, 1), date(2026, 2, 1)])
        self.assertEqual(profil["type"], "date")
        self.assertEqual(profil["valeurs_fautives"], [])

    def test_colonne_booleenne(self) -> None:
        profil = profiler_colonne([True, False, True])
        self.assertEqual(profil["type"], "booléen")

    def test_colonne_mixte(self) -> None:
        profil = profiler_colonne(["A", 1.5, "B", 2.5])
        self.assertEqual(profil["type"], "mixte")
        self.assertTrue(
            any("types mélangés" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )
        self.assertEqual(profil["fautives_total"], 2)


class TestValeursFautives(unittest.TestCase):
    def test_nombres_ecrits_en_texte(self) -> None:
        profil = profiler_colonne(["1 200,50", "3,5", 4.0, "5,25"], premiere_ligne=2)
        self.assertEqual(profil["type"], "décimal")
        self.assertEqual(profil["fautives_total"], 3)
        lignes = [f["ligne"] for f in profil["valeurs_fautives"]]
        self.assertEqual(lignes, [2, 3, 5])
        self.assertTrue(
            all("texte" in f["raison"] for f in profil["valeurs_fautives"]),
            profil["valeurs_fautives"],
        )

    def test_texte_dans_une_colonne_numerique(self) -> None:
        profil = profiler_colonne([10.0, "n/a", 30.0, "erreur", 50.0], premiere_ligne=7)
        self.assertEqual(profil["type"], "décimal")
        raisons = {f["ligne"]: f["raison"] for f in profil["valeurs_fautives"]}
        # « n/a » est une absence écrite, pas une faute : seule « erreur » en est une.
        self.assertEqual(profil["fautives_total"], 1)
        self.assertEqual(raisons[10], "valeur non numérique dans une colonne numérique")

    def test_absence_ecrite_n_est_pas_une_faute(self) -> None:
        profil = profiler_colonne([10.0, "n/a", 30.0, "-", 50.0])
        self.assertEqual(profil["fautives_total"], 0)
        self.assertEqual(
            [a["valeur"] for a in profil["absences_ecrites"]], ["n/a", "-"]
        )
        self.assertTrue(
            any("absence" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )

    def test_date_ecrite_en_texte_dans_une_colonne_de_dates(self) -> None:
        profil = profiler_colonne(
            [date(2026, 1, 5), "06/01/2026", date(2026, 1, 7)], premiere_ligne=3
        )
        self.assertEqual(profil["type"], "date")
        self.assertEqual(profil["fautives_total"], 1)
        self.assertEqual(profil["valeurs_fautives"][0]["ligne"], 4)
        self.assertEqual(profil["valeurs_fautives"][0]["raison"], "date écrite en texte")

    def test_dates_ambigues_signalees(self) -> None:
        profil = profiler_colonne(["03/04/2026", "05/06/2026", "31/12/2026"])
        self.assertEqual(profil["type"], "date")
        self.assertTrue(
            any("ambigu" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )

    def test_nombre_dans_une_colonne_de_texte(self) -> None:
        profil = profiler_colonne(["PARIS", "LYON", 75, "NICE", "LILLE"])
        self.assertEqual(profil["type"], "texte")
        self.assertEqual(profil["fautives_total"], 1)
        self.assertEqual(profil["valeurs_fautives"][0]["ligne"], 3)
        self.assertIn("à examiner", profil["valeurs_fautives"][0]["raison"])

    def test_pourcentage_texte_signale(self) -> None:
        profil = profiler_colonne(["5%", "10%", "15%"])
        self.assertEqual(profil["type"], "décimal")
        self.assertTrue(
            any("pourcentage" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )


class TestCardinalite(unittest.TestCase):
    def test_un_seul_libelle_repete(self) -> None:
        profil = profiler_colonne(["PARIS", "PARIS", "PARIS"])
        self.assertEqual(profil["cardinalite"], 1)
        self.assertTrue(
            any("constante" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )

    def test_variantes_de_casse_et_espaces(self) -> None:
        profil = profiler_colonne(["Paris", "PARIS ", "paris"])
        self.assertEqual(profil["cardinalite"], 1)
        self.assertEqual(profil["valeur_frequente"]["occurrences"], 3)
        self.assertTrue(
            any("double" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )

    def test_repetition_legitime_sans_alerte(self) -> None:
        # Deux personnes au même salaire ne sont pas un doublon : aucune alerte.
        profil = profiler_colonne([1859.0, 1859.0, 3253.0, 3253.0, 1626.0])
        self.assertEqual(profil["type"], "décimal")
        self.assertEqual(profil["cardinalite"], 3)
        self.assertFalse(
            any("double" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )

    def test_colonne_quasi_vide(self) -> None:
        valeurs = [1.0] + [None] * 39
        profil = profiler_colonne(valeurs)
        self.assertTrue(
            any("quasi vide" in alerte for alerte in profil["alertes"]),
            profil["alertes"],
        )


class TestTypeImpose(unittest.TestCase):
    """Tâche T1.9 : le type choisi remplace le type majoritaire."""

    def test_type_impose_remplace_le_type_majoritaire(self) -> None:
        profil = profiler_colonne([1, 2, 3], type_impose="texte")
        self.assertEqual(profil["type"], "texte")
        self.assertEqual(profil["fautives_total"], 3)

    def test_type_impose_entier_signale_les_decimaux(self) -> None:
        profil = profiler_colonne([1, 2.5], type_impose="entier")
        self.assertEqual(profil["fautives_total"], 1)
        self.assertEqual(
            profil["valeurs_fautives"][0]["raison"],
            "décimal dans une colonne d'entiers",
        )

    def test_type_impose_inconnu_refuse(self) -> None:
        with self.assertRaises(ValueError):
            profiler_colonne([1], type_impose="pourcentage")


if __name__ == "__main__":
    unittest.main()
