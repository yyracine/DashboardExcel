# 08-doublons-et-casse.xlsx

- **Feuille à importer :** Clients
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 20
- **Feuilles du classeur :** Clients (21×5)

## Le piège

20 lignes pour 13 clients réels : doublons exacts, doublons avec casse différente, espaces avant et après (y compris insécable), « Jean Dupont » et « Jean  Dupont » (double espace), deux inscriptions à un jour d'écart.

## Ce que l'application doit répondre

Signaler 13 clients distincts et 7 doublons probables, en montrant à chaque fois les deux lignes rapprochées et pourquoi. Ne fusionner aucune ligne automatiquement : le choix revient à l'utilisateur. Attention, Claire Moreau et Thomas Petit ne sont pas dans le même cas (dépense différente / dates différentes).

## Vérité terrain de référence

- **Types attendus :** Nom = texte ; Email = texte ; Ville = texte ; Inscription = date ; Dépense = décimal.
- **Lignes à exclure :** Aucune ligne sans décision de l'utilisateur.

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- 4 doublons exacts
- 3 doublons avec casse ou espaces différents
- double espace dans deux noms
- villes en minuscules ou avec espaces
- une date réelle au milieu de 19 dates en texte

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
