"""Génère le kit de départ du corpus (phase 0) : 10 classeurs Excel imparfaits + fiches.

Données fictives, générées de façon reproductible (graine fixe). Le but n'est pas
d'avoir de "vraies" données mais des pièges réels, contrôlés et documentés.
"""

import json
import os
import random
from datetime import date, timedelta

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter

OUT = os.path.dirname(os.path.abspath(__file__))
FICHES = os.path.join(OUT, "fiches")
os.makedirs(FICHES, exist_ok=True)

random.seed(20261207)

KIT = []


def entetes(ws, row, values, col_start=1):
    for i, v in enumerate(values):
        c = ws.cell(row=row, column=col_start + i, value=v)
        c.font = Font(bold=True)


def enregistre(**kw):
    kw["taille_octets"] = os.path.getsize(os.path.join(OUT, kw["fichier"]))
    KIT.append(kw)


# ---------------------------------------------------------------- 01
def f01():
    wb = Workbook()
    ws = wb.active
    ws.title = "Ventes"
    ws.merge_cells("A1:G1")
    ws["A1"] = "Rapport des ventes — mars 2026"
    ws["A1"].font = Font(bold=True, size=14)
    ws["A1"].alignment = Alignment(horizontal="center")
    ws["B2"] = "Extrait du logiciel de caisse — ne pas diffuser"

    entetes(ws, 6, [None, "Date", "Client", "Produit", "Quantité", "Montant HT", None])

    clients = ["Boulangerie Petit", "SARL Marchand", "Café du Port", "Épicerie Lopez",
               "Traiteur Nadaud", "Boucherie Sanz", "Primeur Kaci", "Pizzeria Roma"]
    produits = ["Farine 25 kg", "Beurre doux 10 kg", "Café grains 5 kg", "Huile 5 L",
                "Sucre 10 kg", "Chocolat noir 5 kg"]
    remarques = ["livré", "relance", "livré", "avoir", "livré", "relance", "livré", ""]
    total = 0
    r = 7
    for i in range(12):
        d = date(2026, 3, 2) + timedelta(days=i * 2)
        q = random.randint(1, 30)
        pu = round(random.uniform(8, 60), 2)
        montant = round(q * pu, 2)
        total += montant
        ws.cell(row=r, column=1, value=None)
        ws.cell(row=r, column=2, value=d).number_format = "DD/MM/YYYY"
        ws.cell(row=r, column=3, value=clients[i % len(clients)])
        ws.cell(row=r, column=4, value=produits[i % len(produits)])
        ws.cell(row=r, column=5, value=q)
        ws.cell(row=r, column=6, value=montant).number_format = "#,##0.00"
        ws.cell(row=r, column=7, value=remarques[i % len(remarques)])
        r += 1
    ws.cell(row=20, column=2, value="TOTAL").font = Font(bold=True)
    c = ws.cell(row=20, column=6, value=round(total, 2))
    c.font = Font(bold=True)
    c.number_format = "#,##0.00"
    for col, w in {"A": 3, "B": 12, "C": 22, "D": 20, "E": 10, "F": 14, "G": 10}.items():
        ws.column_dimensions[col].width = w
    wb.save(os.path.join(OUT, "01-titre-et-commentaire.xlsx"))
    enregistre(
        fichier="01-titre-et-commentaire.xlsx", numero="01", feuille="Ventes",
        entete_ligne=6, donnees_lignes=12,
        piege="Un titre et un commentaire occupent les lignes 1 à 3, la vraie ligne "
              "d'en-tête n'est qu'en ligne 6, la colonne A est vide et la colonne G "
              "contient des données sans intitulé. Une ligne TOTAL ferme le tableau "
              "après une ligne vide.",
        attendu="Détecter l'en-tête en ligne 6, ignorer A et G comme colonnes vides ou "
                "sans nom, proposer les 5 colonnes B à F, signaler la ligne 20 comme "
                "total et non comme donnée. La colonne G sans intitulé doit être "
                "proposée à l'utilisateur, pas écartée en silence.",
        types="Date = date ; Client = texte ; Produit = texte ; Quantité = entier ; "
              "Montant HT = décimal.",
        exclure="Ligne 20 (total) et ligne 19 (vide).",
        anomalies=["lignes 1 à 3 occupées par un titre et un commentaire",
                   "colonne A entièrement vide",
                   "colonne G remplie mais sans en-tête",
                   "ligne 19 vide", "ligne 20 = TOTAL du tableau"],
    )


