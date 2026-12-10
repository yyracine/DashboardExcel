"""Chemins et réglages, lus dans l'environnement.

Aucun chemin absolu n'est écrit dans le code : le dossier des fichiers Excel et
celui des rapports se déplacent sans toucher au programme.
"""

from __future__ import annotations

import os
from pathlib import Path

# Racine du projet : backend/app/config.py -> backend/app -> backend -> racine
RACINE = Path(__file__).resolve().parents[2]


def _dossier(variable: str, defaut: Path) -> Path:
    valeur = os.environ.get(variable)
    if valeur:
        return Path(valeur).expanduser().resolve()
    return defaut


def _entier(variable: str, defaut: int) -> int:
    """Entier lu dans l'environnement. Une valeur illisible est une erreur, pas un défaut."""
    valeur = os.environ.get(variable)
    if not valeur:
        return defaut
    try:
        return int(valeur)
    except ValueError:
        raise ValueError(f"{variable} : un entier est attendu, reçu {valeur!r}") from None


FICHIERS_DIR = _dossier("DASHBOARD_FICHIERS_DIR", RACINE / "corpus" / "phase-0" / "fichiers-utilisateur")
RAPPORTS_DIR = _dossier("DASHBOARD_RAPPORTS_DIR", RACINE / "rapports")
# Contrats de dataset validés (tâche T1.3) : un fichier JSON par contrat.
CONTRATS_DIR = _dossier("DASHBOARD_CONTRATS_DIR", RACINE / "contrats")

# Taille maximale d'un classeur importé, en Mo (tâche T1.4).
TAILLE_MAX_FICHIER = _entier("DASHBOARD_TAILLE_MAX_MO", 50)

# Le frontend tourne en local ; aucune autre origine n'est autorisée.
ORIGINES_AUTORISEES = ["http://127.0.0.1:3000", "http://localhost:3000"]
