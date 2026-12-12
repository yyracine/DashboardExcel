# Vérité terrain — gabarit de la tâche T0.2

Ce dossier ne contient pas de données : il contient les fiches **à remplir par
vous**, à la main, sur vos fichiers. Le but n'est pas de produire un joli
fichier, c'est de savoir ce que *vous* lisez dans un classeur, avant de le
comparer à ce que l'application et les fiches en disent.

Dix autres gabarits (fichiers `11` à `20`) portent sur les classeurs **fabriqués**
par `scripts/generer_classeurs.py` : eux ne sont pas remplis par vous, ils sont
écrits d'après le script. La section « Dix gabarits de classeurs fabriqués » plus
bas dit pourquoi et ce qu'ils valent.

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
| `VentesAgence.json` | `VentesAgence.xlsx` (fichier réel, dossier `fichiers-utilisateur/`) | `VentesAgence.md` |
| `MASSE SALARIALE.json` | `MASSE SALARIALE.xlsx` (fichier réel) | `MASSE SALARIALE.md` |
| `MENAGER POUR TCD-.json` | `MENAGER POUR TCD-.xlsx` (fichier réel) | `MENAGER POUR TCD-.md` |
| `PANNES.json` | `PANNES.xlsx` (fichier réel) | `PANNES.md` |
| `SALARIES POUR TCD-.json` | `SALARIES POUR TCD-.xlsx` (fichier réel) | `SALARIES POUR TCD-.md` |

Le message de démarrage demande qu'au moins un des trois soit un de vos fichiers réels : le gabarit `VentesAgence.json` porte sur votre classeur `VentesAgence.xlsx`, déposé dans `corpus/phase-0/fichiers-utilisateur/`. Les autres fichiers réels auront le même type de gabarit, à leur tour.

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

### Des colonnes de B à G

Six colonnes se lisent B, C, D, E, F, G : cela fait six objets, une lettre par
objet, dans cet ordre. Jamais de plage `"B-G"`. Le squelette ci-dessous donne
la forme, pas un contenu : les `…` sont à remplacer, et il ne dit rien d'aucun
des trois classeurs.

```json
"colonnes": [
  { "lettre": "B", "intitule": "…", "type": "texte", "utiliser": "oui" },
  { "lettre": "C", "intitule": "…", "type": "texte", "utiliser": "oui" },
  { "lettre": "D", "intitule": "…", "type": "texte", "utiliser": "oui" },
  { "lettre": "E", "intitule": "…", "type": "texte", "utiliser": "oui" },
  { "lettre": "F", "intitule": "…", "type": "texte", "utiliser": "non" },
  { "lettre": "G", "intitule": "…", "type": "texte", "utiliser": "à demander" }
]
```

Une colonne vide au milieu garde son entrée, avec `"utiliser": "non"` et la
raison dans `commentaires` : sauter la lettre décalerait la lecture des
colonnes suivantes. Les `type` de l'exemple sont volontairement neutres,
remplacez-les par le type que vous lisez.

### Plusieurs remarques dans `commentaires`

`commentaires` est un seul champ texte, pas une liste : les remarques se
suivent dans la même chaîne, séparées par ` ; ` ou par `\n`. Le `\n` s'écrit
barre oblique puis `n`, **à l'intérieur** des guillemets ; un vrai retour à la
ligne tapé au clavier rend le JSON invalide et le contrôle affichera
`illisible`.

```json
"commentaires": "1. En-tête sur deux lignes.\n2. Colonne vide au milieu, sans intitulé.\n3. Écart avec la fiche : le titre lu n'est pas à l'endroit annoncé."
```

Plusieurs **lignes à exclure**, elles, forment une vraie liste, une entrée par
ligne :

```json
"lignes_a_exclure": [
  { "ligne": 12, "raison": "Sous-total d'une section" },
  { "ligne": 25, "raison": "TOTAL qui referme le tableau" }
]
```

Les numéros de ligne de cet exemple (12, 25) sont inventés comme le reste :
ils ne désignent aucune ligne d'aucun des trois classeurs.

L'`_exemple.json` montre un gabarit entièrement rempli. Il porte sur un
classeur imaginaire : il ne donne la réponse d'aucun des trois fichiers.

## Dix gabarits de classeurs fabriqués (11 à 20)

Les fichiers `11-…json` à `20-…json` portent sur les dix classeurs de
`corpus/phase-0/classeurs-fabriques/`. Ils ne sont pas votre lecture :

- chaque valeur (feuille, en-tête, lignes, colonnes, lignes écartées) se lit dans
  la fonction de `scripts/generer_classeurs.py` qui écrit le classeur, et le
  champ `_source` nomme cette fonction ;
- `redige_par` le dit, et `_limite` rappelle que le classeur est inventé ;
- la sortie du détecteur n'a pas servi à les remplir : le script de mesure n'a
  été lancé qu'une fois les dix fichiers écrits.

Ils servent à savoir si le détecteur lit ce que le script a écrit, pas à
remplacer votre lecture d'un vrai classeur.

| Gabarit | Piège du classeur fabriqué |
|---|---|
| `11-ventes-titre-et-date-texte.json` | titre fusionné, dates en texte, TOTAL |
| `12-effectifs-deux-niveaux.json` | en-tête sur deux niveaux, fusions |
| `13-stock-fusions-et-lignes-vides.json` | familles fusionnées, lignes vides |
| `14-clients-dates-ambigues.json` | dates ambiguës, montants texte |
| `15-notes-sous-totaux-au-milieu.json` | moyennes au milieu du tableau |
| `16-commandes-plusieurs-feuilles.json` | trois feuilles, dont une vide |
| `17-salaries-doublons-et-casse.json` | doublons de casse et d'accent |
| `18-budget-colonnes-creuses.json` | colonne vide au milieu |
| `19-mesures-formules-sans-valeur.json` | formules sans valeur calculée |
| `20-interventions-sous-total.json` | sous-totaux, TOTAL en formule |

Mesure des dix fichiers avec `scripts/mesurer_detection.py --dossier
corpus/phase-0/classeurs-fabriques` : 83 concordances, 0 écart, code 0.

## After

Ces gabarits ne sont lus par aucun test automatique : c'est
`scripts/mesurer_detection.py` qui les lit, à la demande, et il ne modifie rien.
Un écart y est un vrai défaut, pas une opinion.