# ---------------------------------------------------------------- 02
def f02():
    wb = Workbook()
    ws = wb.active
    ws.title = "Commandes"
    ws.merge_cells("A1:A2")
    ws.merge_cells("B1:B2")
    ws.merge_cells("C1:C2")
    ws.merge_cells("D1:E1")
    ws["A1"] = "Région"
    ws["B1"] = "Ville"
    ws["C1"] = "Mois"
    ws["D1"] = "Ventes"
    ws["D2"] = "Commandes"
    ws["E2"] = "CA"
    for ref in ("A1", "B1", "C1", "D1", "D2", "E2"):
        ws[ref].font = Font(bold=True)

    villes = [("Nord", ["Lille", "Roubaix", "Valenciennes"]),
              ("Sud", ["Marseille", "Nice", "Toulon"]),
              ("Ouest", ["Nantes", "Rennes", "Brest"]),
              ("Est", ["Strasbourg", "Metz", "Dijon"])]
    r = 3
    for region, vs in villes:
        ws.merge_cells(start_row=r, start_column=1, end_row=r + 2, end_column=1)
        ws.cell(row=r, column=1, value=region).alignment = Alignment(vertical="center")
        for v in vs:
            ws.cell(row=r, column=2, value=v)
            ws.cell(row=r, column=3, value="2026-03")
            n = random.randint(40, 400)
            ws.cell(row=r, column=4, value=n)
            ws.cell(row=r, column=5, value=round(n * random.uniform(20, 90), 2)).number_format = "#,##0.00"
            r += 1
    wb.save(os.path.join(OUT, "02-cellules-fusionnees.xlsx"))
    enregistre(
        fichier="02-cellules-fusionnees.xlsx", numero="02", feuille="Commandes",
        entete_ligne="1 et 2 (en-tête sur deux niveaux)", donnees_lignes=12,
        piege="En-tête sur deux lignes, dont un groupe fusionné (Ventes / Commandes + CA). "
              "La colonne Région est fusionnée sur trois lignes : la valeur n'existe que "
              "sur la première, les deux suivantes sont vides à la lecture.",
        attendu="Reconstituer un en-tête unique (Région, Ville, Mois, Commandes, CA) et "
                "propager « Nord » aux deux lignes suivantes. Une lecture naïve produit "
                "8 lignes exploitables sur 12 et une colonne Région à moitié vide : "
                "l'application doit le voir et le dire, pas remplir au hasard.",
        types="Région = texte ; Ville = texte ; Mois = texte (AAAA-MM) ; "
              "Commandes = entier ; CA = décimal.",
        exclure="Aucune ligne à exclure, mais les cellules fusionnées doivent être "
                "dépliées avant comptage.",
        anomalies=["en-tête sur deux lignes", "groupe d'en-tête fusionné D1:E1",
                   "4 blocs de cellules fusionnées dans la colonne Région"],
    )


# ---------------------------------------------------------------- 03
def f03():
    wb = Workbook()
    ws = wb.active
    ws.title = "Factures"
    entetes(ws, 1, ["Date", "Facture", "Montant"])
    formats = [
        "14/03/2026", "2026-03-14", "3 mars 2026", "14-03-26",
        date(2026, 3, 14), 46093, "15/03/2026", "2026-03-15",
        "16 mars 2026", date(2026, 3, 16), "17/03/26", 46096,
        "18/03/2026", "2026-03-18", "19-03-2026", date(2026, 3, 19),
        "20 mars 2026", "21/03/2026", 46101, "2026-03-22",
        "23/03/26", date(2026, 3, 23), "24/03/2026", "25 mars 2026",
    ]
    for i, v in enumerate(formats):
        r = i + 2
        c = ws.cell(row=r, column=1, value=v)
        if isinstance(v, str):
            c.number_format = "@"
        elif isinstance(v, date):
            c.number_format = "DD/MM/YYYY"
        else:
            c.number_format = "0"  # numéro de série laissé en nombre, sans format date
        ws.cell(row=r, column=2, value=f"F-2026-{1000 + i}")
        ws.cell(row=r, column=3, value=round(random.uniform(50, 900), 2)).number_format = "#,##0.00"
    wb.save(os.path.join(OUT, "03-dates-en-texte.xlsx"))
    enregistre(
        fichier="03-dates-en-texte.xlsx", numero="03", feuille="Factures",
        entete_ligne=1, donnees_lignes=24,
        piege="La même colonne mélange six écritures de date : texte français, texte "
              "ISO, texte en toutes lettres, texte sur deux chiffres, vraie date Excel, "
              "et numéro de série Excel stocké en nombre (46093).",
        attendu="Convertir les 24 lignes en une date unique, et lister explicitement les "
                "3 numéros de série reconnus comme dates (46093, 46096, 46101) au lieu de "
                "les traiter comme des nombres. Si l'application affiche 46093 dans la "
                "colonne des dates, elle a échoué.",
        types="Date = date ; Facture = texte ; Montant = décimal.",
        exclure="Aucune.",
        anomalies=["6 écritures de dates différentes dans une seule colonne",
                   "3 numéros de série Excel stockés en nombres (46093, 46096, 46101)",
                   "cellules texte et cellules date mélangées dans la même colonne"],
    )


