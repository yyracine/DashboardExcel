#!/usr/bin/env python3
"""Tests de l'écran E3 — `backend/app/validation.py` (tâche T1.8).

Chaque cas fabrique son classeur dans un dossier temporaire : aucun test ne
dépend du corpus réel.

    .venv/Scripts/python -m unittest discover -s tests -p "test_validation.py" -v

Ce qui est vérifié : les colonnes de la zone avec leur lettre et leur intitulé ;
le type et le rôle proposés ; la complétude calculée sur les lignes de données ;
les lignes écartées nommées ; la question des dates et ses deux lectures ; la
confiance de chaque colonne ; l'aperçu borné avec la raison des valeurs
fautives ; l'absence de faits de dates sur une colonne de nombres ; le contrat
de dataset construit avec les choix de l'écran, et chaque refus qui le bloque ;
le profil recalculé pour un type choisi (tâche T1.9), avec les valeurs qui ne
passent pas ce type ; les règles bloquantes et leurs messages (tâche T1.10),
avec le refus de la validation qu'elles provoquent ; les lignes que vous
écartez (tâche T1.12), leur recalcul et leur refus ; une colonne sans valeur,
laissée hors du contrat et nommée (décision 47).

Ce qui n'est pas vérifié ici : l'affichage (la page
`frontend/app/colonnes/page.tsx` n'a pas de test dans le projet), la détection
de zone (`test_detection.py`), le profilage (`test_profilage.py`) ni les dates
(`test_dates.py`).
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.importation import FichierRefuse  # noqa: E402
from backend.app.validation import (  # noqa: E402
    colonnes_fichier,
    profil_type,
    valider_fichier,
    zone_demandee,
)

CONTENU = [
    ["Ventes 2026"],
    ["Date", "Client", "Montant"],
    ["03/04/2026", "A", 10.0],
    ["05/04/2026", "B", "20"],
    [],
    ["15/04/2026", "C", 30.0],
    ["TOTAL", None, 60.0],
]

ZONE = {
    "entete_ligne": 2,
    "premiere_ligne": 3,
    "derniere_ligne": 6,
    "premiere_colonne": 2,
    "derniere_colonne": 3,
}


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self._tmp.name)
        self.fabriquer()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def fabriquer(self, contenu=CONTENU, nom: str = "budget.xlsx") -> Path:
        classeur = openpyxl.Workbook()
        onglet = classeur.active
        onglet.title = "Ventes"
        for ligne in contenu:
            onglet.append(ligne)
        chemin = self.dossier / nom
        classeur.save(chemin)
        classeur.close()
        return chemin

    def table(self, **options) -> dict:
        return colonnes_fichier(
            "budget.xlsx", "Ventes", dossier=self.dossier, **options
        )

    def colonne(self, table: dict, lettre: str) -> dict:
        return next(c for c in table["colonnes"] if c["lettre"] == lettre)


class TestColonnes(Base):
    def test_colonnes_et_intitules(self) -> None:
        table = self.table()
        self.assertEqual(
            [c["lettre"] for c in table["colonnes"]], ["A", "B", "C"]
        )
        self.assertEqual(
            [c["intitule"] for c in table["colonnes"]],
            ["Date", "Client", "Montant"],
        )
        self.assertEqual(table["zone"], "A1:C7")
        self.assertEqual(table["nb_lignes"], 3)
        self.assertEqual(table["entete_ligne"], 2)

    def test_types_et_roles_proposes(self) -> None:
        table = self.table()
        self.assertEqual(
            [(c["type"], c["role"]) for c in table["colonnes"]],
            [("date", "date"), ("texte", "dimension"), ("décimal", "mesure")],
        )

    def test_completude_sur_les_lignes_de_donnees(self) -> None:
        table = self.table()
        colonne = self.colonne(table, "B")
        self.assertEqual(colonne["nb_lignes"], 3)
        self.assertEqual(colonne["remplies"], 3)
        self.assertEqual(colonne["completude"], 1.0)

    def test_lignes_ecartees_nommees(self) -> None:
        table = self.table()
        self.assertEqual(
            table["lignes_exclues"],
            [
                {"ligne": 5, "raison": "ligne vide"},
                {"ligne": 7, "raison": "ligne de total « TOTAL »"},
            ],
        )

    def test_confiance_des_colonnes(self) -> None:
        table = self.table()
        self.assertEqual(self.colonne(table, "B")["confiance"], "fiable")
        self.assertEqual(self.colonne(table, "C")["confiance"], "à vérifier")

    def test_nombre_ecrit_en_texte_verifie_la_colonne(self) -> None:
        colonne = self.colonne(self.table(), "C")
        self.assertEqual(colonne["fautives_total"], 1)
        valeur = next(v for v in colonne["valeurs"] if v["ligne"] == 4)
        self.assertEqual(valeur["valeur"], "20")
        self.assertEqual(
            valeur["raison"], "nombre écrit en texte : même contenu, autre format"
        )
        self.assertTrue(
            any("valeur(s) fautive(s)" in alerte for alerte in colonne["alertes"]),
            colonne["alertes"],
        )

    def test_question_des_dates_avec_les_deux_lectures(self) -> None:
        colonne = self.colonne(self.table(), "A")
        self.assertEqual(colonne["confiance"], "ambigu")
        self.assertEqual(colonne["dates"]["dates_texte"], 3)
        self.assertEqual(colonne["dates"]["ambigues"], 2)
        question = colonne["dates"]["questions"][0]
        self.assertEqual(question["type"], "jour_mois")
        self.assertEqual(question["nb"], 2)
        self.assertEqual(
            question["exemples"][0],
            {
                "ligne": 3,
                "valeur": "03/04/2026",
                "jj/mm": "03/04/2026",
                "mm/jj": "04/03/2026",
            },
        )

    def test_pas_de_faits_de_dates_sur_une_colonne_de_nombres(self) -> None:
        # Les montants 10, 20 et 30 sont des numéros de série possibles : la
        # colonne ne porte aucune date, donc rien n'est proposé (décision 36).
        colonne = self.colonne(self.table(), "C")
        self.assertIsNone(colonne["dates"])

    def test_question_des_series(self) -> None:
        self.fabriquer(
            [
                ["Quand", "Libellé"],
                [datetime(2026, 1, 5), "a"],
                [46093, "b"],
                [46096, "c"],
            ],
            nom="series.xlsx",
        )
        table = colonnes_fichier("series.xlsx", "Ventes", dossier=self.dossier)
        colonne = table["colonnes"][0]
        self.assertEqual(colonne["dates"]["dates_reelles"], 1)
        self.assertEqual(colonne["dates"]["series"], 2)
        question = colonne["dates"]["questions"][0]
        self.assertEqual(question["type"], "series")
        self.assertEqual(
            question["exemples"][0],
            {"ligne": 3, "valeur": "46093", "date": "12/03/2026"},
        )

    def test_colonne_sans_intitule_garde_sa_lettre(self) -> None:
        self.fabriquer(
            [[None, "Client", "Montant"], ["N1", "A", 10.0], ["N2", "B", 20.0]],
            nom="sans-titre.xlsx",
        )
        table = colonnes_fichier(
            "sans-titre.xlsx", "Ventes", dossier=self.dossier
        )
        colonne = table["colonnes"][0]
        self.assertEqual(colonne["intitule"], "")
        self.assertEqual(colonne["nom"], "A")
        self.assertEqual(colonne["confiance"], "à vérifier")
        self.assertIn(
            "colonne sans intitulé dans le fichier : nommée « A »",
            colonne["alertes"],
        )

        resultat = valider_fichier(
            "sans-titre.xlsx", "Ventes", dossier=self.dossier
        )
        self.assertTrue(resultat["valide"], resultat["problemes"])
        self.assertEqual(resultat["contrat"]["colonnes"][0]["intitule"], "A")

    def test_apercu_borne_et_raison_sur_la_vraie_ligne(self) -> None:
        lignes = [["Nom", "Libellé"]]
        for numero in range(2, 27):
            if numero == 5:
                lignes.append([])
            elif numero == 20:
                lignes.append([999, "x"])
            else:
                lignes.append([f"N{numero}", "x"])
        self.fabriquer(lignes, nom="long.xlsx")
        table = colonnes_fichier("long.xlsx", "Ventes", dossier=self.dossier)
        colonne = table["colonnes"][0]
        self.assertEqual(colonne["valeurs_totales"], 24)
        self.assertEqual(len(colonne["valeurs"]), 20)
        self.assertEqual(
            colonne["valeurs"][0], {"ligne": 2, "valeur": "N2", "raison": None}
        )
        valeur = next(v for v in colonne["valeurs"] if v["ligne"] == 20)
        self.assertEqual(
            valeur["raison"], "nombre dans une colonne de texte : à examiner"
        )


class TestApercu(Base):
    def test_raison_au_dela_des_dix_exemples(self) -> None:
        # Le profil borne ses exemples à dix ; l'écran affiche vingt valeurs,
        # donc chacune doit porter sa raison, même la douzième faute.
        lignes = [["Montant", "Libellé"]]
        for numero in range(2, 14):
            lignes.append(["1 234,56", "x"])
        self.fabriquer(lignes, nom="fautes.xlsx")
        table = colonnes_fichier("fautes.xlsx", "Ventes", dossier=self.dossier)
        colonne = table["colonnes"][0]
        self.assertEqual(colonne["fautives_total"], 12)
        self.assertEqual(colonne["valeurs"][-1]["ligne"], 13)
        self.assertEqual(
            colonne["valeurs"][-1]["raison"],
            "nombre écrit en texte : même contenu, autre format",
        )


class TestAbsences(Base):
    def test_raison_des_absences_au_dela_des_dix_exemples(self) -> None:
        # Le profil borne ses exemples à dix ; l'aperçu affiche jusqu'à vingt
        # valeurs, donc chaque absence écrite doit porter sa raison.
        lignes = [["État", "Libellé"]]
        for _ in range(12):
            lignes.append(["n/a", "x"])
        self.fabriquer(lignes, nom="absences.xlsx")
        table = colonnes_fichier("absences.xlsx", "Ventes", dossier=self.dossier)
        colonne = table["colonnes"][0]
        self.assertEqual(len(colonne["valeurs"]), 12)
        self.assertEqual(
            {valeur["raison"] for valeur in colonne["valeurs"]},
            {"absence écrite"},
        )


class TestValidation(Base):
    def test_valider_produit_le_contrat(self) -> None:
        resultat = valider_fichier("budget.xlsx", "Ventes", dossier=self.dossier)
        self.assertTrue(resultat["valide"], resultat["problemes"])
        contrat = resultat["contrat"]
        self.assertEqual(
            contrat["source"],
            {"fichier": "budget.xlsx", "feuille": "Ventes", "zone": "A1:C7"},
        )
        self.assertEqual(contrat["lignes_exclues"], [5, 7])
        self.assertEqual(
            [
                (c["nom"], c["intitule"], c["type"], c["role"], c["confiance"])
                for c in contrat["colonnes"]
            ],
            [
                ("Date", "Date", "date", "date", "ambigu"),
                ("Client", "Client", "texte", "dimension", "fiable"),
                ("Montant", "Montant", "décimal", "mesure", "à vérifier"),
            ],
        )

    def test_changement_de_type_et_de_role(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[
                {
                    "lettre": "C",
                    "intitule": "Montant TTC",
                    "type": "texte",
                    "role": "dimension",
                }
            ],
            dossier=self.dossier,
        )
        self.assertTrue(resultat["valide"], resultat["problemes"])
        colonne = next(
            c for c in resultat["contrat"]["colonnes"] if c["nom"] == "Montant"
        )
        self.assertEqual(colonne["intitule"], "Montant TTC")
        self.assertEqual((colonne["type"], colonne["role"]), ("texte", "dimension"))

    def test_lettre_inconnue_refusee(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[{"lettre": "Z", "type": "texte"}],
            dossier=self.dossier,
        )
        self.assertFalse(resultat["valide"])
        self.assertIsNone(resultat["contrat"])
        self.assertEqual(resultat["problemes"], ["colonne Z : absente du fichier"])

    def test_lettre_donnee_deux_fois(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[{"lettre": "A"}, {"lettre": "A"}],
            dossier=self.dossier,
        )
        self.assertFalse(resultat["valide"])
        self.assertEqual(resultat["problemes"], ["colonne A : donnée deux fois"])

    def test_type_inconnu_refuse(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[{"lettre": "C", "type": "catégorie"}],
            dossier=self.dossier,
        )
        self.assertFalse(resultat["valide"])
        self.assertTrue(
            any("n'est pas un type connu" in p for p in resultat["problemes"]),
            resultat["problemes"],
        )

    def test_intitule_duplique_refuse(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[{"lettre": "B", "intitule": "Date"}],
            dossier=self.dossier,
        )
        self.assertFalse(resultat["valide"])
        self.assertTrue(
            any("répète l'intitulé de" in p for p in resultat["problemes"]),
            resultat["problemes"],
        )

    def test_renommer_debloque_deux_en_tetes_identiques(self) -> None:
        # Un fichier peut porter deux fois le même en-tête. Sans renommage, le
        # contrat refuse deux intitulés identiques ; renommer l'un débloque.
        self.fabriquer(
            [["Montant", "MONTANT"], [10, 20], [11, 21]],
            nom="doublon.xlsx",
        )
        refuse = valider_fichier("doublon.xlsx", "Ventes", dossier=self.dossier)
        self.assertFalse(refuse["valide"])
        self.assertTrue(
            any("répète l'intitulé de" in p for p in refuse["problemes"]),
            refuse["problemes"],
        )

        tableau = colonnes_fichier("doublon.xlsx", "Ventes", dossier=self.dossier)
        self.assertEqual(
            [c["nom"] for c in tableau["colonnes"]], ["Montant", "MONTANT"]
        )

        accepte = valider_fichier(
            "doublon.xlsx",
            "Ventes",
            colonnes=[{"lettre": "B", "intitule": "Montant HT"}],
            dossier=self.dossier,
        )
        self.assertTrue(accepte["valide"], accepte["problemes"])
        self.assertEqual(
            [(c["nom"], c["intitule"]) for c in accepte["contrat"]["colonnes"]],
            [("Montant", "Montant"), ("MONTANT", "Montant HT")],
        )

    def test_zone_corrigee_change_les_lettres(self) -> None:
        table = self.table(zone=ZONE)
        self.assertEqual(table["zone"], "B2:C6")
        self.assertEqual([c["lettre"] for c in table["colonnes"]], ["B", "C"])
        self.assertEqual(
            table["lignes_exclues"], [{"ligne": 5, "raison": "ligne vide"}]
        )
        self.assertEqual(table["origine"], "vous")


class TestLignesExclues(Base):
    """Tâche T1.12 : les lignes que vous écartez.

    Le classeur de `Base` a un en-tête en ligne 2, des données aux lignes 3 à
    6, une ligne vide (5) et un total (7) écartés par la détection : trois
    lignes de données, dont la ligne 4 qui porte un nombre écrit en texte.
    """

    def test_ligne_exclue_quitte_le_profil(self) -> None:
        avant = self.colonne(self.table(), "C")
        self.assertEqual((avant["nb_lignes"], avant["fautives_total"]), (3, 1))

        table = self.table(exclues=[4])
        apres = self.colonne(table, "C")
        self.assertEqual((apres["nb_lignes"], apres["fautives_total"]), (2, 0))
        self.assertEqual(table["nb_lignes"], 2)
        self.assertEqual(
            table["lignes_exclues"],
            [
                {"ligne": 4, "raison": "exclue par vous"},
                {"ligne": 5, "raison": "ligne vide"},
                {"ligne": 7, "raison": "ligne de total « TOTAL »"},
            ],
        )

    def test_ligne_exclue_quitte_aussi_le_recalcul_d_une_colonne(self) -> None:
        profil = profil_type(
            "budget.xlsx",
            "Ventes",
            "C",
            "texte",
            dossier=self.dossier,
            exclues=[4],
        )
        self.assertEqual(profil["nb_lignes"], 2)
        self.assertEqual(profil["fautives_total"], 2)
        self.assertEqual(
            {valeur["ligne"] for valeur in profil["valeurs"]}, {3, 6}
        )

    def test_contrat_garde_les_lignes_ecartees(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx", "Ventes", exclues=[4], dossier=self.dossier
        )
        self.assertTrue(resultat["valide"], resultat["problemes"])
        self.assertEqual(resultat["contrat"]["lignes_exclues"], [4, 5, 7])

    def test_ligne_hors_zone_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as refus:
            self.table(exclues=[8])
        self.assertEqual(refus.exception.code, "ligne")
        self.assertEqual(
            str(refus.exception),
            "la ligne 8 sort de la zone de données (3 à 7)",
        )

    def test_ligne_deja_ecartee_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as refus:
            self.table(exclues=[5])
        self.assertEqual(refus.exception.code, "ligne")
        self.assertEqual(
            str(refus.exception), "la ligne 5 est déjà écartée (ligne vide)"
        )

    def test_ligne_exclue_deux_fois_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as refus:
            self.table(exclues=[4, 4])
        self.assertEqual(refus.exception.code, "ligne")
        self.assertEqual(str(refus.exception), "la ligne 4 est exclue deux fois")

    def test_toutes_les_lignes_ecartees_refusees(self) -> None:
        with self.assertRaises(FichierRefuse) as refus:
            self.table(zone=ZONE, exclues=[3, 4, 6])
        self.assertEqual(refus.exception.code, "donnees")
        self.assertIn("aucune ligne de données", str(refus.exception))

    def test_feuille_sans_ligne_de_donnees_refusee(self) -> None:
        # Un en-tête et une ligne de total : aucune donnée à valider.
        self.fabriquer([["Date", "Client", "Montant"], ["TOTAL", None, 60.0]])
        with self.assertRaises(FichierRefuse) as refus:
            self.table()
        self.assertEqual(refus.exception.code, "donnees")
        self.assertIn("aucune ligne de données", str(refus.exception))

    def test_feuille_sans_entete_reconnu_profile_toute_la_zone(self) -> None:
        # Une seule colonne : la détection ne reconnaît pas d'en-tête, et toute
        # la zone est donnée. La ligne de texte est une valeur, visible.
        self.fabriquer([["Montant"], [10.0], [20.0]])
        table = self.table()
        self.assertIsNone(table["entete_ligne"])
        self.assertEqual(table["nb_lignes"], 3)


class TestColonneVide(Base):
    """Décision 47 : une colonne sans aucune valeur sort du contrat, nommée.

    Le contrat n'a pas de type « vide » : une colonne vide n'a pas de type à
    décrire. Elle est donc laissée hors du contrat, et la validation dit
    laquelle, pour que rien ne disparaisse en silence.
    """

    def setUp(self) -> None:
        super().setUp()
        self.fabriquer(
            [
                ["Date", "Vide", "Montant"],
                ["03/04/2026", None, 10.0],
                ["05/04/2026", None, 20.0],
            ],
            nom="trou.xlsx",
        )

    def test_colonne_vide_sort_du_contrat_et_est_nommee(self) -> None:
        resultat = valider_fichier("trou.xlsx", "Ventes", dossier=self.dossier)
        self.assertTrue(resultat["valide"], resultat["problemes"])
        self.assertEqual(
            [c["nom"] for c in resultat["contrat"]["colonnes"]],
            ["Date", "Montant"],
        )
        self.assertEqual(resultat["colonnes_vides"], ["B"])

    def test_type_vide_renvoye_par_l_ecran_n_est_pas_un_refus(self) -> None:
        # L'écran renvoie le type proposé de chaque colonne : « vide » est
        # l'absence de valeur, pas un choix à refuser.
        resultat = valider_fichier(
            "trou.xlsx",
            "Ventes",
            colonnes=[{"lettre": "B", "type": "vide"}],
            dossier=self.dossier,
        )
        self.assertTrue(resultat["valide"], resultat["problemes"])
        self.assertEqual(resultat["colonnes_vides"], ["B"])

    def test_type_choisi_sur_une_colonne_vide_la_garde(self) -> None:
        resultat = valider_fichier(
            "trou.xlsx",
            "Ventes",
            colonnes=[{"lettre": "B", "type": "texte"}],
            dossier=self.dossier,
        )
        self.assertTrue(resultat["valide"], resultat["problemes"])
        self.assertEqual(
            [c["nom"] for c in resultat["contrat"]["colonnes"]],
            ["Date", "Vide", "Montant"],
        )
        self.assertEqual(resultat["colonnes_vides"], [])

    def test_exclure_la_seule_ligne_remplie_vide_la_colonne(self) -> None:
        self.fabriquer(
            [
                ["Date", "Note", "Montant"],
                ["03/04/2026", "a", 10.0],
                ["05/04/2026", None, 20.0],
            ],
            nom="une-note.xlsx",
        )
        resultat = valider_fichier(
            "une-note.xlsx", "Ventes", exclues=[2], dossier=self.dossier
        )
        self.assertTrue(resultat["valide"], resultat["problemes"])
        self.assertEqual(
            [c["nom"] for c in resultat["contrat"]["colonnes"]],
            ["Date", "Montant"],
        )
        self.assertEqual(resultat["colonnes_vides"], ["B"])

    def test_le_schema_du_contrat_ne_connait_toujours_pas_vide(self) -> None:
        from backend.app.contrat import ContratInvalide, construire_contrat

        with self.assertRaises(ContratInvalide) as refus:
            construire_contrat(
                fichier="trou.xlsx",
                feuille="Ventes",
                zone="A1:C3",
                colonnes=[
                    {
                        "nom": "Vide",
                        "intitule": "Vide",
                        "type": "vide",
                        "role": "ignorée",
                        "confiance": "à vérifier",
                        "alertes": [],
                    }
                ],
            )
        self.assertIn("'vide' n'est pas un type connu", " ; ".join(refus.exception.problemes))


class TestRefus(Base):
    def test_zone_incomplete_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as contexte:
            zone_demandee({"entete_ligne": 2, "premiere_ligne": 3})
        self.assertEqual(contexte.exception.code, "zone")
        self.assertIn("il manque : derniere_ligne", str(contexte.exception))

    def test_zone_absente(self) -> None:
        self.assertIsNone(zone_demandee(None))
        self.assertIsNone(zone_demandee({}))

    def test_zone_complete(self) -> None:
        self.assertEqual(zone_demandee(ZONE), ZONE)

    def test_feuille_vide_refusee(self) -> None:
        classeur = openpyxl.Workbook()
        onglet = classeur.active
        onglet.title = "Ventes"
        classeur.save(self.dossier / "vide.xlsx")
        classeur.close()
        with self.assertRaises(FichierRefuse) as contexte:
            colonnes_fichier("vide.xlsx", "Ventes", dossier=self.dossier)
        self.assertEqual(contexte.exception.code, "donnees")


class TestRecalcul(Base):
    """Tâche T1.9 : le profil d'une colonne pour le type choisi."""

    def test_type_impose_texte_liste_les_nombres(self) -> None:
        profil = profil_type(
            "budget.xlsx", "Ventes", "C", "texte", dossier=self.dossier
        )
        self.assertEqual(profil["type"], "texte")
        self.assertEqual(profil["fautives_total"], 3)
        fautes = [valeur for valeur in profil["valeurs"] if valeur["raison"]]
        self.assertEqual([faute["ligne"] for faute in fautes], [3, 4, 6])
        self.assertEqual(
            {faute["raison"] for faute in fautes},
            {"nombre dans une colonne de texte : à examiner"},
        )

    def test_type_impose_date_signale_les_dates_ecrites(self) -> None:
        profil = profil_type(
            "budget.xlsx", "Ventes", "A", "date", dossier=self.dossier
        )
        self.assertEqual(profil["fautives_total"], 3)
        self.assertEqual(
            {valeur["raison"] for valeur in profil["valeurs"] if valeur["raison"]},
            {"date écrite en texte"},
        )

    def test_type_impose_entier_signale_les_decimaux(self) -> None:
        self.fabriquer(
            [
                ["Montant", "Libellé"],
                [10.5, "a"],
                [3, "b"],
            ],
            nom="decimaux.xlsx",
        )
        profil = profil_type(
            "decimaux.xlsx", "Ventes", "A", "entier", dossier=self.dossier
        )
        self.assertEqual(profil["type"], "entier")
        self.assertEqual(profil["fautives_total"], 1)
        fautes = [valeur for valeur in profil["valeurs"] if valeur["raison"]]
        self.assertEqual([faute["ligne"] for faute in fautes], [2])
        self.assertEqual(fautes[0]["raison"], "décimal dans une colonne d'entiers")

    def test_type_impose_sur_colonne_sans_valeur_reste_a_verifier(self) -> None:
        self.fabriquer(
            [["A", "Vide", "C"], [1, None, 2], [3, None, 4]],
            nom="vide.xlsx",
        )
        profil = profil_type(
            "vide.xlsx", "Ventes", "B", "texte", dossier=self.dossier
        )
        self.assertEqual(profil["remplies"], 0)
        self.assertEqual(profil["confiance"], "à vérifier")

    def test_type_inconnu_refuse(self) -> None:
        with self.assertRaises(FichierRefuse) as refus:
            profil_type("budget.xlsx", "Ventes", "C", "pourcentage", dossier=self.dossier)
        self.assertEqual(refus.exception.code, "type")
        self.assertIn("n'est pas un type connu", str(refus.exception))

    def test_colonne_hors_zone_refusee(self) -> None:
        with self.assertRaises(FichierRefuse) as refus:
            profil_type("budget.xlsx", "Ventes", "Z", "texte", dossier=self.dossier)
        self.assertEqual(refus.exception.code, "colonne")

    def test_valider_recalcule_les_alertes_du_type_choisi(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[{"lettre": "C", "type": "texte"}],
            dossier=self.dossier,
        )
        self.assertTrue(resultat["valide"])
        colonne = resultat["contrat"]["colonnes"][2]
        self.assertEqual(colonne["type"], "texte")
        self.assertEqual(colonne["confiance"], "à vérifier")
        alertes = " ".join(colonne["alertes"])
        self.assertIn("3 valeur(s) fautive(s)", alertes)
        self.assertNotIn("1 valeur(s) fautive(s)", alertes)


