#!/usr/bin/env python3
"""Contrat de dataset — schéma, validation et sauvegarde (tâche T1.3).

Le contrat est l'objet JSON produit à la validation des colonnes (écran E3 de
la spécification, §6.1). Il dit ce que l'application sait du fichier : d'où
viennent les données, quelles colonnes, avec quel type, quel rôle, quelle
confiance et quelles alertes. Tout le reste du parcours s'appuie dessus.

Règle tenue ici : **rien n'est inventé et rien n'est corrigé**.

- Toute clé est vérifiée. Une clé inconnue est refusée, pas ignorée : un champ
  qu'on ne comprend pas ne doit pas disparaître en silence.
- Tout problème est listé, avec son chemin (`colonnes[2].type`), au lieu de
  s'arrêter au premier : l'utilisateur voit tout ce qu'il doit corriger.
- Aucune valeur de confiance n'est supposée. `confiance` est obligatoire : une
  colonne sans confiance n'est pas « fiable » par défaut, elle est incomplète.
- Deux colonnes du fichier peuvent porter le même intitulé d'origine : c'est un
  fait du fichier, pas une faute. L'unicité porte sur l'intitulé affiché, le seul
  que l'utilisateur peut renommer (décision 38).
- La sauvegarde valide d'abord, n'écrase jamais un contrat existant et écrit
  par fichier temporaire : un fichier à moitié écrit ne peut pas être pris
  pour un contrat valide.
- L'historique (tâche T1.11) garde chaque validation : un dossier par dataset
  (fichier et feuille), une version numérotée par contrat, jamais réécrite. Un
  contrat identique au dernier n'ouvre pas de version de plus.
- La réponse aux dates (décision 44) vit dans la colonne qu'elle concerne,
  sous `regle_dates`, et seulement sur une colonne de type `date`. Le schéma
  est en version 2 ; un contrat version 1 reste relu, il ne dit rien des dates.

Le vocabulaire est en français, comme le reste du produit : les types sont
ceux du profilage (`entier`, `décimal`, `date`, `texte`, `booléen`, `mixte`) ;
la confiance est `CONFIANCE`, importée de `detection.py` et non recopiée
(décision 32).

Usage :

    from backend.app.contrat import construire_contrat, enregistrer_contrat

    contrat = construire_contrat(
        fichier="Ventes 2025.xlsx",
        feuille="Ventes",
        zone="A3:H4210",
        colonnes=[
            {"nom": "Region", "intitule": "Région", "type": "texte",
             "role": "dimension", "confiance": "fiable"},
        ],
    )
    enregistrer_contrat(contrat, dossier="contrats")
"""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from backend.app import config
from backend.app.detection import CONFIANCE
from backend.app.lecture import normaliser
from backend.app.profilage import ORDRES, TYPES

# Version du schéma. La version 1 est relue : elle a un sens connu et complet
# (« aucune réponse aux dates enregistrée »). Une version inconnue est refusée,
# jamais relue « au mieux » : elle peut vouloir dire autre chose (décision 44).
VERSION = 2
VERSIONS_LUES = (1, 2)

ROLES = ("date", "dimension", "mesure", "ignorée")

RE_ZONE = re.compile(r"^[A-Z]{1,3}[1-9][0-9]*:[A-Z]{1,3}[1-9][0-9]*$")
RE_DATE_UTC = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

CLES_CONTRAT = ("version", "source", "colonnes", "lignes_exclues", "cree_le")
CLES_SOURCE = ("fichier", "feuille", "zone")
CLES_COLONNE = ("nom", "intitule", "type", "role", "confiance")


class ContratInvalide(ValueError):
    """Contrat refusé : la liste `problemes` dit tout ce qui ne va pas."""

    def __init__(self, problemes: Sequence[str]) -> None:
        self.problemes = list(problemes)
        super().__init__("contrat invalide — " + " ; ".join(self.problemes))


class EnregistrementRefuse(ValueError):
    """Sauvegarde refusée : le fichier existe déjà, rien n'a été écrit."""


# --------------------------------------------------------------------------
# Validation : tout est vérifié, chaque problème est nommé
# --------------------------------------------------------------------------

def _est_entier_positif(valeur: Any) -> bool:
    return isinstance(valeur, int) and not isinstance(valeur, bool) and valeur > 0


def _est_texte_rempli(valeur: Any) -> bool:
    return isinstance(valeur, str) and valeur.strip() != ""