# ---------------------------------------------------------------- 04
def f04():
    wb = Workbook()
    ws = wb.active
    ws.title = "Relevés"
    entetes(ws, 1, ["Date", "Libellé", "Montant"])
    libelles = ["Prélèvement", "Virement reçu", "Frais bancaires", "Paiement CB",
                "Prélèvement", "Virement reçu", "Chèque", "Paiement CB"]
    jours = [(3, 4), (5, 4), (7, 4), (9, 4), (11, 4), (1, 5), (2, 5), (6, 5),
             (8, 5), (10, 5), (12, 5), (2, 6), (4, 6), (6, 6), (9, 6), (11, 6)]
    for i, (j, m) in enumerate(jours):
        r = i + 2
        c = ws.cell(row=r, column=1, value=f"{j:02d}/{m:02d}/2026")
        c.number_format = "@"
        ws.cell(row=r, column=2, value=libelles[i % len(libelles)])
        ws.cell(row=r, column=3, value=round(random.uniform(-800, 1500), 2)).number_format = "#,##0.00"
    # deux dates ISO qui lèvent l'ambiguïté sans la résoudre
    for i, v in enumerate(["2026-07-08", "2026-08-07"]):
        ws.cell(row=18 + i, column=1, value=v).number_format = "@"
        ws.cell(row=18 + i, column=2, value="Virement reçu")
        ws.cell(row=18 + i, column=3, value=1200.00).number_format = "#,##0.00"
    wb.save(os.path.join(OUT, "04-dates-ambigues.xlsx"))
    enregistre(
        fichier="04-dates-ambigues.xlsx", numero="04", feuille="Relevés",
        entete_ligne=1, donnees_lignes=18,
        piege="Toutes les dates sont au format jj/mm/aaaa avec un jour inférieur à 13 : "
              "03/04/2026 peut être le 3 avril ou le 14 mars. Aucune ligne ne permet de "
              "trancher, et les deux dernières lignes sont en ISO sans lien avec les autres.",
        attendu="Ne pas choisir. L'application doit afficher les deux lectures possibles, "
                "expliquer pourquoi elle hésite, et demander à l'utilisateur (une seule "
                "question pour toute la colonne). C'est le cas de test de la règle « le "
                "doute se voit » : décider en silence est une faute, pas une optimisation.",
        types="Date = date (ambiguë jour/mois) ; Libellé = texte ; Montant = décimal signé.",
        exclure="Aucune.",
        anomalies=["16 dates ambiguës jour/mois (jour <= 12)",
                   "2 dates ISO au milieu de la colonne", "montants négatifs légitimes"],
    )


