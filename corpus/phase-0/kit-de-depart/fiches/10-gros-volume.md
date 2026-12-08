# 10-gros-volume.xlsx

- **Feuille à importer :** Transactions
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 50000
- **Feuilles du classeur :** Transactions (50001×6)

## Le piège

50 000 lignes propres en apparence, avec cinq anomalies noyées : une ligne entièrement vide, deux montants en texte, une date en texte et un identifiant dupliqué. Sert au test de performance (analyse initiale, aperçu en moins de 2 secondes).

## Ce que l'application doit répondre

Traiter les 50 000 lignes sans blocage, retrouver les 5 anomalies et les citer par leur numéro de ligne. Le nombre de lignes de données attendu est 49 999 (la ligne vide compte comme une ligne du fichier mais pas comme une donnée) : tout écart doit être expliqué à l'écran.

## Vérité terrain de référence

- **Types attendus :** ID = texte ; Date = date ; Agence = texte ; Catégorie = texte ; Montant = décimal ; Statut = texte.
- **Lignes à exclure :** Ligne 1235 (ligne vide).

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- ligne 1235 entièrement vide
- montant en texte ligne 20001
- montant « n/a » ligne 31001
- date en texte ligne 45001
- identifiant dupliqué ligne 40001 (TX039999)

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
