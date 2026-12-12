#!/usr/bin/env python3
"""Fabrique dix classeurs d'épreuve pour la détection (décision 41).

Ces classeurs sont **inventés** : aucune donnée réelle, aucun chiffre repris d'un
fichier de vous. Ils ne comptent donc pas comme les fichiers réels de la décision
16 ; ils servent à éprouver la détection sur des pièges précis, dans un dossier
à part (`corpus/phase-0/classeurs-fabriques/`), et ils se régénèrent à volonté.

Chaque classeur porte dans ses propriétés la phrase qui dit d'où il vient. La
graine est fixe : deux exécutions donnent les mêmes valeurs.

Usage :
  .venv/Scripts/python scripts/generer_classeurs.py
"""

from __future__ import annotations

import random
from datetime import date, datetime, timedelta
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font

RACINE = Path(__file__).resolve().parents[1]
SORTIE = RACINE / "corpus" / "phase-0" / "classeurs-fabriques"
GRAINE = 20261212
ORIGINE = (
    "Classeur fabriqué par scripts/generer_classeurs.py : données inventées, "
    "aucune donnée réelle. Il n'est pas compté comme fichier réel (décision 16)."
)

AGENCES = ("Lyon", "Nantes", "Lille", "Bordeaux", "Marseille")
SERVICES = ("Atelier", "Bureau d'études", "Logistique", "Commercial")
FAMILLES = ("Vis", "Écrous", "Rondelles", "Chevilles")
MATIERES = ("Mathématiques", "Français", "Histoire", "Sciences")
TECHNICIENS = ("A. Roux", "B. Martin", "C. Petit", "D. Leroy")


def _classeur(titre: str) -> Workbook:
    classeur = Workbook()
    classeur.properties.title = titre
    classeur.properties.description = ORIGINE
    classeur.properties.creator = "scripts/generer_classeurs.py"
    return classeur


def _entete(feuille, ligne: int, titres: tuple[str | None, ...]) -> None:
    """Écrit les intitulés en gras. Un titre vide laisse la cellule tranquille."""
    for colonne, titre in enumerate(titres, start=1):
        if not titre:
            continue
        cellule = feuille.cell(row=ligne, column=colonne, value=titre)
        cellule.font = Font(bold=True)


def _montant(rng: random.Random) -> float:
    return round(rng.uniform(45.0, 4200.0), 2)


def ventes(rng: random.Random) -> Workbook:
    """Titre fusionné, deux lignes de vide, dates écrites en texte, ligne TOTAL."""
    classeur = _classeur("Ventes par agence — premier trimestre 2026")
    feuille = classeur.active
    feuille.title = "Ventes 2026"
    feuille["A1"] = "Ventes par agence — premier trimestre 2026"
    feuille["A1"].font = Font(bold=True, size=14)
    feuille.merge_cells("A1:D1")
    _entete(feuille, 3, ("Agence", "Date", "Référence", "Montant"))
    for rangee in range(24):
        ligne = 4 + rangee
        jour = date(2026, 1, 1) + timedelta(days=rng.randrange(0, 90))
        feuille.cell(row=ligne, column=1, value=AGENCES[rng.randrange(len(AGENCES))])
        # Date écrite en texte : la piège visé.
        feuille.cell(row=ligne, column=2, value=jour.strftime("%d/%m/%Y"))
        feuille.cell(row=ligne, column=3, value=f"CMD-{1000 + rangee:04d}")
        feuille.cell(row=ligne, column=4, value=_montant(rng))
    feuille.cell(row=28, column=1, value="TOTAL").font = Font(bold=True)
    feuille.cell(row=28, column=4, value=round(rng.uniform(40000.0, 60000.0), 2))
    return classeur


def effectifs(rng: random.Random) -> Workbook:
    """Deux niveaux d'en-tête, avec des cellules fusionnées sur chaque niveau."""
    classeur = _classeur("Effectifs par site")
    feuille = classeur.active
    feuille.title = "Effectifs"
    feuille["A1"] = "Site"
    feuille["B1"] = "2025"
    feuille["C1"] = "2025"
    feuille["D1"] = "2026"
    feuille["E1"] = "2026"
    feuille.merge_cells("A1:A2")
    feuille.merge_cells("B1:C1")
    feuille.merge_cells("D1:E1")
    for cellule in ("A1", "B1", "D1"):
        feuille[cellule].font = Font(bold=True)
    _entete(feuille, 2, ("", "Entrées", "Sorties", "Entrées", "Sorties"))
    for rangee in range(20):
        ligne = 3 + rangee
        feuille.cell(row=ligne, column=1, value=AGENCES[rangee % len(AGENCES)])
        for colonne in range(2, 6):
            feuille.cell(row=ligne, column=colonne, value=rng.randrange(0, 25))
    return classeur