AUCUNE_DATE = [
    ["Date", "Valeur"],
    ["lundi", 1],
    ["mardi", 2],
]


class TestConflitsBloquants(Base):
    """Tâche T1.10 : les règles bloquantes, leurs messages et leur refus."""

    def test_type_date_sans_aucune_date_bloque(self) -> None:
        self.fabriquer(AUCUNE_DATE, nom="sans-date.xlsx")
        profil = profil_type(
            "sans-date.xlsx", "Ventes", "A", "date", dossier=self.dossier
        )
        self.assertEqual(len(profil["bloquants"]), 1)
        self.assertIn("ne lit aucune date", profil["bloquants"][0])
        self.assertIn("2 valeur(s) remplie(s)", profil["bloquants"][0])
        self.assertIn("corrigez la colonne", profil["bloquants"][0])

    def test_date_ecrite_en_texte_ne_bloque_pas(self) -> None:
        profil = profil_type(
            "budget.xlsx", "Ventes", "A", "date", dossier=self.dossier
        )
        self.assertEqual(profil["fautives_total"], 3)
        self.assertEqual(profil["bloquants"], [])

    def test_nombres_qui_pourraient_etre_des_dates_bloquent(self) -> None:
        self.fabriquer(
            [["Date", "Valeur"], [46093, 1], [46096, 2]], nom="series.xlsx"
        )
        profil = profil_type(
            "series.xlsx", "Ventes", "A", "date", dossier=self.dossier
        )
        self.assertEqual(len(profil["bloquants"]), 1)
        self.assertIn("ne lit aucune date", profil["bloquants"][0])

    def test_colonne_vide_en_date_bloque(self) -> None:
        self.fabriquer(
            [["Date", "Valeur"], [None, 1], [None, 2]], nom="vide-date.xlsx"
        )
        profil = profil_type(
            "vide-date.xlsx", "Ventes", "A", "date", dossier=self.dossier
        )
        self.assertEqual(len(profil["bloquants"]), 1)
        self.assertIn("0 valeur(s) remplie(s)", profil["bloquants"][0])

    def test_mesure_textuelle_bloque(self) -> None:
        bloquant = profil_type(
            "budget.xlsx", "Ventes", "B", "texte", "mesure", dossier=self.dossier
        )
        self.assertEqual(len(bloquant["bloquants"]), 1)
        self.assertIn("une mesure doit être entier ou décimal", bloquant["bloquants"][0])
        self.assertIn("type numérique", bloquant["bloquants"][0])
        dimension = profil_type(
            "budget.xlsx", "Ventes", "B", "texte", "dimension", dossier=self.dossier
        )
        self.assertEqual(dimension["bloquants"], [])

    def test_mesure_numerique_ne_bloque_pas(self) -> None:
        profil = profil_type(
            "budget.xlsx", "Ventes", "C", "décimal", "mesure", dossier=self.dossier
        )
        self.assertEqual(profil["bloquants"], [])

    def test_role_date_sur_texte_bloque(self) -> None:
        profil = profil_type(
            "budget.xlsx", "Ventes", "B", "texte", "date", dossier=self.dossier
        )
        self.assertEqual(len(profil["bloquants"]), 1)
        self.assertIn("le rôle date demande le type « date »", profil["bloquants"][0])

    def test_role_ignore_ne_bloque_rien(self) -> None:
        self.fabriquer(AUCUNE_DATE, nom="sans-date.xlsx")
        profil = profil_type(
            "sans-date.xlsx",
            "Ventes",
            "A",
            "date",
            "ignorée",
            dossier=self.dossier,
        )
        self.assertEqual(profil["bloquants"], [])

    def test_role_inconnu_refuse(self) -> None:
        with self.assertRaises(FichierRefuse) as refus:
            profil_type(
                "budget.xlsx", "Ventes", "C", "décimal", "axe", dossier=self.dossier
            )
        self.assertEqual(refus.exception.code, "role")
        self.assertIn("n'est pas un rôle connu", str(refus.exception))

    def test_le_fichier_lu_porte_ses_conflits(self) -> None:
        self.fabriquer(AUCUNE_DATE, nom="sans-date.xlsx")
        table = colonnes_fichier("sans-date.xlsx", "Ventes", dossier=self.dossier)
        self.assertTrue(all(isinstance(c["bloquants"], list) for c in table["colonnes"]))
        self.assertEqual(self.colonne(table, "A")["bloquants"], [])

    def test_validation_refusee_par_un_conflit_bloquant(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[{"lettre": "B", "type": "date"}],
            dossier=self.dossier,
        )
        self.assertFalse(resultat["valide"])
        self.assertIsNone(resultat["contrat"])
        self.assertEqual(len(resultat["problemes"]), 1)
        self.assertTrue(resultat["problemes"][0].startswith("colonne B : "))
        self.assertIn("ne lit aucune date", resultat["problemes"][0])

    def test_validation_accepte_un_role_tenable(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            colonnes=[{"lettre": "C", "role": "mesure"}],
            dossier=self.dossier,
        )
        self.assertTrue(resultat["valide"])
        self.assertEqual(resultat["contrat"]["colonnes"][2]["role"], "mesure")


