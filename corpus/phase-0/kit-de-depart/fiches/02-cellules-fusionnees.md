# 02-cellules-fusionnees.xlsx

- **Feuille à importer :** Commandes
- **Ligne d'en-tête :** 1 et 2 (en-tête sur deux niveaux)
- **Lignes de données attendues :** 12
- **Feuilles du classeur :** Commandes (14×5)

## Le piège

En-tête sur deux lignes, dont un groupe fusionné (Ventes / Commandes + CA). La colonne Région est fusionnée sur trois lignes : la valeur n'existe que sur la première, les deux suivantes sont vides à la lecture.

## Ce que l'application doit répondre

Reconstituer un en-tête unique (Région, Ville, Mois, Commandes, CA) et propager « Nord » aux deux lignes suivantes. Une lecture naïve produit 8 lignes exploitables sur 12 et une colonne Région à moitié vide : l'application doit le voir et le dire, pas remplir au hasard.

## Vérité terrain de référence

- **Types attendus :** Région = texte ; Ville = texte ; Mois = texte (AAAA-MM) ; Commandes = entier ; CA = décimal.
- **Lignes à exclure :** Aucune ligne à exclure, mais les cellules fusionnées doivent être dépliées avant comptage.

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- en-tête sur deux lignes
- groupe d'en-tête fusionné D1:E1
- 4 blocs de cellules fusionnées dans la colonne Région

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