# ---------------------------------------------------------------- 05
def f05():
    wb = Workbook()
    ws = wb.active
    ws.title = "Montants"
    entetes(ws, 1, ["Référence", "Montant", "Remise", "Quantité"])
    montants = ["1 234,56", "987.5", "12 k€", "(1 200,00)", "n/a", "-",
                "1 234,56 €", 1250.5, " 450,00", "NC", "0", "2 000", "±0", ""]
    remises = ["20%", "0,15", "15 %", 0.1, "5%", "-", "0", "0,00", "10 %", "n/a", "25%", 0.2, "", "1"]
    quantites = ["12", "3 unités", 5, "n/d", "8", 12, "12,0", "-", "0", "7 unités", 4, "", "6", "x"]
    for i in range(14):
        r = i + 2
        ws.cell(row=r, column=1, value=f"ART-{200 + i}")
        for col, val in ((2, montants[i]), (3, remises[i]), (4, quantites[i])):
            c = ws.cell(row=r, column=col, value=val)
            if isinstance(val, str):
                c.number_format = "@"
    wb.save(os.path.join(OUT, "05-nombres-en-texte.xlsx"))
    enregistre(
        fichier="05-nombres-en-texte.xlsx", numero="05", feuille="Montants",
        entete_ligne=1, donnees_lignes=14,
        piege="Trois colonnes numériques dont les valeurs sont majoritairement du texte : "
              "espaces insécables, virgule décimale, symboles € et %, « 12 k€ », négatif "
              "comptable « (1 200,00) », « 3 unités », « n/a », « NC », « n/d », tirets, "
              "cellules vides, et deux vrais nombres au milieu.",
        attendu="Proposer un type numérique, puis afficher la liste des 14 valeurs refusées "
                "avec la raison et une action (« convertir », « laisser en texte », "
                "« exclure la ligne »). « 12 k€ » doit être signalé comme ambigu (12 000 ou "
                "12 000 € ? unité non documentée) : proposer, jamais décider. Aucun zéro de "
                "remplacement, aucune ligne supprimée en silence.",
        types="Référence = texte ; Montant = décimal (après correction) ; "
              "Remise = pourcentage ; Quantité = entier.",
        exclure="Aucune ligne par défaut : c'est à l'utilisateur de trancher.",
        anomalies=["montants en texte avec espaces insécables et virgule décimale",
                   "négatif comptable (1 200,00)", "« 12 k€ » (unité non documentée)",
                   "5 valeurs sentinelles : n/a, NC, n/d, -, vide",
                   "« 3 unités », « 7 unités » : nombre et unité dans la même cellule",
                   "cellules texte et nombres réels mélangés"],
    )


# ---------------------------------------------------------------- 06
def f06():
    wb = Workbook()
    ws = wb.active
    ws.title = "Ventes 2026"
    H = ["Date", "Commercial", "Produit", "Quantité", "CA"]
    entetes(ws, 1, H)
    commerciaux = [("Nord", "Alice"), ("Sud", "Bruno"), ("Est", "Chloé"), ("Ouest", "David")]
    produits = ["Article A", "Article B", "Article C", "Article D"]
    r = 2
    total_general = 0
    for zone, commercial in commerciaux[:3]:
        debut = r
        st = 0
        for k in range(5):
            ca = round(random.uniform(200, 2000), 2)
            st += ca
            ws.cell(row=r, column=1, value=date(2026, 4, 1) + timedelta(days=k)).number_format = "DD/MM/YYYY"
            ws.cell(row=r, column=2, value=commercial)
            ws.cell(row=r, column=3, value=produits[k % 4])
            ws.cell(row=r, column=4, value=random.randint(3, 40))
            ws.cell(row=r, column=5, value=ca).number_format = "#,##0.00"
            r += 1
        total_general += st
        c = ws.cell(row=r, column=2, value=f"Sous-total {zone}")
        c.font = Font(bold=True, italic=True)
        ws.cell(row=r, column=5, value=round(st, 2)).font = Font(bold=True)
        r += 2  # sous-total + ligne vide
    # en-tête répété au milieu de la feuille
    entetes(ws, r, H)
    r += 1
    st = 0
    for k in range(5):
        ca = round(random.uniform(200, 2000), 2)
        st += ca
        ws.cell(row=r, column=1, value=date(2026, 4, 1) + timedelta(days=k)).number_format = "DD/MM/YYYY"
        ws.cell(row=r, column=2, value="David")
        ws.cell(row=r, column=3, value=produits[k % 4])
        ws.cell(row=r, column=4, value=random.randint(3, 40))
        ws.cell(row=r, column=5, value=ca).number_format = "#,##0.00"
        r += 1
    total_general += st
    ws.cell(row=r, column=2, value="TOTAL GÉNÉRAL").font = Font(bold=True)
    ws.cell(row=r, column=5, value=round(total_general, 2)).font = Font(bold=True)
    wb.save(os.path.join(OUT, "06-sous-totaux-au-milieu.xlsx"))
    enregistre(
        fichier="06-sous-totaux-au-milieu.xlsx", numero="06", feuille="Ventes 2026",
        entete_ligne=1, donnees_lignes=20,
        piege="Trois sous-totaux insérés entre les blocs de données, une ligne d'en-tête "
              "répétée au milieu de la feuille (ligne 23), des lignes vides de séparation, "
              "et un TOTAL GÉNÉRAL en fin de tableau.",
        attendu="Utiliser les 20 vraies lignes de données et exclure les 4 lignes de "
                "sous-total ou total et la répétition d'en-tête. Le contrôle qui compte : "
                "la somme de la colonne CA des lignes retenues doit égaler le TOTAL "
                "GÉNÉRAL du fichier. Si elle est doublée, des sous-totaux ont été comptés.",
        types="Date = date ; Commercial = texte ; Produit = texte ; "
              "Quantité = entier ; CA = décimal.",
        exclure="Lignes 7, 14, 21 (sous-totaux), 23 (en-tête répété), 29 (total général), "
                "et les lignes vides 8, 15, 22.",
        anomalies=["3 sous-totaux intercalés dans le corps du tableau",
                   "en-tête répété à la ligne 23",
                   "lignes vides entre les blocs", "ligne TOTAL GÉNÉRAL en fin de feuille"],
    )


