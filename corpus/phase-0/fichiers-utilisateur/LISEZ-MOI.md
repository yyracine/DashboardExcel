# Vos fichiers Excel

Déposez ici vos fichiers réels (`.xlsx`), un par un, avec **leur nom d'origine** — ne les renommez pas, ne les modifiez pas.

- Ce dossier est analysé par `scripts/inventaire.py` et par rien d'autre pour l'instant.
- Il est distinct du kit de départ (`corpus/phase-0/kit-de-depart/`), qui ne doit pas être modifié.
- Aucun de ces fichiers n'est affiché dans l'application ni préchargé : ils ne servent qu'à l'analyse.
- Si un fichier contient des données sensibles, dites-le-moi avant de le déposer : la question de l'anonymisation doit être réglée avant, pas après.

## Convertir un classeur 97-2003 (`.xls`) en `.xlsx`

Un fichier `.xls` n'est pas lu par l'outil (`openpyxl` ne connaît que les formats récents) : il est nommé, jamais compté. Pour le rendre lisible sans changer son contenu, il faut le réenregistrer depuis Excel.

1. Ouvrir le fichier `.xls` dans Excel : double-clic dessus, ou **Fichier → Ouvrir**. Si Excel affiche « Mode protégé » ou « Protection contre les virus », cliquer sur **Activer la modification** (sinon l'enregistrement est proposé en lecture seule).
2. **Fichier → Enregistrer sous** (ou **Ctrl+Maj+S**).
3. Dans « Type de fichier », choisir **Classeur Excel (\*.xlsx)** — ne pas choisir CSV, ni « Classeur Excel 97-2003 (\*.xls) ».
4. Rester dans ce dossier et garder le nom **exactement identique**, extension comprise : seul le suffixe change (`.xls` → `.xlsx`).
5. Cliquer sur **Enregistrer**. Si Excel demande « Voulez-vous conserver ce format ? » ou signale des fonctionnalités 97-2003 non reprises, répondre **Oui / Continuer** : c'est la conversion demandée. Relire le classeur converti si Excel signale une perte.
6. **Fermer Excel.** Un classeur ouvert laisse un verrou `~$nom.xlsx` que Windows refuse de lire ; l'outil ignore ce verrou, mais le fermer évite toute confusion.

À ne pas faire :

- **Ne pas renommer l'extension à la main** (`.xls` → `.xlsx` par F2) : le contenu resterait du 97-2003 et la lecture échouerait autrement. Seule la conversion par Excel change le format.
- **Ne pas modifier les cellules** pendant la conversion : on réenregistre tel quel.
- **Ne pas renommer le fichier** : une fiche lui correspond dans ce dossier, sous le même nom avec l'extension `.md`.

Le `.xls` d'origine peut rester à côté du `.xlsx` : il sera encore annoncé « déposé mais non compté », sans bloquer. Le supprimer est un choix, pas une obligation.

Vérification, depuis la racine du dépôt :

```
ls -l corpus/phase-0/fichiers-utilisateur/*.xlsx
.venv/Scripts/python scripts/etat_phase0.py; echo "CODE=$?"
```

Le classeur converti compte comme fichier réel, mais il lui faut aussi **sa fiche** (`même-nom.md` dans ce dossier) : sans elle, « Fiches des fichiers réels » reste en `[MANQUE]` et le contrôle sort encore en code 1.
