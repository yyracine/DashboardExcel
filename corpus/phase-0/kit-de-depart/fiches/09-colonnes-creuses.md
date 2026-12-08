# 09-colonnes-creuses.xlsx

- **Feuille à importer :** Export large
- **Ligne d'en-tête :** 3
- **Lignes de données attendues :** 300
- **Feuilles du classeur :** Export large (303×35)

## Le piège

35 colonnes dont 25 quasi vides (une seule valeur dans la colonne 20), titre en ligne 1, en-tête en ligne 3, colonne 10 sans intitulé, taux de remplissage très inégal (date 90 %, CA 67 %, marge 80 %), et trois valeurs aberrantes dans le chiffre d'affaires.

## Ce que l'application doit répondre

Masquer ou proposer d'écarter les colonnes vides, afficher le taux de remplissage par colonne, et signaler 999999, -1 et 0 comme valeurs à vérifier sans les supprimer. Une moyenne calculée avec 999999 est fausse : c'est exactement ce que l'application doit empêcher de publier sans avertissement.

## Vérité terrain de référence

- **Types attendus :** Code client = texte ; Nom = texte ; Ville = texte ; Segment = texte ; Date ouverture = date ; Chiffre d'affaires = décimal ; Marge = décimal ; Commentaire interne = texte ; Téléphone = texte ; colonne 10 = texte.
- **Lignes à exclure :** Colonnes 11 à 35 (vides ou à une seule valeur).

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- titre en ligne 1, en-tête en ligne 3
- colonne 10 sans intitulé
- 25 colonnes quasi vides
- 3 valeurs aberrantes (999999, -1, 0)
- colonnes à remplissage partiel (90 %, 67 %, 80 %)

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
