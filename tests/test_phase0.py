#!/usr/bin/env python3
"""Tests de la phase 0 — tâche T0.7.

Une seule commande, aucune dépendance ajoutée pour les tests : la suite
utilise la bibliothèque standard, plus `openpyxl` que le produit exige déjà :

    .venv/Scripts/python -m unittest discover -s tests -v

Ce qui est vérifié :
  1. `/health` répond 200 et renvoie exactement les trois champs attendus.
     L'application est appelée directement (interface ASGI), sans ouvrir de
     port : le test ne dépend ni d'un serveur déjà lancé ni d'un réseau.
  2. L'inventaire, passé sur les dix fichiers du kit, retrouve les pièges
     documentés dans les fiches, et ne modifie aucun fichier du kit.
  3. Aucun fichier du produit ne lit les fiches, le manifeste ni le README
     du kit. Nommer le dossier du kit reste permis : c'est le corpus à
     analyser, et le contrôle de la phase 0 doit compter ses fichiers.

Ce qui n'est pas vérifié ici : la page web (aucun navigateur n'est piloté),
et tout ce qui relève des phases 1 à 5.

Conformité à la règle 1 du message de démarrage : un test a le droit de lire
les fiches et le manifeste. Les attendus sont néanmoins écrits ici, en clair,
plutôt qu'importés du manifeste : une modification du kit ne peut donc pas
rendre le test complice d'une erreur.
"""

from __future__ import annotations

import ast
import asyncio
import datetime
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
KIT = RACINE / "corpus" / "phase-0" / "kit-de-depart"

if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))


# --------------------------------------------------------------------------
# Appel de l'application sans ouvrir de port (aucune dépendance en plus)
# --------------------------------------------------------------------------

def appeler_api(chemin: str, methode: str = "GET") -> tuple[int, dict]:
    from backend.app.main import app

    messages: list[dict] = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    portee = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": methode,
        "scheme": "http",
        "path": chemin,
        "raw_path": chemin.encode("ascii"),
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"127.0.0.1:8000")],
        "client": ("127.0.0.1", 51234),
        "server": ("127.0.0.1", 8000),
    }

    asyncio.run(app(portee, receive, send))

    debut = next((m for m in messages if m["type"] == "http.response.start"), None)
    corps = b"".join(
        m.get("body", b"") for m in messages if m["type"] == "http.response.body"
    )
    statut = debut["status"] if debut else 0
    return statut, json.loads(corps or b"null")


class TestPointDeControle(unittest.TestCase):
    """T0.4 / T0.5 : le serveur dit qu'il va bien, et seulement cela."""

    def test_health_repond_200(self):
        statut, _ = appeler_api("/health")
        self.assertEqual(statut, 200)

    def test_health_renvoie_les_trois_champs_attendus(self):
        _, corps = appeler_api("/health")
        self.assertEqual(
            corps,
            {"statut": "ok", "service": "dashboard-excel-api", "version": "0.1.0"},
        )

    def test_health_ne_divulgue_aucun_chemin(self):
        """Une réponse HTTP, même locale, ne doit pas décrire la machine.

        On regarde les valeurs, pas la sérialisation JSON (ses deux-points et
        ses guillemets sont de la syntaxe, pas une fuite).
        """
        _, corps = appeler_api("/health")
        for cle, valeur in corps.items():
            for interdit in ("\\", "/", ":"):
                self.assertNotIn(
                    interdit, str(valeur), msg=f"Le champ « {cle} » décrit un chemin."
                )


# --------------------------------------------------------------------------
# Inventaire : les pièges du kit doivent être retrouvés
# --------------------------------------------------------------------------

def empreintes(dossier: Path) -> dict[str, str]:
    """Empreintes des fichiers du dossier, verrous d'Excel exclus.

    Un classeur laissé ouvert dans Excel fait apparaître à côté de lui un
    fichier `~$…xlsx` que Windows interdit de lire. Ce n'est pas un fichier du
    kit : le compter ferait échouer la comparaison pour une raison qui ne dit
    rien du corpus.
    """
    resultat = {}
    for fichier in sorted(dossier.rglob("*")):
        if fichier.is_file() and not fichier.name.startswith("~$"):
            resultat[str(fichier.relative_to(dossier))] = hashlib.sha256(
                fichier.read_bytes()
            ).hexdigest()
    return resultat