# ---------------------------------------------------------------- 07
def f07():
    wb = Workbook()
    ws = wb.active
    ws.title = "Données"
    entetes(ws, 1, ["Code", "Libellé", "Famille", "Prix unitaire", "Stock"])
    familles = ["Boisson", "Épicerie", "Frais", "Hygiène"]
    for i in range(10):
        r = i + 2
        ws.cell(row=r, column=1, value=f"P{100 + i}")
        ws.cell(row=r, column=2, value=f"Produit {i + 1}")
        ws.cell(row=r, column=3, value=familles[i % 4])
        ws.cell(row=r, column=4, value=round(random.uniform(1, 40), 2)).number_format = "#,##0.00"
        ws.cell(row=r, column=5, value=random.randint(0, 500))

    tcd = wb.create_sheet("TCD")
    tcd["A1"] = "Tableau croisé — ne pas utiliser comme source"
    entetes(tcd, 3, ["Étiquettes de lignes", "Somme de Stock"])
    for i, f in enumerate(familles):
        tcd.cell(row=4 + i, column=1, value=f)
        tcd.cell(row=4 + i, column=2, value=random.randint(100, 900))
    tcd.cell(row=8, column=1, value="Total général").font = Font(bold=True)
    tcd.cell(row=8, column=2, value=random.randint(900, 1500)).font = Font(bold=True)

    wb.create_sheet("Brouillon")

    notes = wb.create_sheet("Notes")
    notes["A1"] = "À faire avant l'envoi"
    notes["A2"] = "- vérifier les prix avec le fournisseur"
    notes["A3"] = "- le stock de la ligne 5 est faux"
    notes["A4"] = "- ne pas diffuser hors du service"

    ref = wb.create_sheet("Référentiel")
    entetes(ref, 1, ["Code famille", "Libellé"])
    for i, f in enumerate(familles):
        ref.cell(row=2 + i, column=1, value=f"FAM{i + 1}")
        ref.cell(row=2 + i, column=2, value=f)
    ref.sheet_state = "hidden"

    wb.save(os.path.join(OUT, "07-plusieurs-feuilles.xlsx"))
    enregistre(
        fichier="07-plusieurs-feuilles.xlsx", numero="07", feuille="Données",
        entete_ligne=1, donnees_lignes=10,
        piege="Quatre feuilles visibles dont deux qui ne sont pas des données (TCD, Notes) "
              "et une feuille vide (Brouillon), plus une feuille masquée (Référentiel).",
        attendu="Lister les feuilles avec leurs dimensions et leur contenu probable, "
                "proposer « Données » en premier, et ne jamais importer silencieusement "
                "le TCD ni la feuille Notes. Signaler l'existence de la feuille masquée "
                "sans l'ouvrir d'office.",
        types="Code = texte ; Libellé = texte ; Famille = texte ; "
              "Prix unitaire = décimal ; Stock = entier.",
        exclure="Feuilles TCD, Notes, Brouillon et Référentiel : hors périmètre.",
        anomalies=["feuille TCD (agrégats, pas des données)", "feuille Brouillon vide",
                   "feuille Notes en texte libre", "feuille Référentiel masquée"],
    )


