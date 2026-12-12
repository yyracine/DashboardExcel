#!/usr/bin/env python3
"""Tests de la lecture commune des valeurs — décision 31.

Le module `backend/app/lecture.py` existe pour qu'une seule version de la
lecture d'une valeur serve à la détection et au profilage. Deux copies avaient
déjà divergé une fois (`:g` contre `repr`). Ces tests empêchent une copie de
revenir sans être vue.

    .venv/Scripts/python -m unittest discover -s tests -p "test_lecture.py" -v

Ce qui est vérifié : chaque module emploie la fonction du module commun, et
aucun ne porte une fonction dont le corps compilé est celui d'une fonction de
lecture, quel que soit son nom. Ce qui n'est pas vérifié ici : le contenu de
ces fonctions, couvert par les tests de détection, de profilage et des dates.
"""

from __future__ import annotations

import inspect
import sys
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app import dates, detection, lecture, profilage, validation  # noqa: E402

# Fonctions de `lecture` que chaque module emploie. `sans_accents` n'est appelée
# que par `normaliser` : elle est donc couverte par le module commun, pas par un
# import.
EMPLOIS = {
    detection: ("texte", "est_vide", "normaliser"),
    profilage: ("texte", "est_vide", "normaliser"),
    dates: ("texte", "est_vide", "valeur"),
    validation: ("texte", "est_vide", "valeur"),
}
NOMS_LECTURE = ("sans_accents", "texte", "est_vide", "normaliser", "valeur")

# Corps compilé de chaque fonction de lecture. Comparer le code, et non le
# texte du fichier, attrape aussi une copie renommée (`_texte`, `lire_texte`)
# et ne dépend ni des commentaires ni de la mise en forme.
CORPS_LECTURE = {nom: getattr(lecture, nom).__code__.co_code for nom in NOMS_LECTURE}


class TestLectureCommune(unittest.TestCase):
    def test_chaque_module_emploie_la_meme_fonction(self) -> None:
        for module, noms in EMPLOIS.items():
            for nom in noms:
                with self.subTest(module=module.__name__, nom=nom):
                    self.assertIs(
                        getattr(module, nom),
                        getattr(lecture, nom),
                        f"{module.__name__}.{nom} n'est pas lecture.{nom}",
                    )

    def test_aucun_module_ne_porte_une_copie_de_lecture(self) -> None:
        for module in EMPLOIS:
            for nom, fonction in vars(module).items():
                if not inspect.isfunction(fonction) or fonction.__module__ != module.__name__:
                    continue  # fonction importée, donc pas une copie
                for nom_lecture, corps in CORPS_LECTURE.items():
                    if fonction.__code__.co_code == corps:
                        self.fail(f"{module.__name__}.{nom} recopie lecture.{nom_lecture}")


if __name__ == "__main__":
    unittest.main()