def section_du_rapport(rapport: str, nom_fichier: str) -> str:
    """Extrait la partie du rapport consacrée à un fichier."""
    marqueur = f"## {nom_fichier}"
    debut = rapport.find(marqueur)
    if debut == -1:
        raise AssertionError(f"Aucune section « {nom_fichier} » dans le rapport.")
    suivant = rapport.find("\n## ", debut + len(marqueur))
    return rapport[debut : suivant if suivant != -1 else len(rapport)]


class TestInventaireSurLeKit(unittest.TestCase):
    """T0.6 : le diagnostic retrouve les cinq pièges, sans rien corriger."""

    @classmethod
    def setUpClass(cls):
        cls.avant = empreintes(KIT)
        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        sortie = Path(cls.dossier_temporaire.name) / "inventaire.md"

        environnement = dict(os.environ, PYTHONIOENCODING="utf-8")
        cls.execution = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "inventaire.py"),
                "--dossier",
                str(KIT),
                "--sortie",
                str(sortie),
            ],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=environnement,
            timeout=300,
        )
        cls.rapport = sortie.read_text(encoding="utf-8") if sortie.exists() else ""
        cls.apres = empreintes(KIT)

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def test_inventaire_se_termine_sans_erreur(self):
        self.assertEqual(
            self.execution.returncode,
            0,
            msg=f"Sortie d'erreur :\n{self.execution.stderr[-3000:]}",
        )
        self.assertTrue(self.rapport, "Le rapport n'a pas été écrit.")

    def test_kit_01_entete_en_ligne_6_et_ligne_total(self):
        section = section_du_rapport(self.rapport, "01-titre-et-commentaire.xlsx")
        self.assertIn("en-tête ligne 6 (fiable)", section)
        self.assertIn("1 vide(s)", section)
        self.assertIn("1 total/sous-total", section)
        self.assertIn("« TOTAL »", section)

    def test_kit_02_quatre_regions_sur_douze_cellules(self):
        section = section_du_rapport(self.rapport, "02-cellules-fusionnees.xlsx")
        self.assertIn("4 valeur(s) distincte(s) après dépliage", section)
        self.assertIn("deux niveaux", section)
        self.assertIn("12 lignes retenues", section)

    def test_kit_06_trois_sous_totaux_et_entete_repete(self):
        section = section_du_rapport(self.rapport, "06-sous-totaux-au-milieu.xlsx")
        for attendu in ("7 « Sous-total Nord »", "14 « Sous-total Sud »", "21 « Sous-total Est »"):
            self.assertIn(attendu, section)
        self.assertIn("29 « TOTAL GÉNÉRAL »", section)
        self.assertIn("ligne(s) 23", section)

    def test_kit_07_feuille_masquee(self):
        section = section_du_rapport(self.rapport, "07-plusieurs-feuilles.xlsx")
        self.assertIn("Référentiel » — masquée", section)

    def test_kit_10_gros_volume(self):
        section = section_du_rapport(self.rapport, "10-gros-volume.xlsx")
        self.assertIn("49 999", section)

    def test_inventaire_ne_modifie_aucun_fichier_du_kit(self):
        self.assertEqual(
            self.avant,
            self.apres,
            msg="Le kit a changé : l'inventaire ne doit jamais écrire dans le dossier analysé.",
        )


# --------------------------------------------------------------------------
# Le produit ignore le kit
# --------------------------------------------------------------------------