def _cles(
    objet: dict,
    attendues: Sequence[str],
    optionnelles: Sequence[str],
    chemin: str,
    problemes: list[str],
) -> None:
    for cle in _manquantes(objet, attendues):
        problemes.append(f"{chemin}.{cle} : clé obligatoire absente")
    inconnues = sorted(set(objet) - set(attendues) - set(optionnelles))
    for cle in inconnues:
        problemes.append(f"{chemin}.{cle} : clé inconnue, refusée")


def _manquantes(objet: dict, attendues: Sequence[str]) -> list[str]:
    return [cle for cle in attendues if cle not in objet]


def _regle_dates(colonne: dict, chemin: str, problemes: list[str]) -> None:
    """Réponse aux dates d'une colonne (décision 44), si elle en porte une.

    Une règle n'a de sens que sur une colonne de type `date` : ailleurs, elle
    promettrait un effet qu'elle n'a pas.
    """
    regle = colonne.get("regle_dates")
    if regle is None:
        return
    if not isinstance(regle, dict):
        problemes.append(f"{chemin}.regle_dates : un objet est attendu")
        return
    for cle in sorted(set(regle) - {"jour_mois", "series"}):
        problemes.append(f"{chemin}.regle_dates.{cle} : clé inconnue, refusée")
    if not regle:
        problemes.append(f"{chemin}.regle_dates : au moins une réponse est attendue")
    if "jour_mois" in regle and regle["jour_mois"] not in ORDRES:
        problemes.append(
            f"{chemin}.regle_dates.jour_mois : {regle['jour_mois']!r} n'est pas un "
            f"ordre de lecture ({', '.join(ORDRES)})"
        )
    if "series" in regle and not isinstance(regle["series"], bool):
        problemes.append(f"{chemin}.regle_dates.series : oui ou non est attendu")
    if colonne.get("type") != "date":
        problemes.append(
            f"{chemin}.regle_dates : une règle de dates ne s'applique qu'à une "
            f"colonne de type date, pas {colonne.get('type')!r}"
        )


def valider_contrat(contrat: Any) -> list[str]:
    """Liste des problèmes du contrat. Liste vide = contrat valide.

    Cette fonction ne lève rien : elle rend tout ce qu'elle a vu. C'est
    `construire_contrat` et `enregistrer_contrat` qui refusent.
    """
    problemes: list[str] = []
    if not isinstance(contrat, dict):
        return ["contrat : un objet JSON est attendu"]
    _cles(contrat, CLES_CONTRAT, (), "contrat", problemes)

    version = contrat.get("version")
    if not _est_entier_positif(version) or version not in VERSIONS_LUES:
        problemes.append(
            f"contrat.version : {version!r} n'est pas une version lue par cette "
            f"application ({', '.join(str(v) for v in VERSIONS_LUES)})"
        )

    source = contrat.get("source")
    if not isinstance(source, dict):
        problemes.append("contrat.source : un objet est attendu")
    else:
        _cles(source, CLES_SOURCE, (), "contrat.source", problemes)
        fichier = source.get("fichier")
        if not _est_texte_rempli(fichier):
            problemes.append("contrat.source.fichier : nom de fichier attendu")
        elif "/" in fichier or "\\" in fichier:
            problemes.append(
                "contrat.source.fichier : un nom seul est attendu, pas un chemin"
            )
        if not _est_texte_rempli(source.get("feuille")):
            problemes.append("contrat.source.feuille : nom de feuille attendu")
        zone = source.get("zone")
        if not isinstance(zone, str) or not RE_ZONE.match(zone):
            problemes.append(
                "contrat.source.zone : référence Excel attendue, par exemple A1:H51"
            )

    colonnes = contrat.get("colonnes")
    if not isinstance(colonnes, list) or not colonnes:
        problemes.append("contrat.colonnes : au moins une colonne est attendue")
    else:
        vus: dict[str, str] = {}
        for i, colonne in enumerate(colonnes):
            chemin = f"contrat.colonnes[{i}]"
            if not isinstance(colonne, dict):
                problemes.append(f"{chemin} : un objet est attendu")
                continue
            _cles(colonne, CLES_COLONNE, ("alertes", "regle_dates"), chemin, problemes)
            if not _est_texte_rempli(colonne.get("nom")):
                problemes.append(f"{chemin}.nom : intitulé d'origine attendu")
            intitule = colonne.get("intitule")
            if not _est_texte_rempli(intitule):
                problemes.append(f"{chemin}.intitule : intitulé affiché attendu")
            else:
                # L'unicité porte sur l'intitulé affiché : c'est le seul que
                # l'utilisateur peut renommer, et le seul qui distingue deux
                # colonnes dans une requête (décision 38).
                cle = normaliser(intitule)
                if cle in vus:
                    problemes.append(
                        f"{chemin}.intitule : « {intitule} » répète l'intitulé "
                        f"de {vus[cle]} (casse, accents et espaces ne "
                        "distinguent pas deux libellés)"
                    )
                else:
                    vus[cle] = chemin
            if colonne.get("type") not in TYPES:
                problemes.append(
                    f"{chemin}.type : {colonne.get('type')!r} n'est pas un type connu "
                    f"({', '.join(TYPES)})"
                )
            if colonne.get("role") not in ROLES:
                problemes.append(
                    f"{chemin}.role : {colonne.get('role')!r} n'est pas un rôle connu "
                    f"({', '.join(ROLES)})"
                )
            if colonne.get("confiance") not in CONFIANCE:
                problemes.append(
                    f"{chemin}.confiance : {colonne.get('confiance')!r} n'est pas "
                    f"une confiance connue ({', '.join(CONFIANCE)})"
                )
            alertes = colonne.get("alertes", [])
            if not isinstance(alertes, list):
                problemes.append(f"{chemin}.alertes : une liste est attendue")
            else:
                for j, alerte in enumerate(alertes):
                    if not _est_texte_rempli(alerte):
                        problemes.append(
                            f"{chemin}.alertes[{j}] : texte d'alerte attendu"
                        )
            _regle_dates(colonne, chemin, problemes)

    exclues = contrat.get("lignes_exclues")
    if not isinstance(exclues, list):
        problemes.append("contrat.lignes_exclues : une liste est attendue")
    else:
        vues: set[int] = set()
        for i, ligne in enumerate(exclues):
            if not _est_entier_positif(ligne):
                problemes.append(
                    f"contrat.lignes_exclues[{i}] : numéro de ligne attendu, "
                    "entier strictement positif"
                )
            elif ligne in vues:
                problemes.append(
                    f"contrat.lignes_exclues[{i}] : la ligne {ligne} est exclue deux fois"
                )
            else:
                vues.add(ligne)

    cree_le = contrat.get("cree_le")
    if not isinstance(cree_le, str) or not RE_DATE_UTC.match(cree_le):
        problemes.append(
            "contrat.cree_le : date UTC attendue, par exemple 2026-12-07T10:12:00Z"
        )

    return problemes