class TestReponsesDates(Base):
    """Décision 44 : la réponse aux dates entre dans le contrat."""

    def test_reponse_enregistree_dans_la_colonne(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            dates={"A": {"jour_mois": "mm/jj"}},
            dossier=self.dossier,
        )
        self.assertTrue(resultat["valide"])
        self.assertEqual(
            resultat["contrat"]["colonnes"][0]["regle_dates"],
            {"jour_mois": "mm/jj"},
        )
        self.assertNotIn("regle_dates", resultat["contrat"]["colonnes"][1])

    def test_ordre_inconnu_refuse_par_les_deux_routes(self) -> None:
        # « aa/bb » ne doit pas se lire comme jj/mm en silence : la même phrase
        # que `dates.appliquer`, sur les deux routes.
        from backend.app.dates import appliquer

        with self.assertRaises(FichierRefuse) as colonne:
            profil_type(
                "budget.xlsx",
                "Ventes",
                "A",
                "date",
                reponses={"jour_mois": "aa/bb"},
                dossier=self.dossier,
            )
        with self.assertRaises(FichierRefuse) as validation:
            valider_fichier(
                "budget.xlsx",
                "Ventes",
                dates={"A": {"jour_mois": "aa/bb"}},
                dossier=self.dossier,
            )
        with self.assertRaises(FichierRefuse) as application:
            appliquer([], datetime(1899, 12, 30), {"jour_mois": "aa/bb"})

        self.assertEqual(colonne.exception.code, "reponse")
        self.assertEqual(validation.exception.code, "reponse")
        self.assertEqual(str(colonne.exception), str(validation.exception))
        self.assertEqual(str(colonne.exception), str(application.exception))
        self.assertIn("« aa/bb » n'est pas un ordre de lecture", str(colonne.exception))

    def test_les_deux_routes_refusent_une_cle_inconnue(self) -> None:
        # `POST /colonne` et `POST /colonnes` reçoivent le même type de réponse :
        # une clé inconnue est refusée par les deux, comme par le contrat.
        from pydantic import ValidationError

        from backend.app import main

        with self.assertRaises(ValidationError):
            main.ProfilDemande(
                fichier="budget.xlsx",
                feuille="Ventes",
                colonne="A",
                type="date",
                dates={"jour_mois": "jj/mm", "autre": 1},
            )
        with self.assertRaises(ValidationError):
            main.ValidationColonnes(
                fichier="budget.xlsx",
                feuille="Ventes",
                dates={"A": {"jour_mois": "jj/mm", "autre": 1}},
            )
        demande = main.ProfilDemande(
            fichier="budget.xlsx",
            feuille="Ventes",
            colonne="A",
            type="date",
            dates={"jour_mois": "jj/mm"},
        )
        self.assertEqual(demande.dates.jour_mois, "jj/mm")

    def test_reponse_leve_l_ambiguite_sans_effacer_les_fautes(self) -> None:
        avant = self.colonne(
            colonnes_fichier("budget.xlsx", "Ventes", dossier=self.dossier), "A"
        )
        self.assertEqual(avant["confiance"], "ambigu")
        self.assertTrue(any("ambigu" in a for a in avant["alertes"]), avant["alertes"])

        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            dates={"A": {"jour_mois": "mm/jj"}},
            dossier=self.dossier,
        )
        self.assertTrue(resultat["valide"])
        colonne = resultat["contrat"]["colonnes"][0]
        self.assertEqual(colonne["confiance"], "à vérifier")
        self.assertFalse(any("ambigu" in a for a in colonne["alertes"]), colonne["alertes"])
        self.assertTrue(any("fautive" in a for a in colonne["alertes"]), colonne["alertes"])

    def test_reponse_sur_une_colonne_non_date_refusee(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            dates={"B": {"series": True}},
            dossier=self.dossier,
        )
        self.assertFalse(resultat["valide"])
        self.assertIn("ne s'applique qu'à une colonne de type date", resultat["problemes"][0])

    def test_reponse_sur_une_colonne_absente_refusee(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx",
            "Ventes",
            dates={"Z": {"jour_mois": "jj/mm"}},
            dossier=self.dossier,
        )
        self.assertFalse(resultat["valide"])
        self.assertIn("absente du fichier", resultat["problemes"][0])

    def test_reponse_vide_refusee(self) -> None:
        resultat = valider_fichier(
            "budget.xlsx", "Ventes", dates={"A": {}}, dossier=self.dossier
        )
        self.assertFalse(resultat["valide"])
        self.assertIn("réponse aux dates vide", resultat["problemes"][0])


