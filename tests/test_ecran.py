#!/usr/bin/env python3
"""Tests de l'écran E2 — `backend/app/ecran.py` (tâche T1.6).

Chaque cas fabrique ses classeurs dans un dossier temporaire : aucun test ne
dépend du corpus réel.

    .venv/Scripts/python -m unittest discover -s tests -p "test_ecran.py" -v

Ce qui est vérifié : la liste des classeurs sans aucun chemin de la machine ;
un format non lu nommé et non compté ; les feuilles d'un classeur ; un refus
nommé ; un nom qui sort du dossier refusé ; la détection proposée avec son
aperçu ; un aperçu borné à douze lignes et douze colonnes, valeur pour valeur ;
la correction de zone appliquée telle quelle, sans score d'en-tête ; et chaque
correction refusée, avec la limite réelle dans la phrase.

Ce qui n'est pas vérifié ici : l'affichage lui-même (la page
`frontend/app/zone/page.tsx` n'a pas de test dans le projet), ni la détection
de zone, testée par `tests/test_detection.py`.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.ecran import (  # noqa: E402
    etat_feuille,
    feuilles_de,
    lister_classeurs,
    valider_zone,
)
from backend.app.importation import FichierRefuse  # noqa: E402

CONTENU = [
    ["Rapport 2026"],
    [],
    ["Date", "Client", "Montant"],
    ["01/01/2026", "A", 10.0],
    ["02/01/2026", "B", 20.0],
    ["03/01/2026", "C", 30.0],
    ["TOTAL", None, 60.0],
]

CORRECTION = {
    "entete_ligne": 3,
    "premiere_ligne": 4,
    "derniere_ligne": 6,
    "premiere_colonne": 1,
    "derniere_colonne": 3,
}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def fabriquer(self, nom: str = "budget.xlsx", contenu=CONTENU) -> Path:
        classeur = openpyxl.Workbook()
        onglet = classeur.active
        onglet.title = "Ventes"
        for ligne in contenu:
            onglet.append(ligne)
        chemin = self.dossier / nom
        classeur.save(chemin)
        classeur.close()
        return chemin

    def classeur_large(self) -> Path:
        """Vingt lignes et quinze colonnes remplies : plus que l'aperçu."""
        classeur = openpyxl.Workbook()
        onglet = classeur.active
        onglet.title = "Large"
        onglet.append([f"C{j}" for j in range(1, 16)])
        for i in range(1, 20):
            onglet.append([f"L{i}C{j}" for j in range(1, 16)])
        chemin = self.dossier / "large.xlsx"
        classeur.save(chemin)
        classeur.close()
        return chemin


class TestClasseurs(Base):
    def test_liste_par_nom_sans_chemin(self) -> None:
        self.fabriquer()
        reponse = lister_classeurs(self.dossier)
        self.assertEqual([c["nom"] for c in reponse["classeurs"]], ["budget.xlsx"])
        self.assertGreater(reponse["classeurs"][0]["taille_octets"], 0)
        self.assertNotIn(str(self.dossier), json.dumps(reponse))

    def test_format_non_lu_nomme_et_non_compte(self) -> None:
        self.fabriquer()
        (self.dossier / "ancien.xls").write_bytes(b"pas un xlsx")
        (self.dossier / "~$budget.xlsx").write_bytes(b"verrou")
        reponse = lister_classeurs(self.dossier)
        self.assertEqual([c["nom"] for c in reponse["classeurs"]], ["budget.xlsx"])
        self.assertTrue(
            any("ancien.xls" in alerte for alerte in reponse["alertes"]),
            reponse["alertes"],
        )
        self.assertFalse(
            any("~$budget.xlsx" in alerte for alerte in reponse["alertes"]),
            reponse["alertes"],
        )

    def test_fiche_texte_reste_tue(self) -> None:
        # Un `.md` n'est pas un classeur raté : le nommer noierait les vraies
        # alertes sous six lignes de documentation.
        self.fabriquer()
        (self.dossier / "budget.md").write_text("fiche", encoding="utf-8")
        reponse = lister_classeurs(self.dossier)
        self.assertEqual(reponse["alertes"], [])

    def test_dossier_sans_classeur(self) -> None:
        reponse = lister_classeurs(self.dossier)
        self.assertEqual(reponse["classeurs"], [])
        self.assertIn("aucun classeur .xlsx", reponse["alertes"][0])


class TestFeuilles(Base):
    def test_feuilles_listees(self) -> None:
        self.fabriquer()
        reponse = feuilles_de("budget.xlsx", self.dossier)
        self.assertEqual(reponse["fichier"], "budget.xlsx")
        self.assertEqual([f["nom"] for f in reponse["feuilles"]], ["Ventes"])
        feuille = reponse["feuilles"][0]
        self.assertEqual((feuille["lignes"], feuille["colonnes"]), (7, 3))
        self.assertEqual(feuille["zone"], "A1:C7")

    def test_classeur_illisible_refuse(self) -> None:
        (self.dossier / "mauvais.xlsx").write_bytes(b"pas un classeur")
        with self.assertRaises(FichierRefuse) as contexte:
            feuilles_de("mauvais.xlsx", self.dossier)
        self.assertEqual(contexte.exception.code, "corrompu")
        self.assertIn("mauvais.xlsx", str(contexte.exception))
        self.assertNotIn(str(self.dossier), str(contexte.exception))

    def test_nom_hors_dossier_refuse(self) -> None:
        with self.assertRaises(FichierRefuse) as contexte:
            feuilles_de("../budget.xlsx", self.dossier)
        self.assertEqual(contexte.exception.code, "absent")


