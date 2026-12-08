# 05-nombres-en-texte.xlsx

- **Feuille à importer :** Montants
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 14
- **Feuilles du classeur :** Montants (15×4)

## Le piège

Trois colonnes numériques dont les valeurs sont majoritairement du texte : espaces insécables, virgule décimale, symboles € et %, « 12 k€ », négatif comptable « (1 200,00) », « 3 unités », « n/a », « NC », « n/d », tirets, cellules vides, et deux vrais nombres au milieu.

## Ce que l'application doit répondre

Proposer un type numérique, puis afficher la liste des 14 valeurs refusées avec la raison et une action (« convertir », « laisser en texte », « exclure la ligne »). « 12 k€ » doit être signalé comme ambigu (12 000 ou 12 000 € ? unité non documentée) : proposer, jamais décider. Aucun zéro de remplacement, aucune ligne supprimée en silence.

## Vérité terrain de référence

- **Types attendus :** Référence = texte ; Montant = décimal (après correction) ; Remise = pourcentage ; Quantité = entier.
- **Lignes à exclure :** Aucune ligne par défaut : c'est à l'utilisateur de trancher.

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- montants en texte avec espaces insécables et virgule décimale
- négatif comptable (1 200,00)
- « 12 k€ » (unité non documentée)
- 5 valeurs sentinelles : n/a, NC, n/d, -, vide
- « 3 unités », « 7 unités » : nombre et unité dans la même cellule
- cellules texte et nombres réels mélangés

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
