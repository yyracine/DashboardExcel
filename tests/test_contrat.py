#!/usr/bin/env python3
"""Tests du contrat de dataset — tâche T1.3.

Aucun classeur : le contrat est écrit dans le test. La sauvegarde va dans un
dossier temporaire, jamais dans `contrats/`.

    .venv/Scripts/python -m unittest discover -s tests -p "test_contrat.py" -v

Ce qui est vérifié : la forme du contrat construit, chaque refus du schéma
(type, rôle, confiance, doublon, zone, version, clé inconnue, chemin, date),
la sauvegarde qui valide d'abord, n'écrase rien et ne laisse pas de fichier
temporaire. Ce qui n'est pas vérifié ici : le lien avec un vrai fichier Excel,
qui arrive en T1.13.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app import detection  # noqa: E402
from backend.app.contrat import (  # noqa: E402
    CONFIANCE,
    ContratInvalide,
    EnregistrementRefuse,
    charger_contrat,
    charger_version,
    construire_contrat,
    enregistrer_contrat,
    enregistrer_version,
    lister_versions,
    nom_dossier_contrat,
    nom_fichier_contrat,
    valider_contrat,
)

CREE_LE = "2026-12-07T10:12:00Z"


def colonne(**changements) -> dict:
    base = {
        "nom": "CA",
        "intitule": "Chiffre d'affaires",
        "type": "décimal",
        "role": "mesure",
        "confiance": "à vérifier",
    }
    base.update(changements)
    return base


def contrat_valide() -> dict:
    return construire_contrat(
        fichier="Ventes 2025.xlsx",
        feuille="Ventes",
        zone="A3:H4210",
        colonnes=[
            colonne(nom="Region", intitule="Région", type="texte", role="dimension", confiance="fiable"),
            colonne(),
        ],
        cree_le=CREE_LE,
    )


class TestConstruction(unittest.TestCase):
    def test_forme_du_contrat(self) -> None:
        contrat = contrat_valide()
        self.assertEqual(contrat["version"], 2)
        self.assertEqual(
            contrat["source"],
            {"fichier": "Ventes 2025.xlsx", "feuille": "Ventes", "zone": "A3:H4210"},
        )
        self.assertEqual(contrat["cree_le"], CREE_LE)
        self.assertEqual(len(contrat["colonnes"]), 2)
        self.assertEqual(contrat["colonnes"][1]["alertes"], [])
        self.assertEqual(contrat["lignes_exclues"], [])
        self.assertEqual(valider_contrat(contrat), [])

    def test_intitule_prend_le_texte_du_nom(self) -> None:
        sans_intitule = colonne()
        del sans_intitule["intitule"]
        contrat = construire_contrat(
            fichier="f.xlsx",
            feuille="Feuille 1",
            zone="A1:B2",
            colonnes=[sans_intitule],
            lignes_exclues=[4],
            cree_le=CREE_LE,
        )
        # Le même texte que l'en-tête, donc rien d'inventé.
        self.assertEqual(contrat["colonnes"][0]["intitule"], "CA")
        self.assertEqual(contrat["lignes_exclues"], [4])

    def test_aucune_confiance_par_defaut(self) -> None:
        with self.assertRaises(ContratInvalide) as capture:
            construire_contrat(
                fichier="f.xlsx",
                feuille="Feuille 1",
                zone="A1:B2",
                colonnes=[{"nom": "CA", "type": "décimal", "role": "mesure"}],
                cree_le=CREE_LE,
            )
        self.assertIn("confiance", str(capture.exception))

    def test_un_seul_vocabulaire_de_confiance(self) -> None:
        # La confiance du contrat vient de la détection T1.1 : le même tuple,
        # pas une copie, donc chaque niveau de la détection est accepté.
        self.assertIs(CONFIANCE, detection.CONFIANCE)
        contrat = construire_contrat(
            fichier="f.xlsx",
            feuille="Feuille 1",
            zone="A1:B2",
            colonnes=[
                colonne(nom=niveau, intitule=niveau, confiance=niveau)
                for niveau in CONFIANCE
            ],
            cree_le=CREE_LE,
        )
        self.assertEqual(
            [c["confiance"] for c in contrat["colonnes"]], list(CONFIANCE)
        )

    def test_tous_les_problemes_sont_listes(self) -> None:
        contrat = contrat_valide()
        contrat["colonnes"][0]["type"] = "montant"
        contrat["colonnes"][1]["role"] = "axe"
        problemes = valider_contrat(contrat)
        self.assertEqual(len(problemes), 2)
        self.assertTrue(any("colonnes[0].type" in p for p in problemes))
        self.assertTrue(any("colonnes[1].role" in p for p in problemes))


class TestRefus(unittest.TestCase):
    def modifier(self, chemin: list, valeur) -> list:
        contrat = contrat_valide()
        cible = contrat
        for cle in chemin[:-1]:
            cible = cible[cle]
        cible[chemin[-1]] = valeur
        return valider_contrat(contrat)

    def test_version_inconnue(self) -> None:
        problemes = self.modifier(["version"], 3)
        self.assertTrue(any("version" in p for p in problemes))

    def test_version_1_toujours_relue(self) -> None:
        # La version 1 a un sens connu et complet : aucune réponse aux dates.
        contrat = contrat_valide()
        contrat["version"] = 1
        self.assertEqual(valider_contrat(contrat), [])

    def test_type_inconnu(self) -> None:
        problemes = self.modifier(["colonnes", 1, "type"], "montant")
        self.assertTrue(any("colonnes[1].type" in p for p in problemes))

    def test_role_inconnu(self) -> None:
        problemes = self.modifier(["colonnes", 1, "role"], "axe")
        self.assertTrue(any("colonnes[1].role" in p for p in problemes))

    def test_confiance_hors_vocabulaire_refusee(self) -> None:
        # « haute », « moyenne » et « basse » sont l'ancien vocabulaire : une
        # note de confiance qui parle une autre langue obligerait à la traduire.
        for valeur in ("sûre", "haute", "moyenne", "basse"):
            problemes = self.modifier(["colonnes", 1, "confiance"], valeur)
            self.assertTrue(any("confiance" in p for p in problemes), valeur)

    def test_role_ignoree_avec_accent(self) -> None:
        contrat = construire_contrat(
            fichier="f.xlsx",
            feuille="Feuille 1",
            zone="A1:B2",
            colonnes=[colonne(role="ignorée")],
            cree_le=CREE_LE,
        )
        self.assertEqual(contrat["colonnes"][0]["role"], "ignorée")
        # La graphie sans accent n'est plus un rôle connu.
        problemes = self.modifier(["colonnes", 1, "role"], "ignoree")
        self.assertTrue(any("role" in p for p in problemes))

    def test_meme_nom_d_origine_accepte(self) -> None:
        # Un fichier peut porter deux en-têtes identiques : c'est un fait, pas
        # une faute. Renommer l'un des deux doit suffire à valider (décision 38).
        contrat = construire_contrat(
            fichier="f.xlsx",
            feuille="Feuille 1",
            zone="A1:B2",
            colonnes=[
                colonne(nom="Montant"),
                colonne(nom="MONTANT", intitule="Montant HT"),
            ],
            cree_le=CREE_LE,
        )
        self.assertEqual(
            [c["nom"] for c in contrat["colonnes"]], ["Montant", "MONTANT"]
        )
        self.assertEqual(valider_contrat(contrat), [])

    def test_intitule_en_double(self) -> None:
        # Même intitulé affiché à la casse et aux accents près : refusé, car
        # deux colonnes indistinguables rendraient toute requête ambiguë.
        problemes = self.modifier(["colonnes", 1, "intitule"], "RÉGION")
        self.assertTrue(
            any("colonnes[1].intitule" in p for p in problemes), problemes
        )
        self.assertTrue(any("répète l'intitulé de" in p for p in problemes))

    def test_zone_invalide(self) -> None:
        problemes = self.modifier(["source", "zone"], "A1:H")
        self.assertTrue(any("zone" in p for p in problemes))

    def test_chemin_dans_le_champ_fichier(self) -> None:
        problemes = self.modifier(["source", "fichier"], "C:/Users/moi/Ventes.xlsx")
        self.assertTrue(any("chemin" in p for p in problemes))

    def test_date_sans_utc(self) -> None:
        problemes = self.modifier(["cree_le"], "2026-12-07T10:12:00")
        self.assertTrue(any("cree_le" in p for p in problemes))

    def test_ligne_exclue_invalide(self) -> None:
        problemes = self.modifier(["lignes_exclues"], [0, 4])
        self.assertTrue(any("lignes_exclues[0]" in p for p in problemes))

    def test_ligne_exclue_en_double(self) -> None:
        problemes = self.modifier(["lignes_exclues"], [4, 4])
        self.assertTrue(any("deux fois" in p for p in problemes))

    def test_cle_inconnue(self) -> None:
        problemes = self.modifier(["note"], "ajoutée à la main")
        self.assertTrue(any("clé inconnue" in p for p in problemes))

    def test_liste_de_colonnes_vide(self) -> None:
        problemes = self.modifier(["colonnes"], [])
        self.assertTrue(any("colonne" in p for p in problemes))


class TestRegleDates(unittest.TestCase):
    """Décision 44 : la réponse aux dates vit dans la colonne, en version 2."""

    def contrat(self, **colonne_date) -> dict:
        base = colonne(
            nom="Date", intitule="Date", type="date", role="date", confiance="fiable"
        )
        base.update(colonne_date)
        return construire_contrat(
            fichier="Ventes 2025.xlsx",
            feuille="Ventes",
            zone="A3:H4210",
            colonnes=[base],
            cree_le=CREE_LE,
        )

    def test_regle_absente_par_defaut(self) -> None:
        self.assertNotIn("regle_dates", self.contrat()["colonnes"][0])

    def test_regle_acceptee_et_relue(self) -> None:
        contrat = self.contrat(regle_dates={"jour_mois": "mm/jj", "series": True})
        self.assertEqual(contrat["version"], 2)
        self.assertEqual(
            contrat["colonnes"][0]["regle_dates"],
            {"jour_mois": "mm/jj", "series": True},
        )
        with tempfile.TemporaryDirectory() as dossier:
            chemin = enregistrer_contrat(contrat, dossier=dossier)
            self.assertEqual(charger_contrat(chemin), contrat)

    def test_regle_sur_une_colonne_non_date_refusee(self) -> None:
        contrat = self.contrat(regle_dates={"jour_mois": "jj/mm"})
        contrat["colonnes"][0]["type"] = "texte"
        problemes = valider_contrat(contrat)
        self.assertTrue(any("regle_dates" in p for p in problemes), problemes)
        self.assertTrue(any("type date" in p for p in problemes))

    def test_regle_inconnue_refusee(self) -> None:
        for regle in (
            {"jour_mois": "aa/bb"},
            {"series": "oui"},
            {},
            {"autre": 1},
        ):
            contrat = self.contrat()
            contrat["colonnes"][0]["regle_dates"] = regle
            problemes = valider_contrat(contrat)
            self.assertTrue(
                any("regle_dates" in p for p in problemes), (regle, problemes)
            )


class TestSauvegarde(unittest.TestCase):
    def test_aller_retour(self) -> None:
        contrat = contrat_valide()
        with tempfile.TemporaryDirectory() as dossier:
            chemin = enregistrer_contrat(contrat, dossier=dossier)
            self.assertEqual(chemin.name, "ventes-2025-20261207101200.json")
            self.assertEqual(charger_contrat(chemin), contrat)
            self.assertEqual(
                json.loads(chemin.read_text(encoding="utf-8")), contrat
            )
            self.assertFalse(chemin.with_name(chemin.name + ".tmp").exists())

    def test_nom_de_fichier_derive_du_contrat(self) -> None:
        self.assertEqual(
            nom_fichier_contrat(contrat_valide()), "ventes-2025-20261207101200.json"
        )

    def test_contrat_invalide_n_ecrit_rien(self) -> None:
        contrat = contrat_valide()
        contrat["colonnes"][0]["type"] = "montant"
        with tempfile.TemporaryDirectory() as dossier:
            with self.assertRaises(ContratInvalide):
                enregistrer_contrat(contrat, dossier=dossier)
            self.assertEqual(list(Path(dossier).iterdir()), [])

    def test_aucun_ecrasement(self) -> None:
        contrat = contrat_valide()
        with tempfile.TemporaryDirectory() as dossier:
            chemin = enregistrer_contrat(contrat, dossier=dossier)
            avant = chemin.read_text(encoding="utf-8")
            with self.assertRaises(EnregistrementRefuse):
                enregistrer_contrat(contrat, dossier=dossier)
            self.assertEqual(chemin.read_text(encoding="utf-8"), avant)

    def test_chargement_d_un_json_invalide(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            chemin = Path(dossier) / "casse.json"
            chemin.write_text("{pas du json", encoding="utf-8")
            with self.assertRaises(ContratInvalide) as capture:
                charger_contrat(chemin)
            self.assertIn("JSON invalide", str(capture.exception))
            self.assertNotIn(dossier, str(capture.exception))

    def test_chargement_d_un_fichier_absent(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            with self.assertRaises(ContratInvalide) as capture:
                charger_contrat(Path(dossier) / "absent.json")
            self.assertIn("illisible", str(capture.exception))
            self.assertNotIn(dossier, str(capture.exception))


class TestHistorique(unittest.TestCase):
    """T1.11 : une version par validation, jamais réécrite."""

    def contrat(self, cree_le: str = CREE_LE, **changements) -> dict:
        colonnes = [
            colonne(nom="Region", intitule="Région", type="texte", role="dimension", confiance="fiable"),
            colonne(**changements),
        ]
        return construire_contrat(
            fichier="Ventes 2025.xlsx",
            feuille="Ventes",
            zone="A3:H4210",
            colonnes=colonnes,
            cree_le=cree_le,
        )

    def test_premiere_version(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            resultat = enregistrer_version(self.contrat(), dossier=dossier)
            self.assertEqual(
                resultat, {"version": 1, "nouvelle": True, "fichier": "v1.json"}
            )
            chemin = Path(dossier) / "ventes-2025-ventes" / "v1.json"
            self.assertTrue(chemin.is_file())
            self.assertEqual(charger_contrat(chemin), self.contrat())

    def test_contrat_identique_ne_cree_pas_de_version(self) -> None:
        # Deux validations identiques ne diffèrent que par l'heure : ouvrir une
        # version de plus pour cela remplirait l'historique sans rien dire.
        with tempfile.TemporaryDirectory() as dossier:
            enregistrer_version(self.contrat(), dossier=dossier)
            resultat = enregistrer_version(
                self.contrat(cree_le="2026-12-08T09:00:00Z"), dossier=dossier
            )
            self.assertEqual(
                resultat, {"version": 1, "nouvelle": False, "fichier": "v1.json"}
            )
            self.assertEqual(
                sorted(p.name for p in (Path(dossier) / "ventes-2025-ventes").iterdir()),
                ["v1.json"],
            )

    def test_changement_cree_la_version_suivante(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            premier = self.contrat()
            enregistrer_version(premier, dossier=dossier)
            resultat = enregistrer_version(
                self.contrat(cree_le="2026-12-08T09:00:00Z", intitule="CA HT"),
                dossier=dossier,
            )
            self.assertEqual(resultat["version"], 2)
            self.assertTrue(resultat["nouvelle"])
            # La version 1 n'est pas réécrite : un contrat figé reste figé.
            self.assertEqual(
                charger_version("Ventes 2025.xlsx", "Ventes", 1, dossier=dossier),
                premier,
            )
            self.assertEqual(
                charger_version("Ventes 2025.xlsx", "Ventes", dossier=dossier)[
                    "colonnes"
                ][1]["intitule"],
                "CA HT",
            )

    def test_versions_listees(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            enregistrer_version(self.contrat(), dossier=dossier)
            enregistrer_version(
                self.contrat(cree_le="2026-12-08T09:00:00Z", intitule="CA HT"),
                dossier=dossier,
            )
            versions = lister_versions("Ventes 2025.xlsx", "Ventes", dossier=dossier)
            self.assertEqual([v["version"] for v in versions], [1, 2])
            self.assertEqual([v["cree_le"] for v in versions], [CREE_LE, "2026-12-08T09:00:00Z"])
            self.assertEqual([v["colonnes"] for v in versions], [2, 2])
            self.assertEqual([v["probleme"] for v in versions], [None, None])

    def test_version_illisible_listee_avec_son_probleme(self) -> None:
        # Un fichier abîmé ne doit pas disparaître de l'historique.
        with tempfile.TemporaryDirectory() as dossier:
            enregistrer_version(self.contrat(), dossier=dossier)
            abime = Path(dossier) / "ventes-2025-ventes" / "v2.json"
            abime.write_text("{pas du json", encoding="utf-8")
            versions = lister_versions("Ventes 2025.xlsx", "Ventes", dossier=dossier)
            self.assertEqual([v["version"] for v in versions], [1, 2])
            self.assertIsNone(versions[1]["cree_le"])
            self.assertIn("JSON invalide", versions[1]["probleme"])

    def test_une_derniere_version_illisible_n_bloque_pas_l_ecriture(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            enregistrer_version(self.contrat(), dossier=dossier)
            abime = Path(dossier) / "ventes-2025-ventes" / "v1.json"
            abime.write_text("{pas du json", encoding="utf-8")
            resultat = enregistrer_version(self.contrat(), dossier=dossier)
            self.assertEqual(resultat["version"], 2)
            self.assertTrue(resultat["nouvelle"])
            self.assertEqual(abime.read_text(encoding="utf-8"), "{pas du json")

    def test_version_absente_refusee(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            enregistrer_version(self.contrat(), dossier=dossier)
            with self.assertRaises(ContratInvalide) as capture:
                charger_version("Ventes 2025.xlsx", "Ventes", 7, dossier=dossier)
            self.assertIn("la version 7 n'existe pas", str(capture.exception))
            self.assertIn("versions enregistrées : 1", str(capture.exception))

    def test_aucun_historique(self) -> None:
        with tempfile.TemporaryDirectory() as dossier:
            with self.assertRaises(ContratInvalide) as capture:
                charger_version("Ventes 2025.xlsx", "Ventes", dossier=dossier)
            self.assertIn("aucun contrat enregistré", str(capture.exception))

    def test_un_dossier_par_feuille(self) -> None:
        self.assertEqual(
            nom_dossier_contrat("Ventes 2025.xlsx", "Ventes"), "ventes-2025-ventes"
        )
        self.assertNotEqual(
            nom_dossier_contrat("Ventes 2025.xlsx", "Ventes"),
            nom_dossier_contrat("Ventes 2025.xlsx", "Clients"),
        )

    def test_deux_datasets_au_meme_dossier_refuses(self) -> None:
        # « a-b.xlsx » feuille « c » et « a.xlsx » feuille « b-c » visent le
        # même dossier : écrire mélangerait deux historiques.
        with tempfile.TemporaryDirectory() as dossier:
            enregistrer_version(
                construire_contrat(
                    fichier="a-b.xlsx",
                    feuille="c",
                    zone="A1:B2",
                    colonnes=[colonne()],
                    cree_le=CREE_LE,
                ),
                dossier=dossier,
            )
            autre = construire_contrat(
                fichier="a.xlsx",
                feuille="b-c",
                zone="A1:B2",
                colonnes=[colonne()],
                cree_le=CREE_LE,
            )
            with self.assertRaises(EnregistrementRefuse) as capture:
                enregistrer_version(autre, dossier=dossier)
            self.assertIn("autre dataset", str(capture.exception))

    def test_contrat_invalide_n_ecrit_rien(self) -> None:
        contrat = self.contrat()
        contrat["colonnes"][0]["type"] = "montant"
        with tempfile.TemporaryDirectory() as dossier:
            with self.assertRaises(ContratInvalide):
                enregistrer_version(contrat, dossier=dossier)
            self.assertEqual(list(Path(dossier).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
