import os, json
from openpyxl import load_workbook

O = os.path.dirname(os.path.abspath(__file__))
ok = []


def chk(cond, msg):
    ok.append((bool(cond), msg))


wb = load_workbook(os.path.join(O, "01-titre-et-commentaire.xlsx"))
ws = wb["Ventes"]
chk(ws.max_row == 20, f"01 max_row={ws.max_row} (attendu 20)")
chk(ws["B6"].value == "Date", f"01 en-tete B6={ws['B6'].value!r}")
chk(all(ws.cell(row=r, column=1).value is None for r in range(7, 19)), "01 colonne A vide sur les donnees")
chk(ws.cell(row=20, column=2).value == "TOTAL", "01 TOTAL en ligne 20")
chk(any(ws.cell(row=r, column=7).value for r in range(7, 19)), "01 colonne G remplie sans en-tete")

wb = load_workbook(os.path.join(O, "02-cellules-fusionnees.xlsx"))
ws = wb["Commandes"]
chk(len(ws.merged_cells.ranges) == 8, f"02 {len(ws.merged_cells.ranges)} fusions (attendu 8)")
chk(ws["D2"].value == "Commandes", "02 en-tete 2e niveau")
vals = [ws.cell(row=r, column=1).value for r in range(3, 15)]
chk(vals == ["Nord", None, None, "Sud", None, None, "Ouest", None, None, "Est", None, None],
    f"02 colonne Region fusionnee: {vals}")

wb = load_workbook(os.path.join(O, "03-dates-en-texte.xlsx"))
ws = wb["Factures"]
col = [ws.cell(row=r, column=1).value for r in range(2, 26)]
chk(sum(1 for v in col if isinstance(v, str)) == 17, f"03 {sum(1 for v in col if isinstance(v, str))} dates en texte (attendu 17)")
chk(sorted(v for v in col if isinstance(v, int)) == [46093, 46096, 46101], "03 3 numeros de serie restes en nombres")
chk(sum(1 for v in col if hasattr(v, "year")) == 4, "03 4 vraies dates Excel")

wb = load_workbook(os.path.join(O, "04-dates-ambigues.xlsx"))
ws = wb["Relevés"]
col = [ws.cell(row=r, column=1).value for r in range(2, 18)]
chk(len(col) == 16 and all(int(v[:2]) <= 12 and int(v[3:5]) <= 12 for v in col), "04 16 dates ambigues")
chk(ws.max_row == 19, f"04 max_row={ws.max_row}")

wb = load_workbook(os.path.join(O, "05-nombres-en-texte.xlsx"))
ws = wb["Montants"]
chk(sum(1 for r in range(2, 16) if isinstance(ws.cell(row=r, column=2).value, str)) == 12,
    "05 montants majoritairement texte")

wb = load_workbook(os.path.join(O, "06-sous-totaux-au-milieu.xlsx"))
ws = wb["Ventes 2026"]
chk(ws.cell(row=23, column=1).value == "Date", "06 en-tete repete ligne 23")
chk(ws.cell(row=7, column=2).value == "Sous-total Nord", "06 sous-total ligne 7")
chk(ws.cell(row=29, column=2).value == "TOTAL GÉNÉRAL", f"06 total ligne 29 -> {ws.cell(row=29, column=2).value!r}")
chk(ws.max_row == 29, f"06 max_row={ws.max_row}")
donnees = [r for r in range(2, 30) if ws.cell(row=r, column=2).value in ("Alice", "Bruno", "Chloé", "David")]
chk(len(donnees) == 20, f"06 {len(donnees)} lignes de donnees reelles (attendu 20)")
somme = round(sum(ws.cell(row=r, column=5).value for r in donnees), 2)
chk(abs(somme - ws.cell(row=29, column=5).value) < 0.01,
    f"06 somme des 20 lignes = {somme} vs total general {ws.cell(row=29, column=5).value}")

wb = load_workbook(os.path.join(O, "07-plusieurs-feuilles.xlsx"))
chk(len(wb.sheetnames) == 5, f"07 feuilles={wb.sheetnames}")
chk(wb["Référentiel"].sheet_state == "hidden", "07 referentiel masque")
chk(wb["Brouillon"].max_row == 1, "07 brouillon vide")

wb = load_workbook(os.path.join(O, "08-doublons-et-casse.xlsx"))
ws = wb["Clients"]
chk(ws.max_row == 21, f"08 max_row={ws.max_row}")

wb = load_workbook(os.path.join(O, "09-colonnes-creuses.xlsx"))
ws = wb["Export large"]
chk(ws.max_column == 35, f"09 max_column={ws.max_column}")
chk(ws.max_row == 303, f"09 max_row={ws.max_row}")
chk(ws.cell(row=3, column=1).value == "Code client", "09 en-tete ligne 3")
chk(ws.cell(row=53, column=6).value == 999999, "09 valeur aberrante 999999")

wb = load_workbook(os.path.join(O, "10-gros-volume.xlsx"), read_only=True)
ws = wb["Transactions"]
chk(ws.max_row == 50001, f"10 max_row={ws.max_row} (attendu 50001)")

man = json.load(open(os.path.join(O, "manifeste.json"), encoding="utf-8"))
chk(len(man["fichiers"]) == 10, "manifeste: 10 fichiers")
chk(len(os.listdir(os.path.join(O, "fiches"))) == 10, "10 fiches presentes")

for good, msg in ok:
    print(("OK   " if good else "ECHEC") + "  " + msg)
print("\n%d verifications, %d echecs" % (len(ok), sum(1 for g, _ in ok if not g)))
