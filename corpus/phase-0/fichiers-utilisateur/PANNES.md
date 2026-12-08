# PANNES.xlsx

Faits mesurés le 08/12/2026 par `scripts/inventaire.py` et par lecture directe du classeur.
Aucune valeur n'est déduite : ce qui n'a pas été mesuré est écrit comme incertain.

- **Feuille à importer :** à trancher par vous — trois feuilles se ressemblent, voir plus bas
  (proposition de ma part, à confirmer : « Pannes »)
- **Ligne d'en-tête :** 1 sur les trois feuilles qui portent des données
- **Lignes de données attendues :** 56 sur « Pannes » ; 56 aussi sur chacune des deux feuilles
  « corrigé », qui comptent 60 lignes de zone dont 4 ne sont pas des pannes
- **Feuilles du classeur :** Pannes (A1:H57), nb services corrigé (A1:H61),
  sous totaux corrigé (A1:I61), Feuil2 (A1:A1, vide), Feuil3 (A1:A1, vide)

## Le piège

**Trois feuilles se disputent le rôle de données, deux sont vides.** « Pannes » est la plus
propre ; « nb services corrigé » et « sous totaux corrigé » sont des variantes enrichies d'une
colonne Sexe, sans COUT TOTAL, avec OPERATEUR déplacé en colonne F — l'ordre des colonnes n'est
donc pas le même d'une feuille à l'autre.

Pire : ces deux feuilles contiennent **des résultats de tableau croisé glissés au milieu du
tableau**, qui ne ressemblent pas à des lignes de total. Ils se trahissent uniquement par un
libellé posé dans une colonne de données, et par leur nombre rangé dans la colonne « Service » :

| Feuille | Ligne | Libellé | Où | Nombre |
|---|---|---|---|---|
| nb services corrigé | 32 | Nombre CONDITIONNEMENT | colonne Sexe | 30 |
| nb services corrigé | 36 | Nombre EXPEDITIONS | colonne Sexe | 3 |
| nb services corrigé | 60 | Nombre FABRICATION | colonne Sexe | 23 |
| nb services corrigé | 61 | Nbval | colonne Sexe | 56 |
| sous totaux corrigé | 12 | Nombre AUTOMATISME | colonne TYPE PANNE | 10 |
| sous totaux corrigé | 48 | Nombre ELECTRICITE | colonne TYPE PANNE | 35 |
| sous totaux corrigé | 60 | Nombre MECANIQUE | colonne TYPE PANNE | 11 |
| sous totaux corrigé | 61 | Nbval | colonne TYPE PANNE | 56 |

Conséquence mesurée : la colonne « Service » de ces deux feuilles est de **type mixte** (56 textes
+ 4 entiers). Ces 4 entiers sont des comptes, pas des services. Compter 60 lignes donnerait
4 lignes fausses, et rangerait « 30 » ou « 56 » comme un service.

Autres pièges mesurés :

- **DUREE** n'est pas un nombre : ce sont des durées au format heures:minutes (0:30, 0:45, 1:00…),
  stockées comme valeur horaire. Les additionner comme des décimaux donnerait un total faux.
- **COUT PIECES** est vide **38 fois sur 56** sur « Pannes » (32 %), **42 fois sur 60** sur les
  deux feuilles corrigées. Vide n'est pas zéro : le fichier ne dit pas que la pièce ne coûte rien.
- L'intitulé de cette colonne est ` COUT PIECES`, avec une espace au début.
- **COUT TOTAL** n'existe que sur « Pannes » (colonne F) ; ailleurs la colonne F est OPERATEUR.

## Ce que l'application doit répondre

- **Choisir une feuille et le dire**, en montrant les cinq avec leur état : trois candidates,
  deux vides. Ne jamais fusionner deux feuilles de sa propre initiative.
- Sur la feuille retenue, **exclure les lignes de synthèse et les nommer** (numéro de ligne et
  libellé), exactement comme les sous-totaux du kit — même si leur libellé n'est pas dans la
  première colonne et même si le nombre est rangé dans une colonne de texte.
- Retenir **56 lignes** : 56 sur « Pannes », 60 − 4 sur chaque feuille corrigée.
- Signaler les cellules vides de **COUT PIECES** (38 ou 42 selon la feuille) : **ne pas les
  remplacer par zéro**, ne pas annoncer la colonne vide, et ne pas recalculer COUT TOTAL.
- Traiter **DUREE** comme une durée, et dire dans quelle unité le dashboard l'affiche.
- Ne pas reporter une colonne d'une feuille à l'autre : la position de OPERATEUR et de COUT TOTAL
  change selon la feuille.
- Nommer **Feuil2 et Feuil3** comme vides, sans les proposer ni les compter.

## Anomalies mesurées dans le fichier

- 5 feuilles, dont 2 entièrement vides
- 4 lignes de synthèse intercalées dans chacune des deux feuilles « corrigé » (tableau ci-dessus)
- colonne « Service » de type mixte sur les deux feuilles corrigées (56 textes, 4 entiers)
- COUT PIECES vide 38/56 et 42/60
- intitulé de colonne avec une espace au début (` COUT PIECES`)
- DUREE au format durée, pas en nombre
- ordre des colonnes différent entre « Pannes » et les feuilles corrigées
- aucune ligne entièrement vide, aucune feuille masquée, aucune ligne ni colonne masquée

## Ce qui compte pour la validation

- **56 lignes retenues** sur la feuille choisie, et la feuille choisie affichée.
- Les **4 lignes de synthèse nommées**, jamais comptées comme des pannes.
- Les **vides de COUT PIECES visibles** et jamais remplis par zéro.
- DUREE annoncée comme une durée, avec son unité.
- Un doute non résolvable (quelle feuille ?) se traduit par une **question**, pas par un choix muet.
