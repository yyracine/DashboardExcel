# VentesAgence.xlsx

Faits mesurés le 08/12/2026 par `scripts/inventaire.py` et par lecture directe du classeur.
Aucune valeur n'est déduite : ce qui n'a pas été mesuré est écrit comme incertain.

- **Feuille à importer :** Factures (seule feuille)
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 47 (lignes 2 à 48)
- **Feuilles du classeur :** Factures (zone A1:G51)

## Le piège

La **zone utilisée** va jusqu'à la ligne 51 et jusqu'à la colonne G, alors que les données
s'arrêtent à la ligne 48 en colonne F. Deux conséquences mesurées : trois lignes entièrement
vides (49, 50, 51) et une colonne entièrement vide **sans intitulé** (G).

Un lecteur qui compte les lignes de la zone annonce 51 factures au lieu de 47, et sept colonnes
au lieu de six. Rien dans le fichier ne dit que ces trois lignes et cette colonne sont du décor :
c'est à l'application de le constater et de le montrer.

Rien d'autre n'est cassé : aucune formule, aucune cellule vide dans les 47 lignes de données,
aucune ligne de total, aucune feuille masquée, aucun masquage de ligne ou de colonne. Les dates
sont de vraies dates Excel (année 2008), pas du texte.

## Ce que l'application doit répondre

- Retenir **47 lignes** (2 à 48), et **nommer les lignes 49, 50, 51 comme vides et exclues**.
- **Nommer la colonne G comme vide et sans intitulé**, et ne rien y mettre. En particulier :
  ne pas lui inventer un nom, ne pas la remplir de zéros.
- Prendre les dates telles quelles ; 47 factures portent **39 dates distinctes**, plusieurs
  factures partagent donc une date : un total par jour n'est pas un total par facture.
- Ne pas dédupliquer les clients : **22 codes clients** pour 47 factures, un client revient
  plusieurs fois — c'est normal, une facture par ligne.

## Anomalies mesurées dans le fichier

- 3 lignes entièrement vides en fin de zone (49, 50, 51)
- 1 colonne entièrement vide et sans intitulé (G)
- aucune formule, aucune cellule vide dans les données, aucun total, aucun masquage

## Vérité terrain de référence — votre gabarit

Votre gabarit `tests/verite-terrain/VentesAgence.json`, rempli à la main le 08/12/2026 :

- feuille « Factures », en-tête ligne 1, lignes 2 à 48 — **identique à la mesure** ;
- six colonnes décrites dans le bon ordre avec les bons intitulés et les bons types
  (CODE FACTURE et DATE FACTURE en tête, MONTANT en dernier) — **identique à la mesure** ;
- **mais les lettres sont décalées d'une** : votre gabarit place CODE FACTURE en B, DATE FACTURE
  en C, …, MONTANT en G, alors que le classeur les porte en **A, B, C, D, E, F**. La colonne G
  est la colonne vide, sans intitulé.

Je n'ai corrigé ni votre gabarit ni la mesure : les deux sont conservés tels quels. À trancher
avec vous — soit vous avez compté à partir de 1 (1 = A), soit vous avez lu une autre vue du
classeur. Tant que ce point n'est pas tranché, la comparaison automatique des colonnes sera
fausse d'un cran, même si les intitulés concordent.

Votre `lignes_a_exclure` est vide : c'est cohérent avec une lecture « les données vont de 2 à 48 »,
puisque les lignes vides sont après la dernière ligne de données. La mesure les signale quand même,
car une zone utilisée qui déborde est un fait du fichier.

## Ce qui compte pour la validation

- **47 lignes retenues**, en-tête en ligne 1, lignes 49 à 51 exclues et nommées.
- Colonne G nommée comme vide, jamais remplie ni renommée.
- Aucune déduplication des clients, aucun regroupement de dates fait sans le dire.
- L'écart de lettres du gabarit tranché avant toute comparaison automatique des colonnes.
