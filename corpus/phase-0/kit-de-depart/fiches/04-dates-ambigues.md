# 04-dates-ambigues.xlsx

- **Feuille à importer :** Relevés
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 18
- **Feuilles du classeur :** Relevés (19×3)

## Le piège

Toutes les dates sont au format jj/mm/aaaa avec un jour inférieur à 13 : 03/04/2026 peut être le 3 avril ou le 14 mars. Aucune ligne ne permet de trancher, et les deux dernières lignes sont en ISO sans lien avec les autres.

## Ce que l'application doit répondre

Ne pas choisir. L'application doit afficher les deux lectures possibles, expliquer pourquoi elle hésite, et demander à l'utilisateur (une seule question pour toute la colonne). C'est le cas de test de la règle « le doute se voit » : décider en silence est une faute, pas une optimisation.

## Vérité terrain de référence

- **Types attendus :** Date = date (ambiguë jour/mois) ; Libellé = texte ; Montant = décimal signé.
- **Lignes à exclure :** Aucune.

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- 16 dates ambiguës jour/mois (jour <= 12)
- 2 dates ISO au milieu de la colonne
- montants négatifs légitimes

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