class TestEtatFeuille(Base):
    def test_detection_propose_zone_et_apercu(self) -> None:
        self.fabriquer()
        etat = etat_feuille("budget.xlsx", "Ventes", dossier=self.dossier)
        self.assertEqual(etat["origine"], "détection")
        self.assertEqual(etat["reference_utilisee"], "A1:C7")
        self.assertEqual(etat["apercu"]["premiere_ligne"], 1)
        self.assertEqual(len(etat["apercu"]["lignes"]), 7)
        self.assertEqual(etat["apercu"]["colonnes"], ["A", "B", "C"])
        self.assertIsInstance(etat["alertes"], list)

    def test_apercu_fidele_au_classeur(self) -> None:
        self.fabriquer()
        etat = etat_feuille("budget.xlsx", "Ventes", dossier=self.dossier)
        ligne_entete = next(
            ligne for ligne in etat["apercu"]["lignes"] if ligne["numero"] == 3
        )
        self.assertEqual(ligne_entete["cellules"], ["Date", "Client", "Montant"])
        ligne_total = next(
            ligne for ligne in etat["apercu"]["lignes"] if ligne["numero"] == 7
        )
        self.assertEqual(ligne_total["cellules"], ["TOTAL", "", "60"])

    def test_apercu_borne_a_douze_lignes_et_douze_colonnes(self) -> None:
        self.classeur_large()
        etat = etat_feuille("large.xlsx", "Large", dossier=self.dossier)
        self.assertEqual(len(etat["apercu"]["lignes"]), 12)
        self.assertEqual(len(etat["apercu"]["colonnes"]), 12)
        self.assertEqual(etat["apercu"]["lignes"][0]["cellules"][0], "C1")

    def test_feuille_absente_refusee(self) -> None:
        self.fabriquer()
        with self.assertRaises(FichierRefuse) as contexte:
            etat_feuille("budget.xlsx", "Inconnue", dossier=self.dossier)
        self.assertEqual(contexte.exception.code, "feuille")
        self.assertIn("Ventes", str(contexte.exception))


class TestCorrection(Base):
    def test_zone_corrigee_s_applique(self) -> None:
        self.fabriquer()
        etat = etat_feuille(
            "budget.xlsx", "Ventes", correction=CORRECTION, dossier=self.dossier
        )
        self.assertEqual(etat["origine"], "vous")
        self.assertEqual(etat["reference_utilisee"], "A3:C6")
        self.assertEqual(etat["donnees"]["derniere_ligne"], 6)
        self.assertEqual(etat["donnees"]["nb_retenues"], 3)
        self.assertIn(
            "en-tête fixé par vous : aucune détection d'en-tête n'a été faite",
            etat["alertes"],
        )

    def test_en_tete_impose_sans_score(self) -> None:
        self.fabriquer()
        etat = etat_feuille(
            "budget.xlsx", "Ventes", correction=CORRECTION, dossier=self.dossier
        )
        self.assertEqual(etat["entete"]["ligne"], 3)
        self.assertIsNone(etat["entete"]["score"])
        self.assertEqual(etat["entete"]["titres"], ["Date", "Client", "Montant"])

    def test_corrections_refusees_avec_la_limite(self) -> None:
        valeurs = {
            "min_ligne": 1,
            "max_ligne": 7,
            "min_colonne": 1,
            "max_colonne": 3,
        }
        cas = [
            ({"entete_ligne": 5}, "doit précéder la première ligne de données"),
            ({"derniere_ligne": 3}, "doit suivre la première ligne de données"),
            ({"derniere_ligne": 9}, "dépasse la dernière ligne de valeurs (7)"),
            ({"entete_ligne": 12}, "sort des valeurs"),
            ({"premiere_colonne": 0}, "doit valoir 1 ou plus"),
            ({"derniere_colonne": 5}, "dépasse la dernière colonne de valeurs (C)"),
            ({"premiere_colonne": 3, "derniere_colonne": 2}, "doit précéder la"),
        ]
        for changement, attendu in cas:
            correction = {**CORRECTION, **changement}
            with self.subTest(changement=changement):
                with self.assertRaises(FichierRefuse) as contexte:
                    valider_zone(correction, valeurs, "budget.xlsx")
                self.assertEqual(contexte.exception.code, "zone")
                self.assertIn(attendu, str(contexte.exception))

    def test_champ_non_entier_refuse(self) -> None:
        valeurs = {"min_ligne": 1, "max_ligne": 7, "min_colonne": 1, "max_colonne": 3}
        with self.assertRaises(FichierRefuse) as contexte:
            valider_zone({**CORRECTION, "derniere_ligne": "6"}, valeurs, "budget.xlsx")
        self.assertIn("doit être un nombre entier", str(contexte.exception))


if __name__ == "__main__":
    unittest.main()
