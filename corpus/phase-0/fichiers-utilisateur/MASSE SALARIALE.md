# MASSE SALARIALE.xlsx

Faits mesurés le 08/12/2026 par `scripts/inventaire.py` et par lecture directe du classeur.
Aucune valeur n'est déduite : ce qui n'a pas été mesuré est écrit comme incertain.

- **Feuille à importer :** Masse salariale-Les sous-totaux (seule feuille)
- **Ligne d'en-tête :** 2
- **Lignes de données attendues :** 15 (lignes 3 à 17)
- **Feuilles du classeur :** Masse salariale-Les sous-totaux (zone A2:F17)

## Le piège

Le nom de la feuille annonce « Les sous-totaux », mais la feuille n'en contient aucun :
zéro cellule de formule, zéro ligne de total, 15 lignes de données pleines. Un lecteur qui se
fie au nom cherchera des sous-totaux à exclure ; il n'y en a pas.

Deuxième piège, plus discret : la zone commence en **A2**, la ligne 1 est entièrement vide.
L'en-tête est donc en ligne 2, et un lecteur qui suppose « l'en-tête est toujours en ligne 1 »
prend la première personne de la liste pour un intitulé.

Troisième piège : les homonymes. La colonne A porte 15 valeurs et **12 noms bruts distincts**.
Trois noms reviennent deux fois avec des prénoms différents à chaque fois — Allard, Bibeau,
Dupuis : ce sont des personnes distinctes, pas des doublons. Un quatrième couple se ressemble
au point d'être invisible à l'œil : « Thibault » et « Thibault » suivi d'une espace. L'inventaire
annonce 11 valeurs distinctes parce qu'il normalise espaces, casse et accents ; les données
brutes en portent 12.

Détail d'affichage : l'intitulé de la colonne A est `Nom ` avec une espace finale.

## Ce que l'application doit répondre

- Lire l'en-tête en ligne 2 et **signaler la ligne 1 vide** au-dessus, sans la traiter comme une donnée.
- Retenir **15 lignes**, n'en exclure aucune.
- **Ne pas dédoublonner sur le nom** : les trois paires Allard / Bibeau / Dupuis sont des
  personnes différentes (prénoms distincts), les fusionner perdrait trois salariés.
- Signaler le couple « Thibault » / « Thibault␠ » comme **un doute à trancher** : même personne
  mal saisie, ou deux personnes homonymes ? L'application ne choisit pas, ne corrige pas
  l'espace en silence.
- Ne rien conclure du nom de la feuille : il annonce des sous-totaux qui n'existent pas.

## Anomalies mesurées dans le fichier

- ligne 1 entièrement vide, en-tête en ligne 2
- nom de feuille qui annonce des sous-totaux absents
- intitulé de colonne avec une espace finale (`Nom `)
- 3 homonymes à prénoms distincts (Allard, Bibeau, Dupuis) et 1 paire séparée par une espace (Thibault)
- aucune formule, aucune ligne de total, aucune cellule vide dans les 15 lignes de données
- types mesurés : Nom, Prenom, Sexe, Titre = texte ; Salaire, Catégorie = entier

## Ce qui compte pour la validation

- **15 lignes retenues**, en-tête en ligne 2, ligne 1 vide signalée.
- **Aucune ligne perdue** par un dédoublonnage sur le nom.
- Le doute sur « Thibault » visible à l'écran, avec ses deux lignes.
- Nom et Prénom restent deux colonnes : l'application ne fabrique pas un « nom complet ».