def chaines_de_code_python(fichier: Path) -> list[str]:
    """Chaînes d'un module Python, docstrings exclues.

    Une phrase de documentation n'est pas une lecture : le produit a le droit
    d'expliquer qu'il ne lit pas le kit. Une chaîne utilisée par le code, elle,
    est une vraie utilisation.
    """
    arbre = ast.parse(fichier.read_text(encoding="utf-8", errors="replace"))
    docstrings: set[int] = set()
    for noeud in ast.walk(arbre):
        corps = getattr(noeud, "body", None)
        if (
            isinstance(noeud, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and corps
            and isinstance(corps[0], ast.Expr)
            and isinstance(corps[0].value, ast.Constant)
            and isinstance(corps[0].value.value, str)
        ):
            docstrings.add(id(corps[0].value))
    return [
        noeud.value
        for noeud in ast.walk(arbre)
        if isinstance(noeud, ast.Constant)
        and isinstance(noeud.value, str)
        and id(noeud) not in docstrings
    ]


def texte_sans_commentaires(fichier: Path) -> str:
    """Contenu d'un fichier non-Python, commentaires retirés."""
    source = fichier.read_text(encoding="utf-8", errors="replace")
    source = re.sub(r"/\*.*?\*/", "", source, flags=re.S)
    return re.sub(r"(?m)//.*$", "", source)


class TestAucunCodeDuProduitNeLitLeKit(unittest.TestCase):
    """Règle 1 : le produit analyse les classeurs, il ne lit pas les réponses.

    Ce qui est interdit, c'est de lire les réponses : le manifeste, les fiches,
    le README. Le dossier du kit, lui, peut être nommé — c'est le corpus à
    analyser, et le contrôle de la phase 0 doit compter ses dix fichiers.

    On cherche dans le CODE, jamais dans la documentation : le mode d'emploi de
    l'inventaire cite `kit-de-depart` en exemple, ce qui est une phrase, pas une
    lecture.
    """

    # Réponses du kit : interdites partout, y compris dans les outils.
    INTERDITS = ("manifeste.json", "README.md", "fiches/", "fiches\\")
    # Le produit lui-même n'a aucune raison de nommer le dossier du kit.
    INTERDITS_PRODUIT = INTERDITS + ("kit-de-depart",)
    DOSSIERS_DU_PRODUIT = ("backend", "frontend/app", "scripts")
    DOSSIERS_SANS_LE_KIT = ("backend/", "frontend/app/")

    def fichiers_du_produit(self) -> list[Path]:
        trouves: list[Path] = []
        for dossier in self.DOSSIERS_DU_PRODUIT:
            racine = RACINE / dossier
            if not racine.exists():
                continue
            for fichier in racine.rglob("*"):
                if not fichier.is_file():
                    continue
                if any(part in {"node_modules", "__pycache__", ".next"} for part in fichier.parts):
                    continue
                if fichier.suffix.lower() not in {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".json", ".css"}:
                    continue
                trouves.append(fichier)
        return trouves

    def test_le_balayage_couvre_bien_des_fichiers(self):
        """Un balayage qui ne trouve aucun fichier ne prouve rien."""
        self.assertGreater(len(self.fichiers_du_produit()), 5)

    def interdits_pour(self, fichier: Path) -> tuple[str, ...]:
        relatif = fichier.relative_to(RACINE).as_posix()
        if relatif.startswith(self.DOSSIERS_SANS_LE_KIT):
            return self.INTERDITS_PRODUIT
        return self.INTERDITS

    def test_aucune_reference_au_kit(self):
        coupables = []
        for fichier in self.fichiers_du_produit():
            if fichier.suffix == ".py":
                textes = chaines_de_code_python(fichier)
            else:
                textes = [texte_sans_commentaires(fichier)]

            for texte in textes:
                for interdit in self.interdits_pour(fichier):
                    if interdit in texte:
                        coupables.append(f"{fichier.relative_to(RACINE)} contient « {interdit} »")

        self.assertEqual(coupables, [], msg="\n".join(coupables))


# --------------------------------------------------------------------------
# Lecture du CSV
# --------------------------------------------------------------------------

class TestLectureCsv(unittest.TestCase):
    """Un CSV est lu sans dépendance, et son séparateur comme son encodage sont
    affichés au lieu d'être décidés en silence."""

    @classmethod
    def setUpClass(cls):
        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        base = Path(cls.dossier_temporaire.name)

        # Virgule + utf-8, avec des accents qui rendent l'encodage décisif.
        (base / "a-utf8-virgule.csv").write_bytes(
            "Date,Client,Montant\n"
            "05/01/2026,Élodie,12.50\n"
            "06/01/2026,Durand,40.00\n".encode("utf-8")
        )
        # Point-virgule + cp1252, comme un export Excel français.
        (base / "b-cp1252-point-virgule.csv").write_bytes(
            "Date;Ville;Montant\n"
            "05/01/2026;Nîmes;12,50\n"
            "06/01/2026;Besançon;40,00\n".encode("cp1252")
        )
        # Purement ASCII : l'encodage n'est pas décisif, le rapport doit le dire.
        (base / "c-ascii.csv").write_bytes(b"Nom,Quantite\nChaise,3\nTable,1\n")
        # Virgule réelle, mais des points-virgules à l'intérieur des guillemets :
        # un comptage naïf les prendrait pour des séparateurs.
        (base / "d-guillemets.csv").write_bytes(
            'Produit,Note\n"Chaise;bois",3\n"Table;verre",1\n'.encode("utf-8")
        )
        # Séparateur présent sur toutes les lignes, mais largeurs différentes :
        # 2, 2, 1 puis 3 champs. Ce n'est pas un fichier « régulier ».
        (base / "e-irregulier.csv").write_bytes(
            b"Nom,Quantite,Prix\nChaise,3,45\nTable,1\nLampe,2,19,9\n"
        )

        sortie = base / "rapport.md"
        cls.execution = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "inventaire.py"),
                "--dossier",
                str(base),
                "--sortie",
                str(sortie),
            ],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )
        cls.rapport = sortie.read_text(encoding="utf-8") if sortie.exists() else ""

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def section(self, nom: str) -> str:
        return section_du_rapport(self.rapport, nom)

    def test_les_trois_csv_sont_lus_sans_erreur(self):
        self.assertEqual(
            self.execution.returncode,
            0,
            msg=f"Sortie d'erreur :\n{self.execution.stderr[-3000:]}",
        )
        for nom in ("a-utf8-virgule.csv", "b-cp1252-point-virgule.csv", "c-ascii.csv"):
            self.assertIn(nom, self.rapport)

    def test_separateur_virgule_detecte(self):
        self.assertIn("séparateur « , »", self.section("a-utf8-virgule.csv"))

    def test_encodage_utf8_detecte(self):
        self.assertIn("encodage « utf-8 »", self.section("a-utf8-virgule.csv"))

    def test_point_virgule_et_cp1252_detectes(self):
        section = self.section("b-cp1252-point-virgule.csv")
        self.assertIn("séparateur « ; »", section)
        self.assertIn("encodage « cp1252 »", section)

    def test_ascii_signale_que_l_encodage_n_est_pas_decisif(self):
        self.assertIn("le choix n'est donc pas décisif", self.section("c-ascii.csv"))

    def test_les_types_sont_annonces_comme_deduits(self):
        self.assertIn("aucun type déclaré", self.section("a-utf8-virgule.csv"))

    def test_separateur_entre_guillemets_n_est_pas_compte(self):
        section = self.section("d-guillemets.csv")
        self.assertIn("séparateur « , »", section)
        self.assertIn("2 champ(s) par ligne", section)

    def test_largeurs_differentes_ne_sont_pas_annoncees_regulieres(self):
        """Un séparateur partout ne suffit pas : la largeur des lignes compte.

        Sans la constance du nombre de champs, un fichier aux lignes de
        largeurs différentes sortait « régulier » — une affirmation fausse.
        """
        section = self.section("e-irregulier.csv")
        self.assertIn("séparateur « , »", section)
        self.assertIn("irrégulier, à vérifier", section)
        # Les deux lignes de 2 virgules donnent 3 champs ; les deux autres,
        # 1 et 3 virgules, en donnent 2 et 4. Le plus fréquent est donc 3.
        self.assertIn("3 champ(s) sur 2 des 4 ligne(s)", section)
        self.assertNotIn("(régulier)", section)