# ---------------------------------------------------------------- 08
def f08():
    wb = Workbook()
    ws = wb.active
    ws.title = "Clients"
    entetes(ws, 1, ["Nom", "Email", "Ville", "Inscription", "Dépense"])
    lignes = [
        ("Jean Dupont", "jean.dupont@exemple.fr", "Paris", "12/01/2026", 340.50),
        ("jean dupont ", "JEAN.DUPONT@EXEMPLE.FR", "paris", "12/01/2026", 340.50),
        ("Jean  Dupont", "jean.dupont@exemple.fr", " PARIS ", "12/01/2026", 340.50),
        ("Marie Lambert", "m.lambert@exemple.fr", "Lyon", "03/02/2026", 120.00),
        ("Marie Lambert", "m.lambert@exemple.fr", "Lyon", "03/02/2026", 120.00),
        ("Ahmed Benali", "a.benali@exemple.fr", "Marseille", "18/02/2026", 890.00),
        ("Sofia Rossi", "s.rossi@exemple.fr", "Nice", date(2026, 3, 4), 450.00),
        ("Sofia Rossi", "s.rossi@exemple.fr", "NICE", "04/03/2026", 450.00),
        ("Paul Girard", "p.girard@exemple.fr", "Bordeaux", "21/03/2026", 78.90),
        ("Claire Moreau", "c.moreau@exemple.fr", "Lille", "22/03/2026", 0),
        ("Claire Moreau", "c.moreau@exemple.fr", "Lille", "23/03/2026", 150.00),
        ("Yassine Kaci", "y.kaci@exemple.fr", "Toulouse", "02/04/2026", 620.00),
        ("Emma Schmitt", "e.schmitt@exemple.fr", "Strasbourg", "05/04/2026", 310.00),
        ("Emma Schmitt", "e.schmitt@exemple.fr", "strasbourg ", "05/04/2026", 310.00),
        ("Lucie Faure", "l.faure@exemple.fr", "Nantes", "11/04/2026", 95.00),
        ("Hugo Blanc", "h.blanc@exemple.fr", "Rennes", "12/04/2026", 540.00),
        ("Hugo  Blanc", "h.blanc@exemple.fr", "Rennes", "12/04/2026", 540.00),
        ("Inès Roche", "i.roche@exemple.fr", "Montpellier", "19/04/2026", 210.00),
        ("Thomas Petit", "t.petit@exemple.fr", "Grenoble", "25/04/2026", 130.00),
        ("Thomas Petit", "t.petit@exemple.fr", "Grenoble", "25/04/2026", 130.00),
    ]
    for i, (nom, mail, ville, ins, dep) in enumerate(lignes):
        r = i + 2
        ws.cell(row=r, column=1, value=nom)
        ws.cell(row=r, column=2, value=mail)
        ws.cell(row=r, column=3, value=ville)
        c = ws.cell(row=r, column=4, value=ins)
        c.number_format = "DD/MM/YYYY" if isinstance(ins, date) else "@"
        ws.cell(row=r, column=5, value=dep).number_format = "#,##0.00"
    wb.save(os.path.join(OUT, "08-doublons-et-casse.xlsx"))
    enregistre(
        fichier="08-doublons-et-casse.xlsx", numero="08", feuille="Clients",
        entete_ligne=1, donnees_lignes=20,
        piege="20 lignes pour 13 clients réels : doublons exacts, doublons avec casse "
              "différente, espaces avant et après (y compris insécable), « Jean Dupont » "
              "et « Jean  Dupont » (double espace), deux inscriptions à un jour d'écart.",
        attendu="Signaler 13 clients distincts et 7 doublons probables, en montrant à "
                "chaque fois les deux lignes rapprochées et pourquoi. Ne fusionner aucune "
                "ligne automatiquement : le choix revient à l'utilisateur. Attention, "
                "Claire Moreau et Thomas Petit ne sont pas dans le même cas (dépense "
                "différente / dates différentes).",
        types="Nom = texte ; Email = texte ; Ville = texte ; Inscription = date ; "
              "Dépense = décimal.",
        exclure="Aucune ligne sans décision de l'utilisateur.",
        anomalies=["4 doublons exacts", "3 doublons avec casse ou espaces différents",
                   "double espace dans deux noms", "villes en minuscules ou avec espaces",
                   "une date réelle au milieu de 19 dates en texte"],
    )


