# Kit de départ — corpus de test (phase 0)

Dix classeurs Excel **volontairement imparfaits**, chacun construit autour d'un défaut précis et documenté, pour amorcer le corpus de la phase 0 de l'application de dashboard.

## À lire avant de s'en servir

- **Les données sont fictives.** Elles ont été générées pour l'exercice (graine fixe, générateur reproductible). Les chiffres ne veulent rien dire, les clients n'existent pas. Ce n'est pas une violation de la règle « l'application n'invente rien » : cette règle s'applique au produit, pas aux fichiers de test. En revanche, **ces dix fichiers ne remplacent pas les 15 à 20 vrais fichiers de la tâche T0.1**. Ils servent à démarrer tout de suite, pas à finir le corpus.
- **Chaque fiche donne la vérité terrain** (feuille, ligne d'en-tête, nombre de lignes, types, lignes à exclure). C'est une référence pour comparer, pas pour recopier : la tâche T0.2 consiste à écrire cette vérité terrain soi-même, sur 3 fichiers, **avant** de lire la fiche. Un écart est une information.
- **Usage libre** : ces fichiers peuvent être modifiés, renommés, dupliqués, utilisés comme base pour en fabriquer d'autres.

## Les dix fichiers

| Fichier | Lignes de données | Le piège |
|---|---|---|
| `01-titre-et-commentaire.xlsx` | 12 | Titre, commentaire, en-tête en ligne 6, colonne A vide, colonne G sans intitulé, ligne TOTAL |
| `02-cellules-fusionnees.xlsx` | 12 | En-tête sur deux niveaux, groupe fusionné, colonne Région fusionnée sur 3 lignes |
| `03-dates-en-texte.xlsx` | 24 | Six écritures de dates dans une colonne, dont 3 numéros de série Excel restés en nombres |
| `04-dates-ambigues.xlsx` | 18 | Toutes les dates en jj/mm/aaaa avec un jour ≤ 12 : jour et mois indiscernables |
| `05-nombres-en-texte.xlsx` | 14 | Montants en texte, espaces insécables, « 12 k€ », (1 200,00), n/a, 3 unités |
| `06-sous-totaux-au-milieu.xlsx` | 20 | Trois sous-totaux intercalés, en-tête répété, TOTAL GÉNÉRAL en fin de tableau |
| `07-plusieurs-feuilles.xlsx` | 10 | Feuilles TCD, Notes, Brouillon vide et Référentiel masqué |
| `08-doublons-et-casse.xlsx` | 20 | 20 lignes pour 13 clients : doublons exacts, casse, espaces, dates à un jour d'écart |
| `09-colonnes-creuses.xlsx` | 300 | 35 colonnes dont 25 quasi vides, en-tête en ligne 3, 3 valeurs aberrantes |
| `10-gros-volume.xlsx` | 50 000 | Cinq anomalies noyées dans 50 000 lignes propres (ligne vide, montants et date en texte, ID dupliqué) |

## Par où commencer

1. `01`, `03`, `05` et `06` d'abord : ce sont les quatre pièges qui font échouer la plupart des importateurs naïfs.
2. `09` et `10` ensuite, pour la largeur et le volume.
3. `02`, `04`, `07`, `08` en dernier : ils demandent des écrans de correction, donc ils arrivent naturellement en phase 1.

## Contrôles rapides, à faire à la main dans Excel

- **Fichier 06** : la somme de la colonne CA sur les 20 lignes de données doit faire **22 274,14 €**, exactement le TOTAL GÉNÉRAL. Si l'application trouve le double, elle a compté les sous-totaux.
- **Fichier 03** : les 24 lignes doivent toutes devenir une date de mars 2026. Si une case affiche `46093`, elle n'a pas reconnu un numéro de série Excel.
- **Fichier 10** : le tableau doit compter **49 999 lignes de données** (50 000 lignes de fichier moins la ligne 1235, vide) et signaler les 5 anomalies par leur numéro de ligne.
- **Fichier 02** : 8 valeurs de région doivent apparaître après dépliage des fusions, pas 4.

## Contenu du dossier

```
kit-corpus-phase-0/
├── README.md              ce document
├── manifeste.json         description lisible par un programme (feuille, en-tête, types, anomalies)
├── fiches/                une fiche Markdown par fichier
│   ├── 01-titre-et-commentaire.md
│   └── …
├── generer_kit_corpus.py  le générateur des dix classeurs et des fiches
├── verifier_kit.py        les 31 contrôles automatiques du kit
└── *.xlsx                 les dix classeurs
```

Pour régénérer le kit à l'identique, depuis n'importe où : `python generer_kit_corpus.py`, puis `python verifier_kit.py` pour contrôler. Les deux scripts écrivent et lisent dans leur propre dossier : on peut donc déplacer le kit entier sans rien modifier. Les deux scripts ont besoin de la bibliothèque `openpyxl` (`pip install openpyxl`, ou dans un environnement virtuel si votre Python refuse l'installation directe). La graine aléatoire est fixée à l'intérieur du générateur : deux exécutions produisent les mêmes fichiers.