class TestFormulesSansValeurCalculee(unittest.TestCase):
    """Une formule sans valeur enregistrée n'est pas une cellule vide.

    `openpyxl` en `data_only=True` ne rend que la valeur mise en cache par
    Excel. Un classeur écrit par un script n'en a aucune : toutes ses formules
    arrivaient comme des cellules vides, et le rapport affirmait « entièrement
    vide » sur une colonne qui contient des formules. C'est exactement
    l'affirmation fausse que la règle du projet interdit.
    """

    @classmethod
    def setUpClass(cls):
        from openpyxl import Workbook

        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        base = Path(cls.dossier_temporaire.name)

        classeur = Workbook()
        feuille = classeur.active
        feuille.title = "Ventes"
        feuille.append(["Produit", "Quantite", "Prix", "Total"])
        feuille.append(["Chaise", 3, 45, "=B2*C2"])
        feuille.append(["Table", 1, 30, "=B3*C3"])
        feuille.append(["Lampe", 2, 19, "=B4*C4"])
        # Cette ligne ne contient qu'une formule : sans la distinction entre
        # « vide » et « pas encore calculé », elle serait comptée comme une
        # ligne vide et disparaîtrait des données retenues.
        feuille.append([None, None, None, "=SUM(D2:D4)"])
        chemin = base / "formules-sans-valeur.xlsx"
        classeur.save(chemin)

        # Excel enregistre, pour chaque formule, la valeur qu'il a calculée.
        # openpyxl ne sait pas l'écrire : on l'injecte dans le XML pour
        # vérifier qu'une formule DÉJÀ calculée n'est pas signalée. Sans cela,
        # chaque classeur réel — donc chaque formule — serait en alerte.
        with zipfile.ZipFile(chemin) as archive:
            entrees = {nom: archive.read(nom) for nom in archive.namelist()}
        feuille_xml = "xl/worksheets/sheet1.xml"
        # openpyxl écrit `<f>B2*C2</f><v />` : la balise de valeur existe mais
        # reste vide. On la remplit comme le ferait Excel après un calcul.
        entrees[feuille_xml] = entrees[feuille_xml].replace(
            b"<f>B2*C2</f><v />", b"<f>B2*C2</f><v>135</v>"
        )
        with zipfile.ZipFile(chemin, "w", zipfile.ZIP_DEFLATED) as archive:
            for nom, contenu in entrees.items():
                archive.writestr(nom, contenu)

        sortie = base / "rapport.md"
        cls.execution = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "inventaire.py"),
                "--dossier",
                str(base),
                "--sortie",
                str(sortie),
            ],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )
        cls.rapport = sortie.read_text(encoding="utf-8") if sortie.exists() else ""

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def section(self) -> str:
        return section_du_rapport(self.rapport, "formules-sans-valeur.xlsx")

    def test_le_classeur_est_lu_sans_erreur(self):
        self.assertEqual(
            self.execution.returncode,
            0,
            msg=f"Sortie d'erreur :\n{self.execution.stderr[-3000:]}",
        )
        self.assertIn("## formules-sans-valeur.xlsx", self.rapport)
        self.assertNotIn("Lecture impossible", self.section())

    def test_les_formules_sans_valeur_sont_signalees(self):
        section = self.section()
        # D2 a une valeur en cache : elle est connue, donc pas signalée.
        # Restent D3, D4 (une formule par ligne) et D5 (la somme).
        self.assertIn("3 cellule(s) de formule sans valeur calculée", section)
        self.assertIn("D3", section)
        self.assertIn("recalculer", section)
        self.assertNotIn("D2", section)

    def test_la_colonne_n_est_pas_annoncee_vide(self):
        section = self.section()
        self.assertNotIn("entièrement vide", section)
        # La complétude ne porte que sur les valeurs connues : D2 est calculée,
        # les trois autres non. Sans cela, la colonne sortirait à 25 % de
        # remplissage, comme si trois cellules étaient réellement vides.
        self.assertIn("100 % (1/1 connues)", section)

    def test_la_ligne_de_formule_n_est_pas_comptee_comme_vide(self):
        self.assertNotIn("1 vide(s)", self.section())


