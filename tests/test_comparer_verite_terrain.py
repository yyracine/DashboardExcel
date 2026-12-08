#!/usr/bin/env python3
"""Tests de `scripts/comparer_verite_terrain.py` — la mesure de la détection.

Aucune dépendance ajoutée : la bibliothèque standard suffit, comme pour le
reste de la suite.

    .venv/Scripts/python -m unittest discover -s tests -v

Le rapport d'inventaire est **fabriqué dans un dossier temporaire**, à la main
et dans la forme que `scripts/inventaire.py` écrit réellement : ces tests ne
dépendent donc ni des classeurs réels, ni de `rapports/`, ni du kit.

Ce qui est vérifié :
  1. un gabarit d'accord sort en code 0, sans écart ;
  2. un écart réel sort en code 1 et affiche les deux valeurs, sans en choisir
     une ;
  3. une comparaison ne modifie aucun fichier (gabarits et rapport intacts,
     comparés par empreinte) ;
  4. un point que le rapport ne publie pas est annoncé « non mesurable » et
     n'est pas compté comme écart (code 2, pas 1) ;
  5. un gabarit encore vide est annoncé « à remplir » et rien n'est comparé ;
  6. un rapport absent arrête la comparaison en code 2, avec la commande pour
     le générer ;
  7. un gabarit modifié après la génération du rapport déclenche
     l'avertissement de mesure circulaire.

Ce qui n'est pas vérifié ici : la justesse du rapport lui-même (c'est
`tests/test_phase0.py`) ni aucune phase du produit.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SCRIPT = RACINE / "scripts" / "comparer_verite_terrain.py"

# Rapport d'inventaire fabriqué, dans la forme exacte écrite par
# `scripts/inventaire.py`. Le fichier n'existe pas : le script de comparaison
# ne lit que le rapport et les gabarits, il ne rouvre jamais le classeur.
RAPPORT = """# Inventaire du corpus Excel

*Généré le {date} par `scripts/inventaire.py` (tâche T0.6, phase 0).*

## fichier-test.xlsx

`fichier-test.xlsx` — 5.0 Ko — analysé en 0.1 s

### Feuille « Ventes » — visible — zone A1:C8 (8 lignes × 3 colonnes)

- Lecture : en-tête ligne 1 (fiable) — 4 lignes retenues
- Lignes retenues : 4 ; exclues : 2 vide(s), 1 total/sous-total, 0 en-tête(s) répété(s)
- ⚠ 2 ligne(s) vide(s) : 7, 8
- ⚠ 1 ligne(s) de total ou sous-total : 6 « TOTAL »

