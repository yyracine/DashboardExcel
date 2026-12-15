#!/usr/bin/env python3
"""Tests de l'import T1.4 — fichier lu, feuilles listées, refus nommés.

Chaque cas fabrique son fichier dans un dossier temporaire : aucun test ne
dépend du corpus, donc tout passe sur la CI où les classeurs réels ne sont pas
versionnés.

    .venv/Scripts/python -m unittest discover -s tests -p "test_importation.py" -v

Ce qui est vérifié : la liste des feuilles avec lignes, colonnes et zone ; une
feuille vide comptée zéro ; une feuille masquée signalée ; un classeur sans
feuille visible signalé ; la taille annoncée ;
et chaque refus — absent, verrou d'Excel, extension, format 97-2003, trop
volumineux, protégé, corrompu — avec son code, sa phrase et aucun chemin de la
machine.

Ce qui n'est pas vérifié ici : un vrai classeur protégé par mot de passe (le
test écrit l'en-tête OLE2 d'un fichier chiffré, il ne chiffre rien) et la
lecture de gros classeurs réels — c'est le rôle de la mesure sur le corpus.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import openpyxl

RACINE = Path(__file__).resolve().parents[1]
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from backend.app.importation import (  # noqa: E402
    FichierRefuse,
    lister_feuilles,
)

SIGNATURE_OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
# En-tête d'un classeur Office chiffré : conteneur OLE2 et ses deux noms de
# flux en UTF-16LE, comme dans un vrai conteneur (décision 52).
ENTETE_CHIFFRE = (
    SIGNATURE_OLE2
    + b"\x00" * 512
    + "EncryptionInfo".encode("utf-16-le")
    + b"\x00" * 64
    + "EncryptedPackage".encode("utf-16-le")
)
# Même conteneur sans marque de chiffrement : un ancien .xls renommé.
ENTETE_ANCIEN = SIGNATURE_OLE2 + b"\x00" * 600


class Base(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dossier = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def ecrire(self, nom: str, contenu: bytes) -> Path:
        chemin = self.dossier / nom
        chemin.write_bytes(contenu)
        return chemin

    def classeur(self, nom: str = "trois-feuilles.xlsx") -> Path:
        classeur = openpyxl.Workbook()
        ventes = classeur.active
        ventes.title = "Ventes"
        ventes.append(["Region", "CA"])
        ventes.append(["Nord", 10])
        ventes.append(["Sud", 20])
        classeur.create_sheet("Vide")
        cachee = classeur.create_sheet("Cachee")
        cachee.append(["A", "B"])
        cachee.append([1, 2])
        cachee.sheet_state = "hidden"
        chemin = self.dossier / nom
        classeur.save(chemin)
        return chemin

    def classeur_tout_masque(self) -> Path:
        """Classeur abîmé : toutes les feuilles masquées.

        Excel et openpyxl refusent d'écrire un classeur sans feuille visible
        (`IndexError: At least one sheet must be visible`). L'état est donc
        forcé dans le zip, comme le ferait une retouche à la main.
        """
        source = self.classeur("base.xlsx")
        cible = self.dossier / "tout-masque.xlsx"
        with ZipFile(source) as lecture, ZipFile(cible, "w", ZIP_DEFLATED) as ecriture:
            for nom in lecture.namelist():
                contenu = lecture.read(nom)
                if nom == "xl/workbook.xml":
                    contenu = contenu.replace(b'state="visible"', b'state="hidden"')
                ecriture.writestr(nom, contenu)
        return cible

    def refus(self, chemin: Path, taille_max: int | None = None) -> FichierRefuse:
        with self.assertRaises(FichierRefuse) as capture:
            lister_feuilles(chemin, taille_max=taille_max)
        return capture.exception


class TestListe(Base):
    def test_trois_feuilles_sans_analyse(self) -> None:
        resultat = lister_feuilles(self.classeur())
        self.assertEqual(resultat["fichier"], "trois-feuilles.xlsx")
        self.assertEqual(
            [f["nom"] for f in resultat["feuilles"]], ["Ventes", "Vide", "Cachee"]
        )
        # La forme exacte compte : aucune clé d'analyse (A2, rien n'est
        # analysé avant le choix de l'utilisateur).
        self.assertEqual(
            resultat["feuilles"][0],
            {
                "nom": "Ventes",
                "etat": "visible",
                "lignes": 3,
                "colonnes": 2,
                "zone": "A1:B3",
            },
        )
        self.assertEqual(
            set(resultat), {"fichier", "taille_octets", "feuilles", "alertes"}
        )

    def test_feuille_vide_comptee_zero(self) -> None:
        resultat = lister_feuilles(self.classeur())
        vide = resultat["feuilles"][1]
        self.assertEqual(
            (vide["lignes"], vide["colonnes"], vide["zone"]), (0, 0, "—")
        )
        self.assertIn("« Vide » : feuille entièrement vide", resultat["alertes"])

    def test_feuille_masquee_listee_et_signalee(self) -> None:
        resultat = lister_feuilles(self.classeur())
        masquee = resultat["feuilles"][2]
        self.assertEqual(masquee["etat"], "masquée")
        self.assertEqual(masquee["lignes"], 2)
        self.assertIn("« Cachee » : feuille masquée", resultat["alertes"])
        # Ventes reste visible : l'alerte du classeur entier ne doit pas sortir.
        self.assertNotIn("aucune feuille visible dans ce classeur", resultat["alertes"])

    def test_aucune_feuille_visible_signalee(self) -> None:
        resultat = lister_feuilles(self.classeur_tout_masque())
        self.assertEqual(
            [f["etat"] for f in resultat["feuilles"]],
            ["masquée", "masquée", "masquée"],
        )
        self.assertIn("aucune feuille visible dans ce classeur", resultat["alertes"])

    def test_taille_annoncee(self) -> None:
        chemin = self.classeur()
        resultat = lister_feuilles(chemin)
        self.assertEqual(resultat["taille_octets"], chemin.stat().st_size)

    def test_xlsm_lu_comme_un_classeur(self) -> None:
        chemin = self.classeur()
        self.ecrire("copie.xlsm", chemin.read_bytes())
        resultat = lister_feuilles(self.dossier / "copie.xlsm")
        self.assertEqual(len(resultat["feuilles"]), 3)


class TestRefus(Base):
    def test_fichier_absent(self) -> None:
        erreur = self.refus(self.dossier / "absent.xlsx")
        self.assertEqual(erreur.code, "absent")
        self.assertIn("introuvable", str(erreur))

    def test_verrou_excel(self) -> None:
        erreur = self.refus(self.ecrire("~$Budget.xlsx", b"verrou"))
        self.assertEqual(erreur.code, "verrou")
        self.assertIn("verrou d'Excel", str(erreur))

    def test_extension_non_lue(self) -> None:
        erreur = self.refus(self.ecrire("notes.csv", b"a;b\n1;2\n"))
        self.assertEqual(erreur.code, "format")
        self.assertIn(".xlsx, .xlsm", str(erreur))

    def test_xls_97_2003_refuse(self) -> None:
        erreur = self.refus(self.ecrire("vieux.xls", ENTETE_ANCIEN))
        self.assertEqual(erreur.code, "format")
        self.assertIn("97-2003", str(erreur))

    def test_trop_volumineux(self) -> None:
        erreur = self.refus(self.classeur(), taille_max=10)
        self.assertEqual(erreur.code, "taille")
        self.assertIn("limite", str(erreur))
        self.assertIn("Mo", str(erreur))

    def test_taille_limite_accepte_le_fichier(self) -> None:
        chemin = self.classeur()
        resultat = lister_feuilles(chemin, taille_max=chemin.stat().st_size)
        self.assertEqual(len(resultat["feuilles"]), 3)

    def test_protege_par_mot_de_passe(self) -> None:
        erreur = self.refus(self.ecrire("secret.xlsx", ENTETE_CHIFFRE))
        self.assertEqual(erreur.code, "protege")
        self.assertIn("mot de passe", str(erreur))

    def test_contenu_ancien_sous_extension_recente(self) -> None:
        erreur = self.refus(self.ecrire("renomme.xlsx", ENTETE_ANCIEN))
        self.assertEqual(erreur.code, "format")
        self.assertIn("97-2003", str(erreur))

    def test_corrompu(self) -> None:
        erreur = self.refus(self.ecrire("casse.xlsx", b"pas un classeur"))
        self.assertEqual(erreur.code, "corrompu")
        self.assertIn("corrompu", str(erreur))

    def test_zip_tronque(self) -> None:
        complet = self.classeur().read_bytes()
        erreur = self.refus(self.ecrire("coupe.xlsx", complet[:100]))
        self.assertEqual(erreur.code, "corrompu")

    def test_message_sans_chemin(self) -> None:
        cas = (
            (self.dossier / "absent.xlsx", "absent.xlsx"),
            (self.ecrire("casse.xlsx", b"pas un classeur"), "casse.xlsx"),
        )
        for chemin, nom in cas:
            erreur = self.refus(chemin)
            self.assertIn(nom, str(erreur))
            self.assertNotIn(str(self.dossier), str(erreur))


if __name__ == "__main__":
    unittest.main()