def stock(rng: random.Random) -> Workbook:
    """Famille fusionnée sur son bloc d'articles, et une ligne vide entre blocs."""
    classeur = _classeur("Stock par famille")
    feuille = classeur.active
    feuille.title = "Stock"
    _entete(feuille, 1, ("Famille", "Article", "Quantité", "Prix unitaire"))
    ligne = 2
    for famille in FAMILLES:
        debut = ligne
        for article in range(1, 5):
            feuille.cell(row=ligne, column=1, value=famille if article == 1 else None)
            feuille.cell(row=ligne, column=2, value=f"{famille} réf. {article}")
            feuille.cell(row=ligne, column=3, value=rng.randrange(0, 900))
            feuille.cell(row=ligne, column=4, value=round(rng.uniform(0.4, 12.0), 2))
            ligne += 1
        feuille.merge_cells(start_row=debut, start_column=1, end_row=ligne - 1, end_column=1)
        ligne += 1  # ligne vide entre deux familles
    return classeur


def clients(rng: random.Random) -> Workbook:
    """Dates ambiguës écrites en texte et montants tantôt texte, tantôt nombre."""
    classeur = _classeur("Clients et encours")
    feuille = classeur.active
    feuille.title = "Clients"
    _entete(feuille, 1, ("Client", "Inscription", "Encours", "Remise"))
    for rangee in range(30):
        ligne = 2 + rangee
        feuille.cell(row=ligne, column=1, value=f"Client {rangee + 1:02d}")
        # Jour et mois sous 13 : les deux lectures sont possibles.
        feuille.cell(
            row=ligne,
            column=2,
            value=f"{rng.randrange(1, 13):02d}/{rng.randrange(1, 13):02d}/2026",
        )
        montant = round(rng.uniform(120.0, 9800.0), 2)
        if rangee % 3 == 0:
            texte = f"{montant:,.2f}".replace(",", " ").replace(".", ",")
            feuille.cell(row=ligne, column=3, value=texte)
        else:
            feuille.cell(row=ligne, column=3, value=montant)
        feuille.cell(row=ligne, column=4, value=rng.choice((0.0, 0.05, 0.1)))
    return classeur


def notes(rng: random.Random) -> Workbook:
    """Une ligne de moyenne au milieu de chaque matière, une à la fin."""
    classeur = _classeur("Notes par matière")
    feuille = classeur.active
    feuille.title = "Notes"
    _entete(feuille, 1, ("Matière", "Élève", "Note"))
    ligne = 2
    toutes: list[float] = []
    for matiere in MATIERES:
        bloc: list[float] = []
        for eleve in range(1, 6):
            note = round(rng.uniform(6.0, 19.5), 1)
            bloc.append(note)
            feuille.cell(row=ligne, column=1, value=matiere if eleve == 1 else None)
            feuille.cell(row=ligne, column=2, value=f"Élève {eleve:02d}")
            feuille.cell(row=ligne, column=3, value=note)
            ligne += 1
        toutes.extend(bloc)
        feuille.cell(row=ligne, column=2, value=f"Moyenne {matiere.lower()}").font = Font(italic=True)
        feuille.cell(row=ligne, column=3, value=round(sum(bloc) / len(bloc), 2))
        ligne += 1
    feuille.cell(row=ligne, column=2, value="Moyenne générale").font = Font(bold=True)
    feuille.cell(row=ligne, column=3, value=round(sum(toutes) / len(toutes), 2))
    return classeur


def commandes(rng: random.Random) -> Workbook:
    """Trois feuilles : les commandes, une synthèse à libellés, une feuille vide."""
    classeur = _classeur("Commandes et synthèse")
    feuille = classeur.active
    feuille.title = "Commandes"
    _entete(feuille, 1, ("Date", "Client", "Quantité", "Montant HT"))
    for rangee in range(18):
        ligne = 2 + rangee
        feuille.cell(row=ligne, column=1, value=date(2026, 2, 1) + timedelta(days=rangee))
        feuille.cell(row=ligne, column=1).number_format = "DD/MM/YYYY"
        feuille.cell(row=ligne, column=2, value=f"Client {rng.randrange(1, 12):02d}")
        feuille.cell(row=ligne, column=3, value=rng.randrange(1, 40))
        feuille.cell(row=ligne, column=4, value=_montant(rng))

    synthese = classeur.create_sheet("Synthèse")
    synthese["A1"] = "Synthèse des commandes"
    synthese["A1"].font = Font(bold=True, size=14)
    for rangee, client in enumerate(("Client 01", "Client 02", "Client 03"), start=3):
        synthese.cell(row=rangee, column=1, value=client)
        synthese.cell(row=rangee, column=2, value=round(rng.uniform(500.0, 6000.0), 2))

    classeur.create_sheet("Feuille vide")
    return classeur