# ---------------------------------------------------------------- 09
def f09():
    wb = Workbook()
    ws = wb.active
    ws.title = "Export large"
    ws["A1"] = "Export CRM — périmètre clients actifs"
    ws["A1"].font = Font(bold=True, size=13)

    entetes(ws, 3, ["Code client", "Nom", "Ville", "Segment", "Date ouverture",
                    "Chiffre d'affaires", "Marge", "Commentaire interne",
                    "Téléphone", None] + [f"Colonne {i}" for i in range(11, 36)])

    segments = ["PME", "Grand compte", "Particulier", "Association"]
    for i in range(300):
        r = i + 4
        ws.cell(row=r, column=1, value=f"C{10000 + i}")
        ws.cell(row=r, column=2, value=f"Client {i + 1}")
        ws.cell(row=r, column=3, value=random.choice(["Paris", "Lyon", "Marseille", "Lille"]))
        ws.cell(row=r, column=4, value=segments[i % 4])
        if i % 10 != 0:
            ws.cell(row=r, column=5, value=date(2024, 1, 1) + timedelta(days=i)).number_format = "DD/MM/YYYY"
        if i % 3 != 0:
            ws.cell(row=r, column=6, value=round(random.uniform(0, 90000), 2)).number_format = "#,##0.00"
        if i % 5 != 0:
            ws.cell(row=r, column=7, value=round(random.uniform(-5, 40), 2)).number_format = "0.00"
        if i in (12, 87):
            ws.cell(row=r, column=8, value="à revoir")
        if i % 4 == 0:
            ws.cell(row=r, column=9, value=f"0{i % 9 + 1} {random.randint(10, 99)} {random.randint(10, 99)} {random.randint(10, 99)} {random.randint(10, 99)}")
        ws.cell(row=r, column=10, value=f"note {i}" if i % 7 == 0 else None)

    # valeurs aberrantes dans le chiffre d'affaires
    ws.cell(row=53, column=6, value=999999)
    ws.cell(row=123, column=6, value=-1)
    ws.cell(row=203, column=6, value=0)
    # une seule valeur dans une colonne par ailleurs vide
    ws.cell(row=150, column=20, value="X")

    wb.save(os.path.join(OUT, "09-colonnes-creuses.xlsx"))
    enregistre(
        fichier="09-colonnes-creuses.xlsx", numero="09", feuille="Export large",
        entete_ligne=3, donnees_lignes=300,
        piege="35 colonnes dont 25 quasi vides (une seule valeur dans la colonne 20), "
              "titre en ligne 1, en-tête en ligne 3, colonne 10 sans intitulé, "
              "taux de remplissage très inégal (date 90 %, CA 67 %, marge 80 %), "
              "et trois valeurs aberrantes dans le chiffre d'affaires.",
        attendu="Masquer ou proposer d'écarter les colonnes vides, afficher le taux de "
                "remplissage par colonne, et signaler 999999, -1 et 0 comme valeurs à "
                "vérifier sans les supprimer. Une moyenne calculée avec 999999 est fausse : "
                "c'est exactement ce que l'application doit empêcher de publier sans "
                "avertissement.",
        types="Code client = texte ; Nom = texte ; Ville = texte ; Segment = texte ; "
              "Date ouverture = date ; Chiffre d'affaires = décimal ; Marge = décimal ; "
              "Commentaire interne = texte ; Téléphone = texte ; colonne 10 = texte.",
        exclure="Colonnes 11 à 35 (vides ou à une seule valeur).",
        anomalies=["titre en ligne 1, en-tête en ligne 3", "colonne 10 sans intitulé",
                   "25 colonnes quasi vides", "3 valeurs aberrantes (999999, -1, 0)",
                   "colonnes à remplissage partiel (90 %, 67 %, 80 %)"],
    )


