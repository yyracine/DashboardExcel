# Tests de la phase 0

Une seule commande, à lancer depuis la racine du projet :

```bash
.venv/Scripts/python -m unittest discover -s tests -v
```

Aucune dépendance n'a été ajoutée pour cela : la suite utilise seulement la
bibliothèque standard de Python (`unittest`, `subprocess`). Elle n'installe
rien, n'ouvre aucun port et ne se connecte à rien.

La même commande tourne dans GitHub Actions à chaque push
(`.github/workflows/tests.yml`, Python 3.13 sur `ubuntu-latest`), pour que le
résultat ne dépende pas d'une seule machine.

## Ce qu'elle vérifie

| Test | Ce qu'il prouve |
|---|---|
| `TestPointDeControle` | `/health` répond 200 et renvoie exactement les trois champs attendus, sans divulguer de chemin de la machine. |
| `TestInventaireSurLeKit` | Passé sur les dix fichiers du kit, l'inventaire retrouve les cinq pièges documentés (`01` en-tête ligne 6 et ligne TOTAL, `02` quatre régions sur douze cellules, `06` trois sous-totaux et en-tête répété, `07` feuille masquée, `10` 49 999 lignes) et ne modifie aucun fichier du kit (empreintes comparées avant et après). |
| `TestAucunCodeDuProduitNeLitLeKit` | Aucun fichier de `backend/`, `frontend/app/` ou `scripts/` ne lit les fiches, le manifeste ni le `README.md` du kit ; `backend/` et `frontend/app/` ne nomment pas même le dossier du kit. |
| `TestLectureCsv` | Séparateur et encodage CSV mesurés et écrits avec leur raison, séparateurs entre guillemets non comptés, et lignes de largeurs différentes jamais annoncées « régulières ». |
| `TestFormulesSansValeurCalculee` | Sur un classeur fabriqué : une formule sans valeur enregistrée est signalée avec ses coordonnées, la colonne n'est pas annoncée vide, une formule déjà calculée n'est pas signalée, et la complétude ne porte que sur les valeurs connues. |
| `TestSystemeDeDates1904` | Sur un classeur fabriqué portant `date1904="1"` : le rapport signale le système de dates 1904, l'écart de 1 462 jours et l'absence d'erreur visible ; un classeur identique sans le drapeau n'est pas signalé. |
| `TestAucunCheminAbsoluDansLeRapport` | Sur un dossier temporaire hors dépôt : le rapport ne contient ni le chemin absolu du dossier, ni lettre de lecteur, ni racine personnelle, et le fichier reste identifiable par son nom. |
| `TestLignesEtColonnesMasquees` | Sur un classeur fabriqué : la ligne 4 et la colonne C masquées sont nommées, le rapport dit que leurs valeurs restent comptées et la ligne masquée figure bien dans les lignes retenues ; un classeur identique sans masquage n'est pas signalé. Le tableau de synthèse sépare « Feuilles masquées » et « Lignes/colonnes masquées » : contenu masqué sans feuille masquée affiche 1 ligne et 1 colonne, une feuille masquée sans contenu affiche « — ». |
| `TestVerrouExcelIgnore` | Un classeur laissé ouvert dans Excel (`~$ouvert.xlsx`) n'est ni inventorié ni compté dans les empreintes : la suite ne dépend pas de ce qui est ouvert sur la machine. |
| `TestFichierNonLuSignale` | Un `.xls` déposé (format 97-2003) est nommé par le contrôle d'état avec sa raison, et n'entre dans aucun compteur ; un `.xlsx` voisin reste compté comme classeur. |

## Ce qu'elle ne vérifie pas

- La page web : aucun navigateur n'est piloté, la page est seulement compilée
  par `bun run build`.
- La phase 1 et au-delà : rien n'existe encore.

Pour l'état d'avancement (fichiers réels, fiches, gabarits encore vides), il
existe un second contrôle, en lecture seule :

```bash
.venv/Scripts/python scripts/etat_phase0.py
```

## Durée

Environ trente secondes, dont l'essentiel pour le fichier `10`
(49 999 lignes).

Le dossier `verite-terrain/` contient le gabarit de la tâche T0.2 ; il n'est
lu par aucun test, puisque les réponses ne sont pas encore écrites.
