# Vérité terrain — gabarit de la tâche T0.2

Ce dossier ne contient pas de données : il contient les fiches **à remplir par
vous**, à la main, sur trois fichiers. Le but n'est pas de produire un joli
fichier, c'est de savoir ce que *vous* lisez dans un classeur, avant de le
comparer à ce que l'application et les fiches en disent.

## L'ordre, et il compte

1. Ouvrez le classeur dans Excel.
2. Remplissez son fichier `.json` ici, de votre main.
3. **Seulement ensuite**, ouvrez la fiche du kit
   (`corpus/phase-0/kit-de-depart/fiches/…`) et comparez.
4. Notez les écarts dans le champ `commentaires`.

Un écart entre votre lecture et la fiche n'est pas une faute : c'est soit une
erreur de lecture (utile à connaître), soit une ambiguïté du fichier (très utile
à connaître : c'est exactement ce que le produit devra signaler).

## Les trois fichiers

| Gabarit | Classeur | Fiche à lire en dernier |
|---|---|---|
| `01-titre-et-commentaire.json` | `01-titre-et-commentaire.xlsx` | `fiches/01-titre-et-commentaire.md` |
| `05-nombres-en-texte.json` | `05-nombres-en-texte.xlsx` | `fiches/05-nombres-en-texte.md` |
| `06-sous-totaux-au-milieu.json` | `06-sous-totaux-au-milieu.xlsx` | `fiches/06-sous-totaux-au-milieu.md` |

Le message de démarrage demande qu'au moins un des trois soit un de vos
fichiers réels. Dès que vous en avez déposé un, je crée son gabarit.

## Comment remplir

- Un champ laissé à `null` est un champ encore vide. Rien n'est prérempli :
  ce serait vous souffler la réponse.
- Les clés qui commencent par `_` sont des **commentaires**. Le produit ne les
  lit pas ; elles servent à expliquer le gabarit.
- `colonnes` : une entrée par colonne que vous jugez exploitable, dans l'ordre
  du classeur.

  ```json
  { "lettre": "B", "intitule": "Date", "type": "date", "utiliser": "oui" }
  ```

  - `type`, au choix : `texte`, `date`, `entier`, `décimal`, `pourcentage`,
    `booléen`, `inconnu`. Si vous hésitez, écrivez `inconnu` : c'est une
    information, pas un aveu.
  - `utiliser` : `oui`, `non`, ou `à demander` quand vous ne savez pas trancher.

- `lignes_a_exclure` : une entrée par ligne à écarter.

  ```json
  { "ligne": 20, "raison": "TOTAL du tableau" }
  ```

  Un tableau vide veut dire « aucune ligne à exclure ».

- `ligne_entete` : le numéro de la ligne d'intitulés, tel qu'Excel l'affiche.

L'`_exemple.json` montre un gabarit entièrement rempli. Il porte sur un
classeur imaginaire : il ne donne la réponse d'aucun des trois fichiers.

## After

Ces fichiers ne sont lus par aucun test pour l'instant, et aucun code du
produit ne s'en servira. Ils serviront en phase 1 à mesurer la détection des
en-têtes et des types : un écart y sera un vrai défaut, pas une opinion.