class TestSystemeDeDates1904(unittest.TestCase):
    """Un classeur en système 1904 décale ses dates de quatre ans, sans erreur.

    Excel pour Mac comptait les dates depuis le 1er janvier 1904. Ce choix est
    enregistré dans le classeur (`date1904="1"`) et rien d'autre ne le trahit :
    un outil qui ignore ce drapeau relit les mêmes nombres avec 1 462 jours de
    plus. Le rapport doit le dire avant que quiconque calcule dessus.
    """

    @classmethod
    def setUpClass(cls):
        from openpyxl import Workbook

        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        base = Path(cls.dossier_temporaire.name)

        def ecrire(nom: str) -> Path:
            classeur = Workbook()
            feuille = classeur.active
            feuille.title = "Ventes"
            feuille.append(["Date", "Montant"])
            feuille.append([datetime.date(2026, 1, 5), 10])
            feuille.append([datetime.date(2026, 2, 3), 20])
            chemin = base / nom
            classeur.save(chemin)
            return chemin

        ecrire("dates-1900.xlsx")
        mac = ecrire("dates-1904.xlsx")

        # openpyxl écrit `<workbookPr />` : c'est là qu'Excel range le drapeau
        # du système de dates. On l'ajoute comme le ferait un classeur Mac,
        # sans toucher aux valeurs des cellules.
        with zipfile.ZipFile(mac) as archive:
            entrees = {nom: archive.read(nom) for nom in archive.namelist()}
        entrees["xl/workbook.xml"] = entrees["xl/workbook.xml"].replace(
            b"<workbookPr />", b'<workbookPr date1904="1" />'
        )
        with zipfile.ZipFile(mac, "w", zipfile.ZIP_DEFLATED) as archive:
            for nom, contenu in entrees.items():
                archive.writestr(nom, contenu)

        sortie = base / "rapport.md"
        cls.execution = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "inventaire.py"),
                "--dossier",
                str(base),
                "--sortie",
                str(sortie),
            ],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )
        cls.rapport = sortie.read_text(encoding="utf-8") if sortie.exists() else ""

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def section(self, nom: str) -> str:
        return section_du_rapport(self.rapport, nom)

    def test_le_classeur_1904_est_signale(self):
        self.assertEqual(
            self.execution.returncode,
            0,
            msg=f"Sortie d'erreur :\n{self.execution.stderr[-3000:]}",
        )
        section = self.section("dates-1904.xlsx")
        self.assertIn("système de dates 1904", section)
        self.assertIn("1 462 jours", section)
        self.assertIn("quatre ans plus tard", section)
        self.assertIn("sans aucune erreur visible", section)

    def test_le_classeur_ordinaire_n_est_pas_signale(self):
        """Sans le drapeau, aucune alerte : le signal ne doit pas être permanent."""
        self.assertNotIn("1904", self.section("dates-1900.xlsx"))