| Col | Intitulé | Type | Complétude | Distinctes | Alertes |
|---|---|---|---|---|---|
| A | Produit | texte | 100 % | 4 | — |
| B | Quantite | entier | 100 % | 4 | — |
| C | Montant | décimal | 100 % | 4 | — |
"""

# Une date postérieure à l'écriture des gabarits : l'avertissement de mesure
# circulaire ne se déclenche pas dans les cas ordinaires.
DATE_ORDINAIRE = "31/12/2026 23:59"
# Une date antérieure : le rapport a l'air plus ancien que les gabarits.
DATE_ANCIENNE = "01/01/2020 08:00"


def gabarit(**remplacements) -> dict:
    """Gabarit rempli à la main, accordé au rapport ci-dessus par défaut."""
    base = {
        "fichier": "fichier-test.xlsx",
        "feuille": "Ventes",
        "ligne_entete": 1,
        "premiere_ligne_donnees": 2,
        "derniere_ligne_donnees": 6,
        "redige_par": "test",
        "redige_le": "2026-12-08",
        "colonnes": [
            {"lettre": "A", "intitule": "Produit", "type": "texte"},
            {"lettre": "B", "intitule": "Quantite", "type": "entier"},
            {"lettre": "C", "intitule": "Montant", "type": "décimal"},
        ],
        "lignes_a_exclure": [{"ligne": 6, "raison": "ligne de total"}],
    }
    base.update(remplacements)
    return base


def empreinte(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


class TestComparaisonGabarits(unittest.TestCase):
    """Le script mesure : il montre les écarts, il ne tranche rien."""

    @classmethod
    def setUpClass(cls):
        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        base = Path(cls.dossier_temporaire.name)
        cls.base = base

        cls.rapport = base / "rapport.md"
        cls.rapport.write_text(RAPPORT.format(date=DATE_ORDINAIRE), encoding="utf-8")

        cls.rapport_ancien = base / "rapport-ancien.md"
        cls.rapport_ancien.write_text(
            RAPPORT.format(date=DATE_ANCIENNE), encoding="utf-8"
        )

        cls.accord = base / "accord.json"
        cls.accord.write_text(
            json.dumps(
                gabarit(
                    lignes_a_exclure=[
                        {"ligne": 6, "raison": "ligne de total"},
                        {"ligne": 7, "raison": "ligne vide"},
                        {"ligne": 8, "raison": "ligne vide"},
                    ]
                ),
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # Un écart réel et voulu : intitulé faux, et une ligne de fin qui
        # inclut la ligne 7 (vide au rapport) au lieu de s'arrêter à 6.
        cls.ecart = base / "ecart.json"
        cls.ecart.write_text(
            json.dumps(
                gabarit(
                    derniere_ligne_donnees=7,
                    colonnes=[
                        {"lettre": "A", "intitule": "Produit", "type": "texte"},
                        {"lettre": "B", "intitule": "Quantite", "type": "entier"},
                        {"lettre": "C", "intitule": "Montant HT", "type": "décimal"},
                    ],
                ),
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        # Rien d'autre ne diffère : seul le type échappe au rapport, qui ne lit
        # pas le format d'affichage. Ce n'est donc pas un écart.
        cls.pourcentage = base / "pourcentage.json"
        cls.pourcentage.write_text(
            json.dumps(
                gabarit(
                    colonnes=[
                        {"lettre": "A", "intitule": "Produit", "type": "texte"},
                        {"lettre": "B", "intitule": "Quantite", "type": "entier"},
                        {"lettre": "C", "intitule": "Montant", "type": "pourcentage"},
                    ]
                ),
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        cls.incomplet = base / "incomplet.json"
        cls.incomplet.write_text(
            json.dumps(
                {
                    "fichier": "fichier-test.xlsx",
                    "redige_par": "",
                    "redige_le": "",
                    "feuille": "",
                    "ligne_entete": None,
                    "colonnes": [],
                    "lignes_a_exclure": [],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def executer(self, gabarits: list[Path], rapport: Path) -> subprocess.CompletedProcess:
        commande = [sys.executable, str(SCRIPT), "--rapport", str(rapport)]
        for chemin in gabarits:
            commande.extend(["--gabarit", str(chemin)])
        return subprocess.run(
            commande,
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )

    def test_le_gabarit_d_accord_sort_en_code_0(self):
        execution = self.executer([self.accord], self.rapport)
        self.assertEqual(
            execution.returncode,
            0,
            msg=f"Sortie :\n{execution.stdout}\nErreur :\n{execution.stderr[-3000:]}",
        )
        self.assertIn("= ligne d'en-tête : 1", execution.stdout)
        self.assertIn("= lignes écartées : les mêmes 3", execution.stdout)
        self.assertNotIn("≠", execution.stdout)
        self.assertIn("Bilan : 1 gabarit(s) entièrement d'accord", execution.stdout)

    def test_un_ecart_reel_sort_en_code_1_et_montre_les_deux_valeurs(self):
        execution = self.executer([self.ecart], self.rapport)
        self.assertEqual(
            execution.returncode,
            1,
            msg=f"Sortie :\n{execution.stdout}\nErreur :\n{execution.stderr[-3000:]}",
        )
        # L'intitulé : les deux versions sont écrites, aucune n'est choisie.
        self.assertIn("≠ colonne C intitulé", execution.stdout)
        self.assertIn("gabarit « Montant HT »", execution.stdout)
        self.assertIn("rapport « Montant »", execution.stdout)
        # Le nombre de lignes : la ligne 7 du gabarit est vide au rapport.
        self.assertIn("≠ lignes retenues", execution.stdout)
        self.assertIn("soit 5", execution.stdout)
        self.assertIn("le rapport en compte 4", execution.stdout)
        self.assertIn("2 écart(s) au total", execution.stdout)

    def test_aucune_comparaison_ne_modifie_un_fichier(self):
        avant = {
            chemin: empreinte(chemin)
            for chemin in (
                self.rapport,
                self.accord,
                self.ecart,
                self.pourcentage,
                self.incomplet,
            )
        }
        for gabarits in ([self.accord], [self.ecart], [self.incomplet]):
            self.executer(gabarits, self.rapport)
        apres = {chemin: empreinte(chemin) for chemin in avant}
        self.assertEqual(avant, apres)

    def test_un_point_non_mesurable_n_est_pas_un_ecart(self):
        execution = self.executer([self.pourcentage], self.rapport)
        self.assertEqual(
            execution.returncode,
            2,
            msg=f"Sortie :\n{execution.stdout}\nErreur :\n{execution.stderr[-3000:]}",
        )
        self.assertIn("… colonne C type", execution.stdout)
        self.assertIn("gabarit « pourcentage »", execution.stdout)
        self.assertIn("rapport « décimal »", execution.stdout)
        self.assertIn("format d'affichage", execution.stdout)
        # Les deux lignes vides sont hors de la zone de données du gabarit :
        # elles sont montrées comme information, pas comme écart.
        self.assertIn("· ligne 7 : écartée par le rapport (ligne vide)", execution.stdout)
        self.assertNotIn("≠", execution.stdout)
        self.assertIn("0 écart(s) au total", execution.stdout)

    def test_un_gabarit_encore_vide_n_est_pas_compare(self):
        execution = self.executer([self.incomplet], self.rapport)
        self.assertEqual(execution.returncode, 2)
        self.assertIn("à remplir", execution.stdout)
        for champ in ("redige_par", "redige_le", "feuille", "ligne_entete", "colonnes"):
            self.assertIn(champ, execution.stdout)
        self.assertNotIn("≠", execution.stdout)

    def test_un_rapport_absent_est_annonce(self):
        absent = self.base / "inexistant.md"
        execution = self.executer([self.accord], absent)
        self.assertEqual(execution.returncode, 2)
        self.assertIn("Aucun rapport d'inventaire lisible.", execution.stdout)
        self.assertIn("scripts/inventaire.py", execution.stdout)

    def test_un_gabarit_plus_recent_que_le_rapport_est_signale(self):
        """La mesure ne doit pas venir du rapport : le script le dit."""
        execution = self.executer([self.accord], self.rapport_ancien)
        self.assertIn("après la génération du rapport", execution.stdout)
        self.assertIn("la mesure serait circulaire", execution.stdout)
        # L'avertissement ne change pas la comparaison elle-même.
        self.assertEqual(execution.returncode, 0)
        self.assertNotIn("≠", execution.stdout)


if __name__ == "__main__":
    unittest.main()
