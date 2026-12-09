# SALARIES POUR TCD-.xlsx

Faits mesurés le 09/12/2026 par `scripts/inventaire.py` et par lecture directe du classeur.
Aucune valeur n'est déduite : ce qui n'a pas été mesuré est écrit comme incertain.

- **Feuille à importer :** LISTE SALARIES (seule feuille)
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 28 (lignes 2 à 29)
- **Feuilles du classeur :** LISTE SALARIES (zone A1:S30, 30 lignes × 19 colonnes)

Le classeur d'origine était un `.xls` 97-2003, que `openpyxl` ne lit pas. La version lue ici
est un `.xlsx` ; la procédure de conversion est dans `corpus/phase-0/fichiers-utilisateur/LISEZ-MOI.md`.

## Le piège

Le fichier ne contient **aucun tableau croisé**, malgré son nom « POUR TCD ». Il contient en
revanche un **nom défini `BD` qui couvre `$A$1:$J$29`** : la zone des dix colonnes utiles, en-tête
compris. Ce nom aide, mais il ne dit pas que les colonnes K à S sont du décor.

**Neuf colonnes vides sans intitulé.** La zone utilisée va jusqu'à la colonne S et la ligne 30,
alors que les données s'arrêtent à la colonne J et à la ligne 29. Un lecteur qui compte la zone
annonce 19 colonnes et 30 salariés au lieu de 10 colonnes et 28 salariés.

**Le salaire est le vrai piège.** La colonne `SALAIRE ACTUEL` est stockée en nombres décimaux
à seize chiffres (par exemple `1859.1157652102197`), mais son format d'affichage est un entier
suivi de `F`, sans décimale. À l'écran, Excel montre `1 859 F` ; la cellule contient
`1859.1157652102197`. Un dashboard qui reprend l'affichage d'Excel et un dashboard qui reprend
la valeur stockée ne montrent pas le même nombre. L'unité du montant (mensuel ? annuel ?)
**n'est écrite nulle part** dans le classeur.

Deuxième fait, mesuré et non expliqué : **28 personnes, 20 salaires distincts**, avec des
répétitions exactes au chiffre près (trois fois `1859.1157652102197`, trois fois
`3253.5669258808125`, trois fois `1626.7834629404063`). Rien dans le fichier ne dit si c'est
une grille de salaires ou une saisie recopiée. L'application ne fusionne pas ces personnes.

Troisième fait : **deux salaires sortent de l'échelle**. Les lignes 3 (PDG) et 4 (DG) portent
`39509.14465429899` et `34860.974118730344`, quand les 26 autres vont de
`1394.2987116533554` à `8831.371568563183`. L'écart est cohérent avec les fonctions, mais
aucune colonne ne l'explique. Il se montre, il ne se corrige pas.

## Ce que l'application doit répondre

- Lire l'en-tête en ligne 1 et retenir **28 lignes** (2 à 29).
- **Nommer la ligne 30 comme vide et exclue**, et **nommer les colonnes K à S comme vides et sans
  intitulé**. Ne leur inventer aucun nom, ne les remplir d'aucun zéro.
- Afficher `SALAIRE ACTUEL` en disant ce qui est montré : la valeur stockée (avec ses décimales)
  ou un arrondi d'affichage. **Ne jamais laisser croire que la valeur affichée est la valeur du
  fichier.**
- Dire que **l'unité du salaire est inconnue** : pas de « par mois », pas de « par an », pas de
  multiplication par 12.
- Montrer les **deux salaires hors échelle** (lignes 3 et 4) comme un point à vérifier. Ne pas
  les corriger, ne pas les écarter d'un total sans le dire.
- **Ne pas dédoublonner** les salaires identiques : trois personnes peuvent partager le même
  salaire sans être la même personne.
- Ne rien conclure du nom du fichier : il annonce un TCD qui n'existe pas.

## Anomalies mesurées dans le fichier

- 1 ligne entièrement vide (30) et 9 colonnes entièrement vides sans intitulé (K à S)
- zone utilisée A1:S30 pour des données A1:J29
- 0 formule, 0 ligne de total, 0 cellule fusionnée, 0 ligne ou colonne masquée, 0 feuille cachée
- salaire stocké avec seize décimales, affiché sans décimale et suivi de `F`
- unité du salaire absente du classeur
- 20 salaires distincts pour 28 personnes, répétitions exactes au chiffre près
- 2 salaires très au-dessus des autres (lignes 3 et 4), sans explication dans le fichier
- nom défini `BD` = `LISTE SALARIES!$A$1:$J$29`
- aucune donnée manquante dans les 28 lignes des colonnes A à J
- types mesurés : NOM, SEXE, FONCTION, AGENCE, DIPLÔME, SITUATION FAMILIALE = texte ;
  SALAIRE ACTUEL = décimal ; ANCIENNETE, AGE, ENFANTS = entier
- 6 agences : PARIS 13, USINE 8, RENNES 3, LILLE 2, LYON 1, NICE 1 (total 28)

## Ce qui compte pour la validation

- **28 lignes retenues**, en-tête en ligne 1, ligne 30 et colonnes K à S nommées vides.
- Salaire affiché avec **sa source dite** (valeur stockée ou arrondi) et **son unité marquée
  inconnue**.
- Les **deux salaires hors échelle visibles**, jamais corrigés ni écartés en silence.
- Aucun dédoublonnage des salaires ni des personnes.
- Aucune valeur inventée pour les colonnes vides.