class TestAucunCheminAbsoluDansLeRapport(unittest.TestCase):
    """Un rapport se partage : il ne doit pas décrire la machine.

    Le dossier analysé est ici hors du dépôt, cas où le rapport recopiait le
    chemin complet (`C:\\Users\\...`) : nom d'utilisateur, arborescence et
    lettre de lecteur partaient dans un document destiné à être relu ailleurs.
    """

    @classmethod
    def setUpClass(cls):
        from openpyxl import Workbook

        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        parent = Path(cls.dossier_temporaire.name)
        depot = parent / "depot-hors-depot"
        depot.mkdir()

        classeur = Workbook()
        feuille = classeur.active
        feuille.title = "Ventes"
        feuille.append(["Date", "Montant"])
        feuille.append([datetime.date(2026, 1, 5), 10])
        classeur.save(depot / "hors-depot.xlsx")

        sortie = parent / "rapport.md"
        cls.execution = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "inventaire.py"),
                "--dossier",
                str(depot),
                "--sortie",
                str(sortie),
            ],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )
        cls.rapport = sortie.read_text(encoding="utf-8") if sortie.exists() else ""
        cls.depot = depot

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def test_le_rapport_est_ecrit(self):
        self.assertEqual(
            self.execution.returncode,
            0,
            msg=f"Sortie d'erreur :\n{self.execution.stderr[-3000:]}",
        )
        self.assertIn("## hors-depot.xlsx", self.rapport)

    def test_aucun_chemin_absolu_du_dossier_analyse(self):
        self.assertNotIn(str(self.depot), self.rapport)

    def test_aucune_lettre_de_lecteur_ni_racine_unix(self):
        # `C:\`, `D:/`, etc. et les chemins POSIX absolus d'un dossier personnel.
        self.assertNotRegex(self.rapport, r"[A-Za-z]:[\\/]")
        self.assertNotRegex(self.rapport, r"(^|[\s`(])/(home|Users|tmp)/")

    def test_le_fichier_reste_identifiable(self):
        self.assertIn("`hors-depot.xlsx` —", self.rapport)