class TestEnregistrement(Base):
    """T1.11 : la route de validation enregistre le contrat, sans écraser."""

    def appeler(self, contrats: Path, zone=ZONE, **options) -> dict:
        """Appel direct de la route, avec les deux dossiers détournés."""
        from backend.app import config, main

        avant = (config.FICHIERS_DIR, config.CONTRATS_DIR)
        config.FICHIERS_DIR, config.CONTRATS_DIR = self.dossier, contrats
        try:
            demande = main.ValidationColonnes(
                fichier="budget.xlsx", feuille="Ventes", zone=zone, **options
            )
            return main.colonnes_validees(demande)
        finally:
            config.FICHIERS_DIR, config.CONTRATS_DIR = avant

    def test_la_route_enregistre_le_contrat(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            reponse = self.appeler(Path(dossier))
            self.assertTrue(reponse["valide"])
            self.assertEqual(
                reponse["enregistrement"],
                {"version": 1, "nouvelle": True, "fichier": "v1.json"},
            )
            ecrits = list(Path(dossier).rglob("*.json"))
            self.assertEqual(len(ecrits), 1)
            self.assertEqual(ecrits[0].name, "v1.json")
            # L'historique part avec la validation : une seule version, la 1.
            self.assertEqual([v["version"] for v in reponse["versions"]], [1])

    def test_valider_deux_fois_n_ajoute_pas_de_version(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            self.appeler(Path(dossier))
            reponse = self.appeler(Path(dossier))
            self.assertEqual(reponse["enregistrement"]["version"], 1)
            self.assertFalse(reponse["enregistrement"]["nouvelle"])
            self.assertEqual(len(list(Path(dossier).rglob("*.json"))), 1)

    def test_la_route_transmet_les_reponses_aux_dates(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            reponse = self.appeler(
                Path(dossier), zone=None, dates={"A": {"jour_mois": "jj/mm"}}
            )
            self.assertTrue(reponse["valide"])
            self.assertEqual(
                reponse["contrat"]["colonnes"][0]["regle_dates"],
                {"jour_mois": "jj/mm"},
            )

    def test_un_refus_n_ecrit_rien(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            reponse = self.appeler(
                Path(dossier), colonnes=[{"lettre": "B", "type": "date"}]
            )
            self.assertFalse(reponse["valide"])
            self.assertNotIn("enregistrement", reponse)
            self.assertEqual(list(Path(dossier).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