# --------------------------------------------------------------------------
# Construction
# --------------------------------------------------------------------------

def _maintenant() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _colonne_contrat(colonne: dict) -> dict:
    """Colonne du contrat. `regle_dates` n'apparaît que si une réponse existe."""
    contrat = {
        "nom": colonne.get("nom"),
        "intitule": colonne.get("intitule", colonne.get("nom")),
        "type": colonne.get("type"),
        "role": colonne.get("role"),
        "confiance": colonne.get("confiance"),
        "alertes": list(colonne.get("alertes", [])),
    }
    regle = colonne.get("regle_dates")
    if regle:
        contrat["regle_dates"] = dict(regle)
    return contrat


def construire_contrat(
    *,
    fichier: str,
    feuille: str,
    zone: str,
    colonnes: Sequence[dict],
    lignes_exclues: Sequence[int] = (),
    cree_le: str | None = None,
) -> dict:
    """Assemble le contrat et le valide. Lève `ContratInvalide` s'il manque quelque chose.

    `intitule` prend par défaut le texte de `nom` : le même texte, donc rien
    d'inventé. `confiance` n'a pas de valeur par défaut : elle vient de la
    validation des colonnes, ou le contrat est refusé.
    """
    contrat = {
        "version": VERSION,
        "source": {"fichier": fichier, "feuille": feuille, "zone": zone},
        "colonnes": [_colonne_contrat(colonne) for colonne in colonnes],
        "lignes_exclues": list(lignes_exclues),
        "cree_le": cree_le or _maintenant(),
    }
    problemes = valider_contrat(contrat)
    if problemes:
        raise ContratInvalide(problemes)
    return contrat


# --------------------------------------------------------------------------
# Sauvegarde et relecture
# --------------------------------------------------------------------------

def _nom_sur(texte: str) -> str:
    """Nom de fichier ou de dossier lisible : casse, accents et ponctuation ne comptent pas."""
    return re.sub(r"[^a-z0-9]+", "-", normaliser(texte)).strip("-")


