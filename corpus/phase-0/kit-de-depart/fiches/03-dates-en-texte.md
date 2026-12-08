# 03-dates-en-texte.xlsx

- **Feuille à importer :** Factures
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 24
- **Feuilles du classeur :** Factures (25×3)

## Le piège

La même colonne mélange six écritures de date : texte français, texte ISO, texte en toutes lettres, texte sur deux chiffres, vraie date Excel, et numéro de série Excel stocké en nombre (46093).

## Ce que l'application doit répondre

Convertir les 24 lignes en une date unique, et lister explicitement les 3 numéros de série reconnus comme dates (46093, 46096, 46101) au lieu de les traiter comme des nombres. Si l'application affiche 46093 dans la colonne des dates, elle a échoué.

## Vérité terrain de référence

- **Types attendus :** Date = date ; Facture = texte ; Montant = décimal.
- **Lignes à exclure :** Aucune.

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- 6 écritures de dates différentes dans une seule colonne
- 3 numéros de série Excel stockés en nombres (46093, 46096, 46101)
- cellules texte et cellules date mélangées dans la même colonne

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