def salaries(rng: random.Random) -> Workbook:
    """Doublons écrits avec une casse, un accent ou un espace différents."""
    classeur = _classeur("Salariés et salaires")
    feuille = classeur.active
    feuille.title = "Salariés"
    _entete(feuille, 1, ("Nom", "Prénom", "Service", "Salaire brut"))
    noms = ("Dupont", "Martin", "Léger", "Moreau", "Simon")
    for rangee in range(26):
        ligne = 2 + rangee
        nom = noms[rangee % len(noms)]
        if rangee in (7, 15):
            nom = nom.upper()
        elif rangee == 11:
            nom = nom.lower() + " "
        elif rangee == 19:
            nom = "Leger"  # même nom sans accent
        feuille.cell(row=ligne, column=1, value=nom)
        feuille.cell(row=ligne, column=2, value=f"Prénom{rangee + 1:02d}")
        feuille.cell(row=ligne, column=3, value=SERVICES[rangee % len(SERVICES)])
        feuille.cell(row=ligne, column=4, value=round(rng.uniform(1850.0, 4200.0), 2))
    return classeur


def budget(rng: random.Random) -> Workbook:
    """Titre, en-tête ligne 2, colonne vide au milieu, colonnes vides au bord."""
    classeur = _classeur("Budget prévisionnel")
    feuille = classeur.active
    feuille.title = "Budget"
    feuille["A1"] = "Budget prévisionnel 2026"
    feuille["A1"].font = Font(bold=True, size=14)
    _entete(feuille, 2, ("Poste", "Prévu", None, "Réalisé"))  # C reste sans intitulé
    for rangee in range(14):
        ligne = 3 + rangee
        feuille.cell(row=ligne, column=1, value=f"Poste {rangee + 1:02d}")
        feuille.cell(row=ligne, column=2, value=round(rng.uniform(1000.0, 25000.0), 2))
        # la colonne C reste vide
        feuille.cell(row=ligne, column=4, value=round(rng.uniform(1000.0, 25000.0), 2))
    return classeur


def mesures(rng: random.Random) -> Workbook:
    """Colonne de totaux écrite en formules : aucune valeur calculée dans le fichier."""
    classeur = _classeur("Mesures et totaux calculés")
    feuille = classeur.active
    feuille.title = "Mesures"
    _entete(feuille, 1, ("Quantité", "Prix unitaire", "Total"))
    for rangee in range(15):
        ligne = 2 + rangee
        feuille.cell(row=ligne, column=1, value=rng.randrange(1, 60))
        feuille.cell(row=ligne, column=2, value=round(rng.uniform(1.0, 90.0), 2))
        feuille.cell(row=ligne, column=3, value=f"=A{ligne}*B{ligne}")
    return classeur


def interventions(rng: random.Random) -> Workbook:
    """Sous-total au milieu, TOTAL en formule, durées parfois écrites en texte."""
    classeur = _classeur("Interventions et coûts")
    feuille = classeur.active
    feuille.title = "Interventions"
    _entete(feuille, 1, ("Date", "Technicien", "Durée (h)", "Coût"))
    ligne = 2
    for bloc in range(3):
        for _ in range(6):
            feuille.cell(row=ligne, column=1, value=datetime(2026, 3, 1 + ligne))
            feuille.cell(row=ligne, column=1).number_format = "DD/MM/YYYY"
            feuille.cell(row=ligne, column=2, value=TECHNICIENS[rng.randrange(len(TECHNICIENS))])
            duree = round(rng.uniform(0.5, 7.5), 1)
            if bloc == 1:
                feuille.cell(row=ligne, column=3, value=f"{duree:.1f}".replace(".", ","))
            else:
                feuille.cell(row=ligne, column=3, value=duree)
            feuille.cell(row=ligne, column=4, value=round(duree * rng.uniform(45.0, 90.0), 2))
            ligne += 1
        feuille.cell(row=ligne, column=2, value="Sous-total").font = Font(italic=True)
        feuille.cell(row=ligne, column=4, value=round(rng.uniform(1800.0, 3200.0), 2))
        ligne += 1
    feuille.cell(row=ligne, column=2, value="TOTAL").font = Font(bold=True)
    feuille.cell(row=ligne, column=4, value=f"=SUM(D2:D{ligne - 1})")
    return classeur