def nom_fichier_contrat(contrat: dict) -> str:
    """Nom de fichier déduit du contrat : fichier source et date de création.

    Le nom vient du contrat, pas de l'horloge : deux sauvegardes du même
    contrat visent le même fichier, et la seconde est refusée au lieu
    d'écraser la première.
    """
    base = _nom_sur(Path(str(contrat["source"]["fichier"]).strip()).stem) or "dataset"
    horodatage = re.sub(r"[^0-9]", "", str(contrat["cree_le"]))
    return f"{base}-{horodatage}.json"


def enregistrer_contrat(
    contrat: dict,
    chemin: str | Path | None = None,
    dossier: str | Path | None = None,
) -> Path:
    """Écrit le contrat en JSON, après validation. Rend le chemin écrit.

    - validation d'abord : un contrat invalide n'écrit aucun fichier ;
    - aucun écrasement : si le fichier existe, `EnregistrementRefuse` ;
    - écriture par fichier temporaire puis renommage : jamais de demi-fichier.
    """
    problemes = valider_contrat(contrat)
    if problemes:
        raise ContratInvalide(problemes)
    if chemin is None:
        racine = Path(dossier) if dossier is not None else config.CONTRATS_DIR
        chemin = racine / nom_fichier_contrat(contrat)
    chemin = Path(chemin)
    if chemin.exists():
        raise EnregistrementRefuse(
            f"le fichier {chemin.name} existe déjà : aucun contrat n'est écrasé"
        )
    _ecrire(contrat, chemin)
    return chemin


def _ecrire(contrat: dict, chemin: Path) -> None:
    """Écrit le contrat par fichier temporaire puis renommage.

    Le contrat est déjà validé par l'appelant. Un demi-fichier ne peut pas
    rester derrière une panne : le temporaire est retiré dans tous les cas.
    """
    chemin.parent.mkdir(parents=True, exist_ok=True)
    contenu = json.dumps(contrat, ensure_ascii=False, indent=2) + "\n"
    temporaire = chemin.with_name(chemin.name + ".tmp")
    try:
        temporaire.write_text(contenu, encoding="utf-8", newline="\n")
        os.replace(temporaire, chemin)
    finally:
        if temporaire.exists():
            temporaire.unlink()


def charger_contrat(chemin: str | Path) -> dict:
    """Relit un contrat enregistré. Lève `ContratInvalide` s'il ne tient pas le schéma.

    Le message ne cite pas le chemin du fichier : une erreur ne doit pas
    promener un chemin de la machine dans un rapport ou un écran.
    """
    chemin = Path(chemin)
    try:
        contenu = json.loads(chemin.read_text(encoding="utf-8"))
    except OSError:
        raise ContratInvalide(["lecture : fichier illisible"]) from None
    except json.JSONDecodeError as erreur:
        raise ContratInvalide(
            [f"lecture : JSON invalide (ligne {erreur.lineno})"]
        ) from None
    problemes = valider_contrat(contenu)
    if problemes:
        raise ContratInvalide(problemes)
    return contenu


# --------------------------------------------------------------------------
# Historique : une version par validation, jamais réécrite (tâche T1.11)
# --------------------------------------------------------------------------

RE_VERSION = re.compile(r"^v([1-9][0-9]*)\.json$")


def nom_dossier_contrat(fichier: str, feuille: str) -> str:
    """Dossier d'un dataset : le fichier et la feuille, tous deux nécessaires.

    Deux feuilles du même classeur sont deux datasets : sans le nom de la
    feuille, leurs contrats se mélangeraient dans un même historique.
    """
    base = _nom_sur(Path(str(fichier).strip()).stem) or "dataset"
    onglet = _nom_sur(str(feuille))
    return f"{base}-{onglet}" if onglet else base


def _dossier_versions(
    fichier: str, feuille: str, racine: str | Path | None = None
) -> Path:
    racine = Path(racine) if racine is not None else config.CONTRATS_DIR
    return racine / nom_dossier_contrat(fichier, feuille)


def _numeros(dossier: Path) -> list[int]:
    """Versions présentes, dans l'ordre. Un fichier au nom inattendu est ignoré."""
    if not dossier.is_dir():
        return []
    numeros = []
    for chemin in dossier.iterdir():
        trouve = RE_VERSION.match(chemin.name)
        if trouve:
            numeros.append(int(trouve.group(1)))
    return sorted(numeros)


def _sans_date(contrat: dict) -> dict:
    """Contrat sans `cree_le` : deux validations identiques ne diffèrent que par lui."""
    return {cle: valeur for cle, valeur in contrat.items() if cle != "cree_le"}


