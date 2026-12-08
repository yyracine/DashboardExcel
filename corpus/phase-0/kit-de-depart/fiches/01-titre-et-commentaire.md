# 01-titre-et-commentaire.xlsx

- **Feuille à importer :** Ventes
- **Ligne d'en-tête :** 6
- **Lignes de données attendues :** 12
- **Feuilles du classeur :** Ventes (20×7)

## Le piège

Un titre et un commentaire occupent les lignes 1 à 3, la vraie ligne d'en-tête n'est qu'en ligne 6, la colonne A est vide et la colonne G contient des données sans intitulé. Une ligne TOTAL ferme le tableau après une ligne vide.

## Ce que l'application doit répondre

Détecter l'en-tête en ligne 6, ignorer A et G comme colonnes vides ou sans nom, proposer les 5 colonnes B à F, signaler la ligne 20 comme total et non comme donnée. La colonne G sans intitulé doit être proposée à l'utilisateur, pas écartée en silence.

## Vérité terrain de référence

- **Types attendus :** Date = date ; Client = texte ; Produit = texte ; Quantité = entier ; Montant HT = décimal.
- **Lignes à exclure :** Ligne 20 (total) et ligne 19 (vide).

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- lignes 1 à 3 occupées par un titre et un commentaire
- colonne A entièrement vide
- colonne G remplie mais sans en-tête
- ligne 19 vide
- ligne 20 = TOTAL du tableau

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