# ---------------------------------------------------------------- 10
def f10():
    wb = Workbook()
    ws = wb.active
    ws.title = "Transactions"
    entetes(ws, 1, ["ID", "Date", "Agence", "Catégorie", "Montant", "Statut"])
    agences = ["Paris 11", "Lyon 2", "Marseille 8", "Lille 1", "Nantes 3"]
    cats = ["Alimentation", "Transport", "Loisir", "Santé", "Maison"]
    statuts = ["validé", "en attente", "rejeté"]
    anom = {1234: "ligne entièrement vide", 20000: "montant en texte",
            31000: "montant en texte (n/a)", 45000: "date en texte",
            40000: "identifiant en double"}
    for i in range(50000):
        r = i + 2
        if i + 1 == 1234:
            continue
        ident = f"TX{i + 1:06d}"
        if i + 1 == 40000:
            ident = "TX039999"  # doublon volontaire
        d = date(2025, 1, 1) + timedelta(days=i % 730)
        montant = round(random.uniform(1, 400), 2)
        if i + 1 == 20000:
            ws.cell(row=r, column=5, value="1 200,00").number_format = "@"
        elif i + 1 == 31000:
            ws.cell(row=r, column=5, value="n/a").number_format = "@"
        else:
            ws.cell(row=r, column=5, value=montant).number_format = "#,##0.00"
        if i + 1 == 45000:
            ws.cell(row=r, column=2, value="15/06/2026").number_format = "@"
        else:
            ws.cell(row=r, column=2, value=d).number_format = "DD/MM/YYYY"
        ws.cell(row=r, column=1, value=ident)
        ws.cell(row=r, column=3, value=agences[i % 5])
        ws.cell(row=r, column=4, value=cats[i % 5])
        ws.cell(row=r, column=6, value=statuts[i % 3])
    wb.save(os.path.join(OUT, "10-gros-volume.xlsx"))
    enregistre(
        fichier="10-gros-volume.xlsx", numero="10", feuille="Transactions",
        entete_ligne=1, donnees_lignes=50000,
        piege="50 000 lignes propres en apparence, avec cinq anomalies noyées : une ligne "
              "entièrement vide, deux montants en texte, une date en texte et un identifiant "
              "dupliqué. Sert au test de performance (analyse initiale, aperçu en moins de "
              "2 secondes).",
        attendu="Traiter les 50 000 lignes sans blocage, retrouver les 5 anomalies et les "
                "citer par leur numéro de ligne. Le nombre de lignes de données attendu est "
                "49 999 (la ligne vide compte comme une ligne du fichier mais pas comme une "
                "donnée) : tout écart doit être expliqué à l'écran.",
        types="ID = texte ; Date = date ; Agence = texte ; Catégorie = texte ; "
              "Montant = décimal ; Statut = texte.",
        exclure="Ligne 1235 (ligne vide).",
        anomalies=["ligne 1235 entièrement vide", "montant en texte ligne 20001",
                   "montant « n/a » ligne 31001", "date en texte ligne 45001",
                   "identifiant dupliqué ligne 40001 (TX039999)"],
    )


# ---------------------------------------------------------------- sorties
def lire_meta(fichier):
    from openpyxl import load_workbook
    wb = load_workbook(os.path.join(OUT, fichier))
    return [(ws.title, ws.max_row, ws.max_column, ws.sheet_state) for ws in wb.worksheets]


def main():
    for f in (f01, f02, f03, f04, f05, f06, f07, f08, f09, f10):
        f()

    manifeste = []
    for m in KIT:
        feuilles = lire_meta(m["fichier"])
        m["feuilles_reelles"] = [{"nom": n, "lignes": r, "colonnes": c, "etat": s}
                                 for n, r, c, s in feuilles]
        manifeste.append(m)

    with open(os.path.join(OUT, "manifeste.json"), "w", encoding="utf-8") as fh:
        json.dump({"genere_le": "2026-12-07", "graine_aleatoire": 20261207,
                   "nature": "Données entièrement fictives, générées pour tester l'import.",
                   "fichiers": manifeste}, fh, ensure_ascii=False, indent=2)

    for m in manifeste:
        lignes = [
            f"# {m['fichier']}",
            "",
            f"- **Feuille à importer :** {m['feuille']}",
            f"- **Ligne d'en-tête :** {m['entete_ligne']}",
            f"- **Lignes de données attendues :** {m['donnees_lignes']}",
            f"- **Feuilles du classeur :** " + ", ".join(
                f"{x['nom']} ({x['lignes']}×{x['colonnes']}{', masquée' if x['etat'] == 'hidden' else ''})"
                for x in m["feuilles_reelles"]),
            "",
            "## Le piège",
            "",
            m["piege"],
            "",
            "## Ce que l'application doit répondre",
            "",
            m["attendu"],
            "",
            "## Vérité terrain de référence",
            "",
            f"- **Types attendus :** {m['types']}",
            f"- **Lignes à exclure :** {m['exclure']}",
            "",
            "> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice",
            "> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre",
            "> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.",
            "",
            "## Anomalies présentes dans le fichier",
            "",
        ] + [f"- {a}" for a in m["anomalies"]] + [
            "",
            "## Ce qui compte pour la validation",
            "",
            "- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.",
            "- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître "
            "à l'écran, avec la ligne concernée.",
            "- En cas de doute non résolvable, l'application pose une question.",
            "",
        ]
        with open(os.path.join(FICHES, m["fichier"].replace(".xlsx", ".md")),
                  "w", encoding="utf-8") as fh:
            fh.write("\n".join(lignes))

    print(f"{len(manifeste)} classeurs + {len(manifeste)} fiches générés dans {OUT}")
    for m in manifeste:
        print(f"  {m['fichier']:<38} {m['donnees_lignes']:>6} lignes  "
              f"{m['taille_octets'] / 1024:>8.1f} Ko")


if __name__ == "__main__":
    main()
