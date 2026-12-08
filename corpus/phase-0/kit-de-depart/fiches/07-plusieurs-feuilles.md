# 07-plusieurs-feuilles.xlsx

- **Feuille à importer :** Données
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 10
- **Feuilles du classeur :** Données (11×5), TCD (8×2), Brouillon (1×1), Notes (4×1), Référentiel (5×2, masquée)

## Le piège

Quatre feuilles visibles dont deux qui ne sont pas des données (TCD, Notes) et une feuille vide (Brouillon), plus une feuille masquée (Référentiel).

## Ce que l'application doit répondre

Lister les feuilles avec leurs dimensions et leur contenu probable, proposer « Données » en premier, et ne jamais importer silencieusement le TCD ni la feuille Notes. Signaler l'existence de la feuille masquée sans l'ouvrir d'office.

## Vérité terrain de référence

- **Types attendus :** Code = texte ; Libellé = texte ; Famille = texte ; Prix unitaire = décimal ; Stock = entier.
- **Lignes à exclure :** Feuilles TCD, Notes, Brouillon et Référentiel : hors périmètre.

> À remplir d'abord par vous-même, sans regarder cette fiche : c'est l'exercice
> de la tâche T0.2. Comparez ensuite. Un écart est soit une erreur de votre
> lecture, soit une ambiguïté du fichier — dans les deux cas, c'est utile.

## Anomalies présentes dans le fichier

- feuille TCD (agrégats, pas des données)
- feuille Brouillon vide
- feuille Notes en texte libre
- feuille Référentiel masquée

## Ce qui compte pour la validation

- Le nombre de lignes retenues et la ligne d'en-tête doivent être exacts.
- Aucune anomalie ne doit être corrigée en silence : chacune doit apparaître à l'écran, avec la ligne concernée.
- En cas de doute non résolvable, l'application pose une question.