class TestLignesEtColonnesMasquees(unittest.TestCase):
    """Une ligne ou une colonne masquée cache des données sans erreur.

    `openpyxl` lit quand même ces valeurs : elles sont donc dans l'analyse,
    alors qu'un lecteur du classeur ne les voit pas. Le rapport doit le dire
    et préciser qu'elles restent comptées, sinon on croirait qu'elles
    n'existent pas.
    """

    @classmethod
    def setUpClass(cls):
        from openpyxl import Workbook

        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        base = Path(cls.dossier_temporaire.name)

        masque = Workbook()
        feuille = masque.active
        feuille.title = "Ventes"
        feuille.append(["Date", "Montant", "Commentaire"])
        feuille.append([datetime.date(2026, 1, 5), 10, "visible"])
        feuille.append([datetime.date(2026, 1, 6), 20, "visible"])
        # Cette ligne porte une donnée réelle, simplement cachée à l'affichage.
        feuille.append([datetime.date(2026, 1, 7), 999, "ligne masquee"])
        feuille.row_dimensions[4].hidden = True
        feuille.column_dimensions["C"].hidden = True
        masque.save(base / "masque.xlsx")

        temoin = Workbook()
        feuille = temoin.active
        feuille.title = "Ventes"
        feuille.append(["Date", "Montant", "Commentaire"])
        feuille.append([datetime.date(2026, 1, 5), 10, "visible"])
        feuille.append([datetime.date(2026, 1, 6), 20, "visible"])
        feuille.append([datetime.date(2026, 1, 7), 999, "visible"])
        temoin.save(base / "temoin.xlsx")

        # Feuille entièrement masquée : c'est l'autre façon de cacher, et la
        # synthèse ne doit pas la confondre avec une ligne ou une colonne.
        cachee = Workbook()
        feuille = cachee.active
        feuille.title = "Ventes"
        feuille.append(["Date", "Montant"])
        feuille.append([datetime.date(2026, 1, 5), 10])
        referentiel = cachee.create_sheet("Referentiel")
        referentiel.append(["Code", "Libelle"])
        referentiel.append(["A1", "Chaise"])
        referentiel.sheet_state = "hidden"
        cachee.save(base / "feuille-cachee.xlsx")

        sortie = base / "rapport.md"
        cls.execution = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "inventaire.py"),
                "--dossier",
                str(base),
                "--sortie",
                str(sortie),
            ],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )
        cls.rapport = sortie.read_text(encoding="utf-8") if sortie.exists() else ""

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def section(self, nom: str) -> str:
        return section_du_rapport(self.rapport, nom)

    def test_les_lignes_et_colonnes_masquees_sont_signalees(self):
        self.assertEqual(
            self.execution.returncode,
            0,
            msg=f"Sortie d'erreur :\n{self.execution.stderr[-3000:]}",
        )
        section = self.section("masque.xlsx")
        self.assertIn("lignes ou colonnes masquées", section)
        self.assertIn("1 ligne(s) : 4", section)
        self.assertIn("1 colonne(s) : C", section)

    def test_le_rapport_dit_que_les_valeurs_restent_comptees(self):
        """Masquer n'efface pas : le dire évite de croire la donnée absente."""
        section = self.section("masque.xlsx")
        self.assertIn("restent comptées", section)
        # La ligne 4 est bien dans les lignes retenues : son contenu est lu.
        self.assertIn("3 lignes retenues", section)

    def test_un_classeur_sans_masquage_n_est_pas_signale(self):
        self.assertNotIn("masquées", self.section("temoin.xlsx"))

    def synthese(self, nom: str) -> str:
        prefixe = f"| `{nom}` |"
        for ligne in self.rapport.splitlines():
            if ligne.startswith(prefixe):
                return ligne
        raise AssertionError(f"Aucune ligne de synthèse pour {nom}.")

    def test_la_synthese_nomme_chaque_type_de_masquage(self):
        """L'ancienne colonne « Masquées » annonçait plus qu'elle ne comptait."""
        entete = next(
            ligne for ligne in self.rapport.splitlines() if ligne.startswith("| Fichier |")
        )
        self.assertIn("| Feuilles masquées |", entete)
        self.assertIn("| Lignes/colonnes masquées |", entete)
        self.assertNotIn("| Masquées |", entete)

    def test_la_synthese_compte_les_lignes_et_colonnes_masquees(self):
        self.assertIn(
            "| 1 | 0 | 1 ligne(s) et 1 colonne(s) |",
            self.synthese("masque.xlsx"),
        )
        self.assertIn("| 1 | 0 | — |", self.synthese("temoin.xlsx"))

    def test_la_synthese_ne_confond_pas_feuille_et_contenu(self):
        self.assertIn("| 2 | 1 | — |", self.synthese("feuille-cachee.xlsx"))


