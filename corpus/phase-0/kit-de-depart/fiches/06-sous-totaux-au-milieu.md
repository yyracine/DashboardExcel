# 06-sous-totaux-au-milieu.xlsx

- **Feuille à importer :** Ventes 2026
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 20
- **Feuilles du classeur :** Ventes 2026 (29×5)

## Le piège

Trois sous-totaux insérés entre les blocs de données, une ligne d'en-tête répétée au milieu de la feuille (ligne 23), des lignes vides de séparation, et un TOTAL GÉNÉRAL en fin de tableau.

## Ce que l'application doit répondre

Utiliser les 20 vraies lignes de données et exclure les 4 lignes de sous-total ou total et la répétition d'en-tête. Le contrôle qui compte : la somme de la colonne CA des lignes retenues doit égaler le TOTAL GÉNÉRAL du fichier. Si elle est doublée, des sous-totaux ont été comptés.

## Vérité terrain de référence

- **Types attendus :** Date = date ; Commercial = texte ; Produit = texte ; Quantité = entier ; CA = décimal.
- **Lignes à exclure :** Lignes 7, 14, 21 (sous-totaux), 23 (en-tête répété), 29 (total général), et les lignes vides 8, 15, 22.

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- 3 sous-totaux intercalés dans le corps du tableau
- en-tête répété à la ligne 23
- lignes vides entre les blocs
- ligne TOTAL GÉNÉRAL en fin de feuille

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
