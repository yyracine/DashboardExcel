#!/usr/bin/env python3
"""Compare un gabarit de vérité terrain rempli au dernier rapport d'inventaire.

Ce script mesure la détection : d'un côté ce que VOUS avez noté à la main dans un
gabarit après avoir ouvert le classeur, de l'autre ce que `scripts/inventaire.py`
a observé et écrit dans son rapport. Il affiche les ressemblances et les écarts.

Ce qu'il ne fait jamais :
  - il ne modifie aucun fichier : ni le gabarit, ni le rapport, ni le classeur ;
  - il ne corrige rien et ne tranche aucun désaccord : quand les deux valeurs
    diffèrent, il écrit les deux, c'est vous qui jugez laquelle a raison ;
  - il n'interprète pas une absence : un champ que le rapport ne contient pas
    est annoncé « non mesurable », jamais compté comme un écart.

Les cinq niveaux affichés :
  = identique     les deux sources disent la même chose
  · information   un fait vrai qui ne concerne pas la mesure (une ligne vide
                  au-delà de la zone de données, une colonne vide)
  ≠ écart         les deux sources se contredisent (une valeur, un numéro de ligne)
  ? à examiner    l'une signale quelque chose que l'autre ne mentionne pas
  … non mesurable le point existe dans le gabarit mais le rapport ne le publie pas

Le rapport d'inventaire est un fichier Markdown : ce script le relit tel qu'il
est écrit. Si `inventaire.py` change la forme de son rapport, la lecture le dit
au lieu de deviner.

Usage :
    .venv/Scripts/python scripts/comparer_verite_terrain.py
    .venv/Scripts/python scripts/comparer_verite_terrain.py --gabarit tests/verite-terrain/VentesAgence.json
    .venv/Scripts/python scripts/comparer_verite_terrain.py --rapport rapports/inventaire-kit.md

Sans option : tous les gabarits de `tests/verite-terrain/` (sauf ceux dont le nom
commence par `_`) et le rapport d'inventaire le plus récent de `rapports/`.

Code de sortie :
    0  tout ce qui était comparable est identique
    1  au moins un écart
    2  rien d'écarté, mais la comparaison est incomplète (gabarit à remplir,
       fichier absent du rapport, point non mesurable)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Sequence

RACINE = Path(__file__).resolve().parents[1]
GABARITS = RACINE / "tests" / "verite-terrain"
RAPPORTS = RACINE / "rapports"
CORPUS = RACINE / "corpus" / "phase-0"

# Une seule définition de « gabarit rempli » : celle de l'état de la phase 0.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from etat_phase0 import lignes_manquantes  # noqa: E402

# Le rapport n'écrit pas ces champs : ils restent dans le gabarit et sont
# annoncés non mesurables, plutôt que comparés à une valeur inventée.
CHAMPS_HORS_RAPPORT = ("redige_par", "redige_le", "utiliser", "commentaires")

RE_FEUILLE = re.compile(
    r"^### Feuille « (?P<nom>.*) » — (?P<etat>[^—]+) — zone (?P<zone>\S+) "
    r"\((?P<lignes>[\d  ]+) lignes? × (?P<colonnes>\d+) colonnes?\)$"
)
RE_TABLEAU = re.compile(
    r"^### Tableau — zone (?P<zone>\S+) "
    r"\((?P<lignes>[\d  ]+) lignes? × (?P<colonnes>\d+) colonnes?\)$"
)
RE_LECTURE = re.compile(
    r"^- Lecture : en-tête lignes? (?P<debut>\d+)(?:–(?P<fin>\d+))? "
    r"\((?P<confiance>[^)]*)\) — (?P<retenues>[\d  ]+) lignes? retenues?$"
)
RE_COMPTE = re.compile(
    r"^- Lignes retenues : (?P<retenues>[\d  ]+) ; exclues : "
    r"(?P<vides>\d+) vide\(s\), (?P<totaux>\d+) total/sous-total, "
    r"(?P<repetees>\d+) en-tête\(s\) répété\(s\)$"
)
RE_VIDES = re.compile(r"^- ⚠ (?P<n>\d+) ligne\(s\) vide\(s\) : (?P<liste>.*)$")
RE_TOTAUX = re.compile(r"^- ⚠ (?P<n>\d+) ligne\(s\) de total ou sous-total : (?P<liste>.*)$")
RE_REPETEES = re.compile(r"^- ⚠ en-tête répété dans le corps : ligne\(s\) (?P<liste>.*)$")
RE_TOTAL_ITEM = re.compile(r"(\d+) « ([^»]*) »")
RE_GENERE = re.compile(r"^\*Généré le (\d{2}/\d{2}/\d{4} \d{2}:\d{2})")


# --------------------------------------------------------------------------
# Petits utilitaires de lecture (aucune conversion de donnée)
# --------------------------------------------------------------------------

def normaliser(v: Any) -> str:
    """Forme comparable d'un texte : casse, accents et espaces ne comptent pas."""
    t = "" if v is None else str(v)
    t = "".join(
        c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", t).strip().lower()


def entier(texte: str) -> int:
    return int(re.sub(r"[^\d]", "", texte))


def cellules(ligne: str) -> list[str]:
    """Découpe une ligne de tableau Markdown en respectant les `\\|` échappés."""
    morceaux: list[str] = []
    courant = ""
    i = 0
    while i < len(ligne):
        if ligne[i] == "\\" and i + 1 < len(ligne) and ligne[i + 1] == "|":
            courant += "|"
            i += 2
            continue
        if ligne[i] == "|":
            morceaux.append(courant.strip())
            courant = ""
            i += 1
            continue
        courant += ligne[i]
        i += 1
    morceaux.append(courant.strip())
    if morceaux and morceaux[0] == "":
        morceaux = morceaux[1:]
    if morceaux and morceaux[-1] == "":
        morceaux = morceaux[:-1]
    return morceaux


def liste_numeros(liste: str) -> tuple[list[int], bool]:
    """Numéros de ligne d'une liste du rapport, et si elle est tronquée."""
    tronquee = "…" in liste
    return [int(n) for n in re.findall(r"\b(\d+)\b", liste.replace("…", " "))], tronquee


# --------------------------------------------------------------------------
# Lecture du rapport d'inventaire
# --------------------------------------------------------------------------

def rapport_le_plus_recent(dossier: Path) -> Path | None:
    if not dossier.exists():
        return None
    rapports = sorted(
        dossier.glob("inventaire-*.md"), key=lambda p: p.stat().st_mtime, reverse=True
    )
    return rapports[0] if rapports else None


def lire_rapport(chemin: Path) -> dict:
    """Relit le rapport Markdown ; tout ce qui n'est pas reconnu est ignoré.

    Aucune valeur n'est complétée par défaut : un champ absent reste absent et
    sera annoncé non mesurable à la comparaison.
    """
    texte = chemin.read_text(encoding="utf-8")
    genere_le = None
    fichiers: dict[str, dict] = {}
    fichier_courant: str | None = None
    feuille: dict | None = None
    dans_tableau = False

    for brute in texte.splitlines():
        ligne = brute.rstrip()

        m = RE_GENERE.match(ligne)
        if m and genere_le is None:
            genere_le = m.group(1)
            continue

        if ligne.startswith("## "):
            titre = ligne[3:].strip()
            fichier_courant = None if titre == "Vue d'ensemble" else titre
            if fichier_courant is not None:
                fichiers.setdefault(fichier_courant, {"feuilles": []})
            feuille = None
            dans_tableau = False
            continue

        if ligne.startswith("### "):
            dans_tableau = False
            feuille = None
            if fichier_courant is None:
                continue
            m = RE_FEUILLE.match(ligne)
            if m:
                feuille = {
                    "nom": m.group("nom"),
                    "etat": m.group("etat").strip(),
                    "zone": m.group("zone"),
                    "nb_lignes": entier(m.group("lignes")),
                    "nb_colonnes": int(m.group("colonnes")),
                    "csv": False,
                    "entete": [],
                    "confiance": None,
                    "retenues": None,
                    "vide": False,
                    "vides": [],
                    "vides_tronquees": False,
                    "totaux": {},
                    "totaux_tronques": False,
                    "repetees": [],
                    "repetees_tronquees": False,
                    "colonnes": {},
                }
            else:
                m = RE_TABLEAU.match(ligne)
                if m:
                    feuille = {
                        "nom": "tableau",
                        "etat": "visible",
                        "zone": m.group("zone"),
                        "nb_lignes": entier(m.group("lignes")),
                        "nb_colonnes": int(m.group("colonnes")),
                        "csv": True,
                        "entete": [],
                        "confiance": None,
                        "retenues": None,
                        "vide": False,
                        "vides": [],
                        "vides_tronquees": False,
                        "totaux": {},
                        "totaux_tronques": False,
                        "repetees": [],
                        "repetees_tronquees": False,
                        "colonnes": {},
                    }
            if feuille is not None:
                fichiers[fichier_courant]["feuilles"].append(feuille)
            continue

        if feuille is None:
            continue

        if ligne.startswith("| Col |"):
            dans_tableau = True
            continue
        if ligne.startswith("|---") and dans_tableau:
            continue
        if dans_tableau:
            if ligne.startswith("|"):
                morceaux = cellules(ligne)
                if len(morceaux) >= 5 and morceaux[0]:
                    intitule = morceaux[1]
                    feuille["colonnes"][morceaux[0]] = {
                        "intitule": "" if intitule == "—" else intitule,
                        "type": morceaux[2],
                        "completude": morceaux[3],
                        "distinctes": morceaux[4],
                        "alertes": morceaux[5] if len(morceaux) > 5 else "",
                    }
            else:
                dans_tableau = False
            continue

        if ligne.startswith("- Lecture : "):
            if "feuille vide" in ligne:
                feuille["vide"] = True
                continue
            m = RE_LECTURE.match(ligne)
            if m:
                debut = int(m.group("debut"))
                fin = int(m.group("fin")) if m.group("fin") else debut
                feuille["entete"] = list(range(debut, fin + 1))
                feuille["confiance"] = m.group("confiance")
                feuille["retenues"] = entier(m.group("retenues"))
            continue

        m = RE_COMPTE.match(ligne)
        if m and feuille["retenues"] is None:
            feuille["retenues"] = entier(m.group("retenues"))
            continue

        m = RE_VIDES.match(ligne)
        if m:
            numeros, tronquee = liste_numeros(m.group("liste"))
            feuille["vides"] = numeros
            feuille["vides_tronquees"] = m.group("liste").endswith("…") or tronquee
            continue

        m = RE_TOTAUX.match(ligne)
        if m:
            feuille["totaux"] = {
                int(n): libelle for n, libelle in RE_TOTAL_ITEM.findall(m.group("liste"))
            }
            feuille["totaux_tronques"] = "…" in m.group("liste")
            continue

        m = RE_REPETEES.match(ligne)
        if m:
            numeros, tronquee = liste_numeros(m.group("liste"))
            feuille["repetees"] = numeros
            feuille["repetees_tronquees"] = "…" in m.group("liste") or tronquee
            continue

    return {"genere_le": genere_le, "fichiers": fichiers}


# --------------------------------------------------------------------------
# Comparaison
# --------------------------------------------------------------------------

def constat(niveau: str, texte: str) -> dict:
    return {"niveau": niveau, "texte": texte}


def comparer_colonnes(gabarit: dict, feuille: dict) -> list[dict]:
    resultats: list[dict] = []
    par_lettre = feuille["colonnes"]
    lettres_gabarit = set()

    for colonne in gabarit.get("colonnes") or []:
        lettre = str(colonne.get("lettre") or "").strip()
        if not lettre:
            resultats.append(constat("non mesurable", "une colonne du gabarit n'a pas de lettre"))
            continue
        lettres_gabarit.add(lettre)
        vue = par_lettre.get(lettre)
        if vue is None:
            resultats.append(
                constat("écart", f"colonne {lettre} : dans le gabarit, absente du rapport")
            )
            continue

        intitule_gabarit = str(colonne.get("intitule") or "").strip()
        intitule_rapport = vue["intitule"]
        if normaliser(intitule_gabarit) != normaliser(intitule_rapport):
            resultats.append(
                constat(
                    "écart",
                    f"colonne {lettre} intitulé : gabarit « {intitule_gabarit} » · "
                    f"rapport « {intitule_rapport or '(aucun)'} »",
                )
            )

        type_gabarit = str(colonne.get("type") or "").strip()
        type_rapport = vue["type"]
        if not type_gabarit or normaliser(type_gabarit) in {"inconnu", "a demander"}:
            resultats.append(
                constat(
                    "non mesurable",
                    f"colonne {lettre} type : gabarit « {type_gabarit or '(vide)'} », "
                    f"rapport « {type_rapport} »",
                )
            )
        elif normaliser(type_gabarit) == "pourcentage" and normaliser(type_rapport) == "decimal":
            resultats.append(
                constat(
                    "non mesurable",
                    f"colonne {lettre} type : gabarit « pourcentage », rapport « "
                    f"{type_rapport} » — le rapport ne lit pas le format d'affichage, "
                    "il ne peut pas distinguer un pourcentage d'un décimal",
                )
            )
        elif normaliser(type_gabarit) != normaliser(type_rapport):
            resultats.append(
                constat(
                    "écart",
                    f"colonne {lettre} type : gabarit « {type_gabarit} » · "
                    f"rapport « {type_rapport} »",
                )
            )

    for lettre, vue in sorted(par_lettre.items()):
        if lettre in lettres_gabarit:
            continue
        if vue["type"] == "vide":
            # Une colonne sans aucune valeur ne peut pas manquer à un gabarit
            # qui ne liste que les colonnes exploitables : c'est un fait, pas
            # un désaccord.
            resultats.append(
                constat(
                    "information",
                    f"colonne {lettre} : vide dans le rapport (0 valeur), "
                    "non listée par le gabarit — sans effet sur les données",
                )
            )
        else:
            resultats.append(
                constat(
                    "à examiner",
                    f"colonne {lettre} « {vue['intitule'] or '(aucun intitulé)'} » "
                    f"({vue['type']}, {vue['completude']} remplie) vue par le rapport, "
                    "absente du gabarit",
                )
            )

    return resultats


def comparer_lignes(gabarit: dict, feuille: dict) -> list[dict]:
    resultats: list[dict] = []
    exclusions = [
        e for e in (gabarit.get("lignes_a_exclure") or []) if isinstance(e, dict)
    ]
    numeros_gabarit = {
        int(e["ligne"]) for e in exclusions if str(e.get("ligne", "")).strip().isdigit()
    }

    premiere = gabarit.get("premiere_ligne_donnees")
    derniere = gabarit.get("derniere_ligne_donnees")
    if isinstance(premiere, int) and isinstance(derniere, int):
        attendues_zone = derniere - premiere + 1
        exclues_dedans = [n for n in numeros_gabarit if premiere <= n <= derniere]
        retenues_attendues = attendues_zone - len(exclues_dedans)
        if feuille["retenues"] is None:
            resultats.append(
                constat(
                    "non mesurable",
                    f"lignes {premiere}–{derniere} : le rapport ne donne pas son nombre "
                    "de lignes retenues",
                )
            )
        elif retenues_attendues != feuille["retenues"]:
            resultats.append(
                constat(
                    "écart",
                    f"lignes retenues : le gabarit décrit {premiere}–{derniere} "
                    f"({attendues_zone} lignes, {len(exclues_dedans)} exclue(s) dans "
                    f"cette zone) soit {retenues_attendues} · le rapport en compte "
                    f"{feuille['retenues']}",
                )
            )
    else:
        resultats.append(
            constat(
                "non mesurable",
                "première et dernière ligne de données : le gabarit ne les donne pas",
            )
        )

    # Ce que le rapport a écarté du tableau, catégorie par catégorie.
    vides = set(feuille["vides"])
    totaux = set(feuille["totaux"])
    repetees = set(feuille["repetees"])
    connues_rapport = vides | totaux | repetees
    complet = not (
        feuille["vides_tronquees"]
        or feuille["totaux_tronques"]
        or feuille["repetees_tronquees"]
    )

    if numeros_gabarit and not complet:
        resultats.append(
            constat(
                "non mesurable",
                "lignes à exclure : le rapport ne liste qu'une partie des lignes "
                "écartées (liste tronquée), la comparaison ligne à ligne serait fausse",
            )
        )
    elif numeros_gabarit or connues_rapport:
        for numero in sorted(numeros_gabarit - connues_rapport):
            raison = next(
                (e.get("raison") for e in exclusions if int(e.get("ligne", 0)) == numero),
                "",
            )
            resultats.append(
                constat(
                    "à examiner",
                    f"ligne {numero} : exclue par le gabarit (« {raison} »), "
                    "retenue comme donnée par le rapport",
                )
            )
        hors_zone = (
            (premiere, derniere)
            if isinstance(premiere, int) and isinstance(derniere, int)
            else None
        )
        for numero in sorted(connues_rapport - numeros_gabarit):
            if numero in vides:
                categorie = "ligne vide"
            elif numero in totaux:
                categorie = f"total « {feuille['totaux'][numero]} »"
            else:
                categorie = "en-tête répété"
            if hors_zone and not (hors_zone[0] <= numero <= hors_zone[1]):
                resultats.append(
                    constat(
                        "information",
                        f"ligne {numero} : écartée par le rapport ({categorie}), "
                        f"située après la dernière ligne de données du gabarit "
                        f"({hors_zone[1]})",
                    )
                )
                continue
            resultats.append(
                constat(
                    "à examiner",
                    f"ligne {numero} : écartée par le rapport ({categorie}), "
                    "pas mentionnée dans le gabarit",
                )
            )
        if not (numeros_gabarit ^ connues_rapport):
            resultats.append(
                constat(
                    "identique",
                    f"lignes écartées : les mêmes {len(numeros_gabarit)} "
                    "que le rapport, pour la même raison",
                )
            )
    else:
        resultats.append(
            constat("identique", "lignes écartées : aucune des deux parts")
        )

    return resultats


def comparer_file(gabarit: dict, rapport: dict) -> tuple[list[dict], str | None]:
    nom = str(gabarit.get("fichier") or "").strip()
    if not nom:
        return [constat("écart", "gabarit sans nom de fichier")], None
    entree = rapport["fichiers"].get(nom)
    if entree is None:
        return [], nom

    resultats: list[dict] = []
    feuilles = entree["feuilles"]
    nom_feuille = gabarit.get("feuille")
    if not nom_feuille:
        resultats.append(constat("non mesurable", "feuille : le gabarit n'en donne pas"))
        return resultats, nom

    feuille = next(
        (f for f in feuilles if normaliser(f["nom"]) == normaliser(nom_feuille)), None
    )
    if feuille is None:
        vues = ", ".join(f"« {f['nom']} »" for f in feuilles) or "aucune"
        resultats.append(
            constat(
                "écart",
                f"feuille « {nom_feuille} » : absente du rapport "
                f"(feuilles vues : {vues})",
            )
        )
        return resultats, nom

    if feuille["vide"]:
        resultats.append(
            constat(
                "écart",
                f"feuille « {feuille['nom']} » : le rapport la voit entièrement vide",
            )
        )
        return resultats, nom

    entete_gabarit = gabarit.get("ligne_entete")
    if not isinstance(entete_gabarit, int):
        resultats.append(
            constat("non mesurable", "ligne d'en-tête : le gabarit ne la donne pas")
        )
    elif not feuille["entete"]:
        resultats.append(
            constat(
                "écart",
                f"ligne d'en-tête : le gabarit dit {entete_gabarit}, "
                "le rapport n'a détecté aucun en-tête",
            )
        )
    elif len(feuille["entete"]) > 1:
        niveaux = " et ".join(str(n) for n in feuille["entete"])
        resultats.append(
            constat(
                "non mesurable",
                f"ligne d'en-tête : le gabarit dit {entete_gabarit}, le rapport voit "
                f"deux niveaux ({niveaux}) — un seul nombre ne permet pas de comparer",
            )
        )
    elif feuille["entete"][0] != entete_gabarit:
        resultats.append(
            constat(
                "écart",
                f"ligne d'en-tête : gabarit {entete_gabarit} · "
                f"rapport {feuille['entete'][0]} (confiance {feuille['confiance']})",
            )
        )
    else:
        resultats.append(
            constat(
                "identique",
                f"ligne d'en-tête : {entete_gabarit} "
                f"(confiance {feuille['confiance']})",
            )
        )

    resultats.extend(comparer_lignes(gabarit, feuille))
    resultats.extend(comparer_colonnes(gabarit, feuille))
    return resultats, nom


# --------------------------------------------------------------------------
# Affichage
# --------------------------------------------------------------------------

MARQUES = {
    "identique": "= ",
    "information": "· ",
    "écart": "≠ ",
    "à examiner": "? ",
    "non mesurable": "… ",
}

NIVEAUX_A_VERIFIER = {"à examiner", "non mesurable"}


def afficher_gabarit(
    chemin_gabarit: Path,
    gabarit: dict,
    rapport: dict,
    chemin_rapport: Path,
    date_rapport: str | None,
) -> dict:
    print()
    print(f"=== {chemin_gabarit.name}  →  {gabarit.get('fichier')}")

    manquants = lignes_manquantes(gabarit)
    if manquants:
        print(f"    à remplir ({', '.join(manquants)}) — rien à comparer")
        return {"ecarts": 0, "autres": 0, "comparable": False}

    modifie = datetime.fromtimestamp(chemin_gabarit.stat().st_mtime)
    if date_rapport:
        try:
            genere = datetime.strptime(date_rapport, "%d/%m/%Y %H:%M")
        except ValueError:
            genere = None
        if genere and modifie > genere:
            print(
                f"    ! le gabarit a été modifié le {modifie:%d/%m/%Y %H:%M}, "
                f"après la génération du rapport ({date_rapport}) : vérifiez que le "
                "rapport n'a pas servi à le remplir (la mesure serait circulaire), "
                "et relancez l'inventaire si le classeur a changé depuis."
            )

    resultats, nom = comparer_file(gabarit, rapport)
    if nom is None:
        for r in resultats:
            print(f"    {MARQUES[r['niveau']]}{r['texte']}")
        return {
            "ecarts": sum(1 for r in resultats if r["niveau"] == "écart"),
            "autres": 0,
            "comparable": False,
        }

    if not resultats:
        print(
            f"    le rapport ne contient aucune section « ## {nom} » : "
            "aucune comparaison possible."
        )
        dossier = next(
            (
                d
                for d in (CORPUS / "kit-de-depart", CORPUS / "fichiers-utilisateur")
                if (d / nom).exists()
            ),
            None,
        )
        if dossier is not None:
            sortie = f"rapports/inventaire-{chemin_gabarit.stem}.md"
            print(
                "    Pour produire un rapport qui couvre ce fichier :\n"
                f"      .venv/Scripts/python scripts/inventaire.py "
                f"--dossier {dossier.relative_to(RACINE).as_posix()} "
                f"--sortie {sortie}"
            )
        else:
            print(f"    {nom} n'a pas été trouvé sous corpus/phase-0/.")
        return {"ecarts": 0, "autres": 0, "comparable": False}

    for r in resultats:
        print(f"    {MARQUES[r['niveau']]}{r['texte']}")

    ecarts = sum(1 for r in resultats if r["niveau"] == "écart")
    autres = sum(1 for r in resultats if r["niveau"] in NIVEAUX_A_VERIFIER)
    print(f"    → écarts : {ecarts} · à examiner ou non mesurable : {autres}")
    return {"ecarts": ecarts, "autres": autres, "comparable": True}


def main(argv: Sequence[str] | None = None) -> int:
    parseur = argparse.ArgumentParser(
        description="Compare un gabarit de vérité terrain au dernier rapport d'inventaire "
        "(lecture seule, sans correction)."
    )
    parseur.add_argument(
        "--gabarit",
        action="append",
        metavar="FICHIER",
        help="gabarit JSON à comparer (répétable) ; par défaut tous ceux de tests/verite-terrain/",
    )
    parseur.add_argument(
        "--rapport",
        metavar="FICHIER",
        help="rapport d'inventaire Markdown ; par défaut le plus récent de rapports/",
    )
    arguments = parseur.parse_args(argv)

    if arguments.gabarit:
        gabarits = [Path(g) for g in arguments.gabarit]
    else:
        gabarits = [
            f
            for f in sorted(GABARITS.glob("*.json"))
            if not f.name.startswith("_")
        ]
    if not gabarits:
        print(f"Aucun gabarit trouvé (dossier {GABARITS.relative_to(RACINE)}).")
        return 2

    chemin_rapport = (
        Path(arguments.rapport)
        if arguments.rapport
        else rapport_le_plus_recent(RAPPORTS)
    )
    if chemin_rapport is None or not chemin_rapport.is_file():
        print("Aucun rapport d'inventaire lisible.")
        print(
            "Générez-le d'abord :\n"
            "  .venv/Scripts/python scripts/inventaire.py"
        )
        return 2

    rapport = lire_rapport(chemin_rapport)
    try:
        nom_rapport = chemin_rapport.resolve().relative_to(RACINE).as_posix()
    except ValueError:
        nom_rapport = chemin_rapport.as_posix()
    print("Comparaison gabarits ↔ rapport d'inventaire (lecture seule)")
    print(
        f"Rapport : {nom_rapport}"
        + (f" — généré le {rapport['genere_le']}" if rapport["genere_le"] else "")
    )
    if not rapport["genere_le"]:
        print(
            "    ! la ligne « Généré le … » n'a pas été trouvée : "
            "le rapport n'a peut-être pas la forme attendue"
        )

    total_ecarts = 0
    d_accord = 0
    avec_ecart = 0
    a_verifier = 0
    incomplets = 0
    for chemin in gabarits:
        try:
            gabarit = json.loads(chemin.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as erreur:
            print()
            print(f"=== {chemin.name} : illisible ({erreur})")
            incomplets += 1
            continue
        resultat = afficher_gabarit(
            chemin, gabarit, rapport, chemin_rapport, rapport["genere_le"]
        )
        total_ecarts += resultat["ecarts"]
        if not resultat["comparable"]:
            incomplets += 1
        elif resultat["ecarts"]:
            avec_ecart += 1
        elif resultat["autres"]:
            a_verifier += 1
        else:
            d_accord += 1

    print()
    print(
        f"Bilan : {d_accord} gabarit(s) entièrement d'accord, "
        f"{avec_ecart} avec au moins un écart, {a_verifier} à vérifier, "
        f"{incomplets} non comparable(s) — {total_ecarts} écart(s) au total."
    )
    if total_ecarts:
        return 1
    return 2 if (a_verifier or incomplets) else 0


if __name__ == "__main__":
    sys.exit(main())
