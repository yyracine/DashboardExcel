#!/usr/bin/env python3
"""Test de `scripts/prouver_formules.py` — la preuve de la décision 19.

Sans ce test, le script de preuve dort : la CI ne l'exécute jamais et une
régression passerait. Le test lance le script dans un processus séparé, comme
un utilisateur, et vérifie ce qu'il affirme.

    .venv/Scripts/python -m unittest discover -s tests -v

Aucune dépendance ajoutée : la bibliothèque standard suffit. Le test ne touche
ni au kit, ni aux classeurs réels, ni aux gabarits : le script fabrique son
propre classeur dans le dossier temporaire et l'efface.

Ce qui est vérifié :
  1. le script sort en code 0, donc ses cinq contrôles tiennent ;
  2. l'alerte de formule sans valeur est affichée ;
  3. le classeur de preuve n'est plus sur le disque après l'exécution.

Ce qui n'est pas vérifié ici : la justesse du détecteur lui-même (c'est
`tests/test_detection.py`). Ce test vérifie seulement que la preuve de bout en
bout tient encore.
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
SCRIPT = RACINE / "scripts" / "prouver_formules.py"
PREFIXE_CHEMIN = "Classeur fabriqué, lu, puis effacé : "


class TestProuverFormules(unittest.TestCase):
    def test_la_preuve_tient_et_le_classeur_est_efface(self) -> None:
        execution = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )
        sortie = execution.stdout
        self.assertEqual(execution.returncode, 0, sortie + execution.stderr)
        self.assertIn("5 contrôle(s) tenu(s), 0 raté(s)", sortie)
        self.assertIn("formule sans valeur calculée : 3", sortie)

        lignes = [
            ligne for ligne in sortie.splitlines() if ligne.startswith(PREFIXE_CHEMIN)
        ]
        self.assertEqual(len(lignes), 1, sortie)
        classeur = Path(lignes[0][len(PREFIXE_CHEMIN) :].strip())
        self.assertFalse(classeur.exists(), "le classeur de preuve reste sur le disque")


if __name__ == "__main__":
    unittest.main()