def enregistrer_version(
    contrat: dict, dossier: str | Path | None = None
) -> dict:
    """Ajoute une version au contrat d'un dataset. Rend `version`, `nouvelle`, `fichier`.

    - le contrat est validé d'abord : un contrat invalide n'écrit rien ;
    - un contrat identique au dernier (à `cree_le` près) ne crée pas de
      version : `nouvelle` vaut `False` et le fichier existant est rendu ;
    - un dossier qui porte déjà un autre dataset est refusé
      (`EnregistrementRefuse`) : deux historiques ne se mélangent pas ;
    - sinon la version suivante est écrite, et aucune version n'est réécrite.
    """
    problemes = valider_contrat(contrat)
    if problemes:
        raise ContratInvalide(problemes)
    source = contrat["source"]
    dossier = _dossier_versions(source["fichier"], source["feuille"], dossier)
    numeros = _numeros(dossier)
    derniere = None
    if numeros:
        # Une dernière version illisible n'empêche pas d'en écrire une de plus :
        # elle est listée avec son problème, et rien n'est réécrit.
        try:
            derniere = charger_contrat(dossier / f"v{numeros[-1]}.json")
        except ContratInvalide:
            derniere = None
    if derniere is not None:
        # Deux datasets dont les noms se normalisent pareil viseraient le même
        # dossier : écrire ici mélangerait deux historiques. On refuse.
        if (
            derniere["source"]["fichier"],
            derniere["source"]["feuille"],
        ) != (source["fichier"], source["feuille"]):
            raise EnregistrementRefuse(
                "le dossier des contrats de ce dataset contient déjà un autre "
                "dataset (même nom de dossier) : renommez le fichier ou la feuille"
            )
        if _sans_date(derniere) == _sans_date(contrat):
            return {
                "version": numeros[-1],
                "nouvelle": False,
                "fichier": f"v{numeros[-1]}.json",
            }
    version = (numeros[-1] if numeros else 0) + 1
    # Une version déjà présente n'est jamais réécrite, même si le dossier a
    # changé entre la lecture et l'écriture.
    while (dossier / f"v{version}.json").exists():
        version += 1
    _ecrire(contrat, dossier / f"v{version}.json")
    return {"version": version, "nouvelle": True, "fichier": f"v{version}.json"}


def lister_versions(
    fichier: str, feuille: str, dossier: str | Path | None = None
) -> list[dict]:
    """Versions enregistrées d'un dataset, de la plus ancienne à la plus récente.

    Une version illisible est listée avec son problème, jamais passée sous
    silence : un historique incomplet doit se voir.
    """
    dossier = _dossier_versions(fichier, feuille, dossier)
    entrees = []
    for numero in _numeros(dossier):
        try:
            contrat = charger_contrat(dossier / f"v{numero}.json")
        except ContratInvalide as erreur:
            entrees.append(
                {
                    "version": numero,
                    "cree_le": None,
                    "colonnes": None,
                    "lignes_exclues": None,
                    "probleme": " ; ".join(erreur.problemes),
                }
            )
            continue
        entrees.append(
            {
                "version": numero,
                "cree_le": contrat["cree_le"],
                "colonnes": len(contrat["colonnes"]),
                "lignes_exclues": len(contrat["lignes_exclues"]),
                "probleme": None,
            }
        )
    return entrees


def charger_version(
    fichier: str,
    feuille: str,
    version: int | None = None,
    dossier: str | Path | None = None,
) -> dict:
    """Contrat d'une version enregistrée. Sans numéro, la dernière.

    Le contrat relu doit décrire le dataset demandé : un dossier dont le nom
    se ressemble ne suffit pas à prouver que le contenu est le bon.
    """
    dossier = _dossier_versions(fichier, feuille, dossier)
    numeros = _numeros(dossier)
    if not numeros:
        raise ContratInvalide(["historique : aucun contrat enregistré pour ce dataset"])
    if version is None:
        numero = numeros[-1]
    elif isinstance(version, int) and not isinstance(version, bool):
        numero = version
    else:
        raise ContratInvalide(["historique : un numéro de version entier est attendu"])
    if numero not in numeros:
        raise ContratInvalide(
            [
                f"historique : la version {numero} n'existe pas "
                f"(versions enregistrées : {', '.join(str(n) for n in numeros)})"
            ]
        )
    contrat = charger_contrat(dossier / f"v{numero}.json")
    if (
        contrat["source"]["fichier"] != fichier
        or contrat["source"]["feuille"] != feuille
    ):
        raise ContratInvalide(
            ["historique : ce contrat décrit un autre fichier ou une autre feuille"]
        )
    return contrat