# Nom de fichier, piège visé, fabrique.
CLASSEURS = (
    ("11-ventes-titre-et-date-texte.xlsx", "titre fusionné, dates en texte, ligne TOTAL", ventes),
    ("12-effectifs-deux-niveaux.xlsx", "en-tête sur deux niveaux, fusions", effectifs),
    ("13-stock-fusions-et-lignes-vides.xlsx", "famille fusionnée, ligne vide entre blocs", stock),
    ("14-clients-dates-ambigues.xlsx", "dates ambiguës, montants texte et nombres mêlés", clients),
    ("15-notes-sous-totaux-au-milieu.xlsx", "moyennes au milieu du tableau, en-tête décalé", notes),
    ("16-commandes-plusieurs-feuilles.xlsx", "trois feuilles dont une vide et une synthèse", commandes),
    ("17-salaries-doublons-et-casse.xlsx", "doublons avec casse, accent et espace", salaries),
    ("18-budget-colonnes-creuses.xlsx", "colonne vide au milieu, sans intitulé", budget),
    ("19-mesures-formules-sans-valeur.xlsx", "totaux en formules sans valeur calculée", mesures),
    ("20-interventions-sous-total.xlsx", "sous-total au milieu, TOTAL en formule, durées en texte", interventions),
)


def _lisez_moi() -> str:
    lignes = [
        "# Dix classeurs d'épreuve, fabriqués",
        "",
        "Ces classeurs sont **inventés**. Ils ne viennent pas de vous et ne comptent pas",
        "comme les fichiers réels de la décision 16 (`etat_phase0.py` compte toujours",
        "5 fichiers réels sur 15).",
        "",
        "Ils vivent dans ce dossier, séparé du kit et du dossier surveillé, parce que",
        "la détection a besoin de pièges connus pour être éprouvée. Chaque fichier porte",
        "dans ses propriétés la phrase qui dit d'où il vient.",
        "",
        "Régénérer les dix fichiers, depuis la racine du dépôt :",
        "",
        "```",
        ".venv/Scripts/python scripts/generer_classeurs.py",
        "```",
        "",
        "La graine est fixe : deux exécutions donnent les mêmes valeurs. Les fichiers",
        "sont ignorés par Git ; seule cette notice est versionnée.",
        "",
        "| Fichier | Piège visé |",
        "|---|---|",
    ]
    for nom, piege, _ in CLASSEURS:
        lignes.append(f"| `{nom}` | {piege} |")
    lignes.extend(
        [
            "",
            "Mesurer la détection sur ce dossier :",
            "",
            "```",
            ".venv/Scripts/python scripts/mesurer_detection.py --dossier corpus/phase-0/classeurs-fabriques",
            ".venv/Scripts/python scripts/inventaire.py --dossier corpus/phase-0/classeurs-fabriques --sortie rapports/inventaire-fabriques.md",
            "```",
            "",
            "Chaque fichier a son gabarit de vérité terrain dans `tests/verite-terrain/`",
            "(`11-…json` à `20-…json`), rempli d'après ce script et non d'après la sortie du",
            "détecteur : la mesure sort en code 0 et compare le détecteur à ce que le script",
            "a écrit.",
            "",
        ]
    )
    return "\n".join(lignes)


def main() -> int:
    SORTIE.mkdir(parents=True, exist_ok=True)
    rng = random.Random(GRAINE)
    for nom, piege, fabrique in CLASSEURS:
        chemin = SORTIE / nom
        classeur = fabrique(rng)
        classeur.save(chemin)
        # Contrôle de relecture : le fichier s'ouvre, ses feuilles sont là.
        relu = load_workbook(chemin, read_only=True)
        feuilles = ", ".join(relu.sheetnames)
        relu.close()
        taille = chemin.stat().st_size
        print(f"{nom:44s} {taille:6d} o  feuilles : {feuilles} — {piege}")
    (SORTIE / "LISEZ-MOI.md").write_text(_lisez_moi(), encoding="utf-8")
    print(f"\n{len(CLASSEURS)} classeurs dans {SORTIE.relative_to(RACINE).as_posix()}")
    print("Notice : LISEZ-MOI.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