class TestVerrouExcelIgnore(unittest.TestCase):
    """Un classeur ouvert dans Excel ne doit pas faire tomber la suite.

    Excel pose à côté du classeur un fichier de verrou `~$…xlsx`, que Windows
    refuse de lire tant qu'Excel le tient. Ce n'est pas un classeur : ni
    l'inventaire ni la comparaison d'empreintes ne doivent le traiter comme tel.
    """

    @classmethod
    def setUpClass(cls):
        from openpyxl import Workbook

        cls.dossier_temporaire = tempfile.TemporaryDirectory()
        base = Path(cls.dossier_temporaire.name)

        classeur = Workbook()
        feuille = classeur.active
        feuille.title = "Ventes"
        feuille.append(["Produit", "Quantite"])
        feuille.append(["Chaise", 3])
        classeur.save(base / "ouvert.xlsx")

        # Même nom et même extension qu'un classeur, contenu d'un verrou :
        # ce n'est pas un zip, la lecture échouerait si on l'analysait.
        (base / "~$ouvert.xlsx").write_bytes(b"verrou Excel, pas un classeur")

        cls.base = base
        sortie = base / "rapport.md"
        cls.execution = subprocess.run(
            [
                sys.executable,
                str(RACINE / "scripts" / "inventaire.py"),
                "--dossier",
                str(base),
                "--sortie",
                str(sortie),
            ],
            cwd=str(RACINE),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=dict(os.environ, PYTHONIOENCODING="utf-8"),
            timeout=120,
        )
        cls.rapport = sortie.read_text(encoding="utf-8") if sortie.exists() else ""

    @classmethod
    def tearDownClass(cls):
        cls.dossier_temporaire.cleanup()

    def test_l_inventaire_ne_prend_pas_le_verrou_pour_un_classeur(self):
        self.assertEqual(
            self.execution.returncode,
            0,
            msg=f"Sortie d'erreur :\n{self.execution.stderr[-3000:]}",
        )
        self.assertNotIn("~$", self.rapport)

    def test_les_empreintes_ignorent_le_verrou(self):
        resultat = empreintes(self.base)
        self.assertIn("ouvert.xlsx", resultat)
        self.assertNotIn("~$ouvert.xlsx", resultat)


class TestFichierNonLuSignale(unittest.TestCase):
    """Un fichier déposé que rien ne sait lire est nommé, et jamais compté.

    Le `.xls` (format 97-2003) se dépose comme les autres, mais l'inventaire
    ne le lit pas. Le contrôle d'état doit le dire : sans cela, l'utilisateur
    qui a déposé cinq fichiers voit « 4 fichier(s) réel(s) » sans explication.
    """

    def setUp(self):
        dossier_temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(dossier_temporaire.cleanup)
        self.base = Path(dossier_temporaire.name)
        # Le contenu n'est jamais lu : seule l'extension est regardée ici.
        (self.base / "vieux.xls").write_bytes(b"extension seule, contenu quelconque")
        (self.base / "recent.xlsx").write_bytes(b"extension seule, contenu quelconque")

    def module_etat(self):
        specification = importlib.util.spec_from_file_location(
            "etat_phase0", RACINE / "scripts" / "etat_phase0.py"
        )
        module = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(module)
        return module

    def test_une_fiche_markdown_n_est_pas_un_fichier_inattendu(self):
        # Les fiches vivent à côté des classeurs : ce sont des documents, pas
        # des données, et le contrôle d'état ne doit pas les signaler.
        (self.base / "PANNES.md").write_text("# fiche", encoding="utf-8")
        module = self.module_etat()
        self.assertEqual(module.autres_fichiers(self.base), [])

    def test_un_xls_depose_est_nomme_et_pas_compte(self):
        module = self.module_etat()
        non_lus = [f.name for f in module.fichiers_non_lus(self.base)]
        self.assertEqual(non_lus, ["vieux.xls"])
        classeurs = [f.name for f in module.classeurs(self.base)]
        self.assertEqual(classeurs, ["recent.xlsx"])


if __name__ == "__main__":
    unittest.main()
