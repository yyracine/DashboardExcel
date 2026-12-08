# Spécification fonctionnelle et technique

**Application :** générateur de dashboard à partir d'un fichier Excel
**Version du document :** 1.0
**Date :** 7 décembre 2026

---

## 1. Objet et vision

L'application permet à un utilisateur non technique d'importer un fichier Excel et d'obtenir, en quelques étapes guidées, un dashboard pertinent, exportable en PDF et en Word.

Le principe central est la **confiance** : l'application ne produit jamais un chiffre qui ne vient pas d'un calcul réel sur les données de l'utilisateur. Chaque fois qu'elle hésite, elle le dit et laisse la décision à l'utilisateur.

Le parcours cible tient en cinq étapes :

1. Importer le fichier
2. Valider la lecture du tableau (colonnes, types, intitulés)
3. Définir ses requêtes
4. Choisir la mise en forme du résultat (graphique, chiffre, tableau, mixte)
5. Télécharger le dashboard (PDF ou Word)

---

## 2. Principes directeurs

Ces trois règles priment sur toute autre considération et doivent être rappelées dans les arbitrages de développement.

**P1 — Déterministe d'abord.** Les types, les agrégats, les graphiques et les exports sont produits par du code déterministe. L'IA n'intervient que sur trois usages encadrés : proposer des intitulés lisibles, suggérer des requêtes, rédiger le commentaire d'analyse.

**P2 — Aucun chiffre sans calcul.** Tout nombre affiché (à l'écran, dans un graphique, dans un texte d'analyse, dans un export) provient d'un résultat calculé et stocké. Le module de rédaction ne reçoit que des résultats déjà calculés et n'a pas accès aux données brutes.

**P3 — Le doute est visible et réversible.** Toute ambiguïté détectée est signalée à l'utilisateur. Toute transformation appliquée aux données est affichée et annulable. Aucun nettoyage silencieux.

---

## 3. Périmètre

### 3.1 Dans le périmètre de la version 1 (MVP)

- Import d'un fichier `.xlsx` / `.xls` / `.csv`
- Lecture d'une feuille à la fois, avec sélection de la feuille par l'utilisateur
- Détection automatique de la zone de données et des en-têtes
- Écran de validation des colonnes : type, intitulé, rôle, colonnes ignorées
- Constructeur de requête structuré (dimensions, mesures, agrégations, filtres, axe temporel)
- 4 rendus : graphique, chiffre clé, tableau, graphique + tableau
- Texte d'analyse sous chaque visuel
- Suggestion de requêtes complémentaires, à accepter ou refuser
- Tableau de bord assemblé (ordre des blocs, titres modifiables)
- Export PDF et export Word
- Sauvegarde du « contrat de dataset » pour réutilisation sur un fichier similaire

### 3.2 Hors périmètre de la version 1

- Comptes multi-utilisateurs, partage par lien, gestion d'équipe
- Connexion à des bases de données ou à Google Sheets
- Actualisation automatique planifiée des dashboards
- Requêtes en langage naturel libre (voir §6.4 pour la porte de sortie prévue)
- Application mobile native
- Plusieurs feuilles fusionnées dans un même dashboard

### 3.3 Contraintes non fonctionnelles

| Sujet | Exigence |
|---|---|
| Taille de fichier | Jusqu'à 100 000 lignes sans dégradation perceptible de l'interface |
| Temps de première analyse | Moins de 15 secondes pour un fichier de 50 000 lignes |
| Confidentialité | Aucune ligne de données brute transmise à un service d'IA externe |
| Conservation | Fichier source supprimable par l'utilisateur à tout moment |
| Langue de l'interface | Français |

---

## 4. Fonctionnalités détaillées

### F1 — Import du fichier

L'utilisateur dépose ou sélectionne un fichier. L'application affiche immédiatement : nom du fichier, taille, liste des feuilles détectées, nombre de lignes et de colonnes par feuille.

Règles :
- Si le fichier est protégé par mot de passe ou corrompu, message d'erreur explicite, jamais un échec silencieux.
- Si le fichier contient plusieurs feuilles, l'utilisateur choisit la feuille à analyser. Aucune sélection automatique imposée.
- Les formules sont lues à leur **valeur calculée** ; les formules non calculées (fichier enregistré sans cache) sont signalées comme telles.

### F2 — Détection de la zone de données

Le moteur identifie la région du tableau : ligne d'en-tête, première et dernière ligne de données, première et dernière colonne utile.

Règles :
- Ne pas supposer que la ligne 1 est l'en-tête. Le moteur note un score de confiance sur la ligne d'en-tête retenue.
- Détecter et exclure par défaut, en les signalant : lignes vides, lignes de totaux et sous-totaux, colonnes entièrement vides.
- Si le score de confiance est faible, afficher un encadré « Zone détectée — à vérifier » avec la possibilité de redéfinir manuellement la plage.
- Conserver la trace de la zone retenue dans le contrat de dataset.

### F3 — Profilage des colonnes

Pour chaque colonne, le moteur produit un profil : type probable, taux de complétude, nombre de valeurs distinctes, valeurs les plus fréquentes, min/max pour les numériques, plage de dates pour les temporelles, présence de valeurs non parsables.

Règles de typage : `texte`, `entier`, `décimal`, `date`, `booléen`, `catégorie` (texte à faible cardinalité), `identifiant` (valeurs uniques, jamais agrégeable).

Le moteur attribue aussi un **rôle suggéré** : dimension (axe d'analyse), mesure (valeur à agréger), date, identifiant, colonne à ignorer.

Chaque profil porte un **indicateur de confiance** exprimé simplement : *fiable*, *à vérifier*, *ambigu*. Une colonne dont 4 valeurs sur 100 ne sont pas parsables en nombre est marquée *ambiguë* avec la liste des valeurs fautives.

### F4 — Écran de validation des colonnes

C'est l'écran le plus important du produit. L'utilisateur y voit un tableau éditable : nom technique, intitulé proposé (modifiable), type détecté (modifiable via menu), rôle suggéré (modifiable), complétude, alertes.

Règles :
- Un aperçu des 20 premières valeurs de la colonne est visible à côté du réglage.
- Les lignes marquées *ambigues* sont visuellement prioritaires (regroupées en haut ou mises en évidence).
- Les modifications de type recalculent immédiatement le profil et signalent les valeurs qui ne passeront pas (par exemple, passer une colonne en `date` alors que 12 valeurs sont du texte libre).
- Le bouton de validation reste désactivé tant que des colonnes sont en conflit bloquant (type `date` avec 0 valeur valide, par exemple), avec un message qui explique quoi corriger.
- Possibilité d'ignorer une colonne, de la renommer, et d'exclure des lignes (filtre d'exclusion simple).
- À la validation, le **contrat de dataset** est figé et versionné.

### F5 — Constructeur de requête structuré

Une requête se compose de :

| Élément | Obligatoire | Détail |
|---|---|---|
| Nom de la requête | Oui | Titre lisible, modifiable |
| Dimensions | Non (0 à 2) | Colonnes de type dimension, catégorie ou date |
| Mesures | Oui (au moins 1) | Colonne mesure + agrégation (somme, moyenne, médiane, compte, compte distinct, min, max) |
| Filtres | Non | Colonne, opérateur (=, ≠, >, <, entre, contient, date entre), valeur |
| Axe temporel | Non | Colonne date servant d'axe de série |

Règles :
- L'interface est entièrement guidée par menus : aucune syntaxe à saisir.
- Chaque modification affiche un aperçu du résultat (nombre de lignes agrégées) avant validation.
- Une requête qui ne renvoie aucune ligne affiche « Aucun résultat avec ces critères » et propose de retirer un filtre, sans considérer cela comme une erreur bloquante.
- La définition de la requête est stockée en JSON, réutilisable et auditable.

### F6 — Suggestion de requêtes complémentaires

Après validation des premières requêtes, l'application propose des analyses supplémentaires.

Règles de génération (déterministes, pas de génération libre) :
- Si une colonne date existe : tendance de la mesure principale dans le temps.
- Si une dimension a une cardinalité entre 2 et 20 : répartition de la mesure par cette dimension.
- Si une deuxième dimension existe : comparaison croisée des deux meilleures dimensions.
- Si une mesure a une forte dispersion : analyse des extrêmes (top 10 / bottom 10).
- Si deux mesures numériques coexistent : comparaison de leurs évolutions.

Chaque suggestion est présentée avec son intitulé, sa définition en clair (« Somme du CA par région en 2025 ») et un bouton *Ajouter au dashboard* / *Ignorer*. Une suggestion refusée n'est pas re-proposée.

### F7 — Choix du rendu visuel

Pour chaque requête validée, l'utilisateur choisit : `graphique`, `chiffre clé`, `tableau`, `graphique + tableau`. Une suggestion est mise en avant par défaut selon des règles simples :

| Situation | Rendu suggéré |
|---|---|
| 1 mesure agrégée, aucune dimension | Chiffre clé |
| 1 dimension catégorielle, 1 mesure | Barres |
| Colonne date sur l'axe | Courbe |
| 2 dimensions | Barres groupées ou empilées |
| Plus de 15 catégories | Top 10 + « Autres » |
| Demande explicite de détail | Tableau, ou graphique + tableau |

Règles : l'utilisateur peut toujours changer, et le changement est conservé. Les couleurs suivent une palette unique et cohérente sur tout le dashboard. Les libellés d'axes et les unités sont repris des intitulés validés.

### F8 — Texte d'analyse sous chaque visuel

Chaque bloc du dashboard est accompagné d'un commentaire de 2 à 5 phrases.

Règles :
- Le commentaire est généré à partir d'un **dictionnaire de résultats calculés** : total, min, max, moyenne, variation par rapport à la période précédente, part des 3 premiers, concentration, tendance, valeurs extrêmes.
- Le modèle de rédaction reçoit ce dictionnaire et les intitulés, jamais les lignes de données.
- Toute affirmation doit être rattachable à une entrée du dictionnaire. Les nombres sont insérés littéralement depuis les résultats calculés.
- Si les données ne permettent pas une affirmation (pas d'axe temporel, par exemple), le texte ne parle pas de tendance.
- Relecture possible : l'utilisateur peut masquer ou réécrire le commentaire.

### F9 — Assemblage et export

L'utilisateur organise son dashboard : titre, sous-titre, ordre des blocs, taille des blocs, commentaires visibles ou non.

Export PDF :
- Rendu depuis une page dédiée « impression », via un navigateur headless.
- En-tête avec titre, date de génération, nom du fichier source et période couverte.
- Sauts de page maîtrisés : un bloc n'est jamais coupé en deux.
- Graphiques exportés en vectoriel ou haute résolution (≥ 2× la taille d'affichage).

Export Word :
- Document natif : vrais tableaux, vraies images, vrais titres.
- Même ordre de blocs, mêmes textes d'analyse, mêmes titres.
- Pagination propre, images non déformées.

Règles communes : le fichier exporté indique toujours la source et la date de génération, et conserve les intitulés validés par l'utilisateur. Les exports sont générés côté serveur et supprimables par l'utilisateur.

---

## 5. Écrans

Chaque écran est décrit par son objectif, son contenu et ses états obligatoires. Les états « chargement », « vide » et « erreur » sont à prévoir dès la conception, pas après.

### E1 — Accueil et import

**Objectif :** déposer un fichier et lancer l'analyse.

**Contenu :** zone de dépôt plein écran, bouton *Choisir un fichier*, mention des formats acceptés, rappel de la politique de confidentialité, lien vers un fichier d'exemple.

**Actions :** déposer, sélectionner, supprimer le fichier avant analyse.

**États :** dépôt en cours, fichier refusé (format, taille, fichier protégé) avec explication, chargement de l'analyse avec progression.

### E2 — Choix de la feuille et de la zone

**Objectif :** confirmer ce que l'application a compris du fichier.

**Contenu :** liste des feuilles avec nombre de lignes et de colonnes ; pour la feuille choisie, aperçu du haut du tableau avec la zone détectée surlignée ; encadré de confiance (*Zone détectée*, *Zone à vérifier*) ; réglage manuel de la ligne d'en-tête et de la plage.

**Actions :** changer de feuille, déplacer l'en-tête, ajuster la plage, poursuivre.

**États :** zone détectée avec confiance élevée (encadré discret), confiance faible (encadré d'avertissement prioritaire), plusieurs zones candidates proposées (l'utilisateur choisit).

### E3 — Validation des colonnes

**Objectif :** figer le contrat de dataset.

**Contenu :** tableau éditable des colonnes — intitulé proposé, type (menu), rôle (menu), complétude, badge de confiance, alerte éventuelle ; panneau latéral d'aperçu des valeurs de la colonne sélectionnée avec mise en évidence des valeurs non parsables ; liste des lignes exclues ; bouton *Valider le tableau*.

**Actions :** renommer, changer le type, changer le rôle, ignorer une colonne, exclure des lignes, valider.

**États :** aucune alerte (validation directe), alertes non bloquantes (bandeau jaune, validation possible), conflit bloquant (validation désactivée + explication de la correction attendue).

### E4 — Constructeur de requêtes

**Objectif :** créer les analyses voulues.

**Contenu :** liste des requêtes déjà créées à gauche ; panneau de définition à droite (nom, dimensions, mesures et agrégations, filtres) ; aperçu du résultat en bas (tableau agrégé des 20 premières lignes + nombre de lignes de résultat).

**Actions :** ajouter, dupliquer, modifier, supprimer, réordonner une requête ; valider une requête.

**États :** aucune requête (écran d'invitation avec un exemple cliquable), requête incomplète (mesure manquante signalée), requête sans résultat (message explicite + suggestion de retirer un filtre), erreur de calcul (message technique traduit en langage clair).

### E5 — Choix du rendu

**Objectif :** décider de la forme du résultat.

**Contenu :** les quatre options de rendu en vignettes, celle suggérée mise en avant ; aperçu réel du visuel avec les données de la requête ; réglages simples (titre du bloc, tri, top N, unité, format de nombre).

**Actions :** choisir le rendu, régler l'affichage, revenir à la requête, valider le bloc.

**États :** rendu non pertinent (par exemple courbe sans axe temporel) signalé avec une alternative proposée.

### E6 — Suggestions

**Objectif :** enrichir le dashboard sans imposer.

**Contenu :** liste de suggestions avec intitulé, définition en clair, aperçu miniature et bouton *Ajouter* / *Ignorer* ; possibilité de tout ignorer en un clic.

**Actions :** ajouter, ignorer, prévisualiser.

**États :** aucune suggestion disponible (message neutre, pas un écran vide), suggestion déjà ignorée non re-proposée.

### E7 — Assemblage du dashboard

**Objectif :** composer la page finale.

**Contenu :** zone de composition en glisser-déposer avec un bloc par requête (visuel + commentaire) ; champs titre et sous-titre ; réglages par bloc (taille, commentaire visible ou masqué) ; bouton *Aperçu complet*.

**Actions :** réordonner, redimensionner, renommer, masquer un commentaire, supprimer un bloc, prévisualiser.

**États :** dashboard vide, dashboard avec un seul bloc (mise en page adaptée), alerte si un bloc n'a pas de données.

### E8 — Export

**Objectif :** télécharger le résultat.

**Contenu :** choix PDF / Word, options (orientation, période affichée, commentaires inclus), bouton *Générer*, zone de téléchargement avec historique des exports récents.

**Actions :** générer, télécharger, supprimer un export, relancer.

**États :** génération en cours, échec de génération avec message clair et bouton *Réessayer*, export prêt.

---

## 6. Données, requêtes et garde-fous anti-hallucination

### 6.1 Le contrat de dataset

Objet JSON versionné, produit à la validation des colonnes (E3), qui décrit tout ce que l'application sait du fichier. C'est la source de vérité unique pour la suite du parcours.

```json
{
  "version": 1,
  "source": { "file": "ventes-2025.xlsx", "sheet": "Ventes", "zone": "A3:H4210" },
  "columns": [
    { "name": "Region", "label": "Région", "type": "category", "role": "dimension", "confidence": "high" },
    { "name": "Date", "label": "Date de vente", "type": "date", "role": "date", "confidence": "high" },
    { "name": "CA", "label": "Chiffre d'affaires", "type": "decimal", "role": "measure", "confidence": "medium", "warnings": ["12 valeurs non numériques sur 4 207"] }
  ],
  "excludedRows": [ ],
  "createdAt": "2026-12-07T10:12:00Z"
}
```

Ce contrat permet de rejouer un fichier ultérieur de même structure, de reproduire un dashboard à l'identique, et de justifier chaque choix devant l'utilisateur.

### 6.2 Le modèle de requête

```json
{
  "id": "q3",
  "name": "CA par région en 2025",
  "dimensions": [ { "column": "Region" } ],
  "measures": [ { "column": "CA", "agg": "sum" } ],
  "filters": [ { "column": "Date", "op": "between", "value": ["2025-01-01", "2025-12-31"] } ],
  "timeAxis": null,
  "render": "bar"
}
```

Aucune requête n'est écrite en SQL par l'utilisateur ni par un modèle de langage. L'application traduit ce JSON en SQL sur une base analytique locale, en échappant systématiquement les identifiants et les valeurs.

### 6.3 Le dictionnaire de résultats

Avant toute rédaction, le moteur calcule et stocke un objet de faits par requête : total, nombre de lignes, min, max, moyenne, médiane, part des 3 premiers, concentration, variation sur la période précédente si l'axe temporel existe, liste des extrêmes. C'est **le seul** contenu transmis au module de rédaction, avec les intitulés validés.

### 6.4 Traçabilité et porte de sortie vers le langage naturel

Chaque bloc du dashboard conserve le lien vers sa requête, le contrat de dataset et le dictionnaire de faits, ce qui rend tout chiffre cliquable et vérifiable (« d'où vient ce 42 % ? »).

Si une saisie en langage naturel est ajoutée en version ultérieure, elle doit produire **ce JSON de requête**, jamais du SQL, puis être validée contre le contrat de dataset (colonnes existantes, types compatibles) avant exécution. Toute production invalide est rejetée avec une demande de reformulation.

---

## 7. Architecture technique recommandée

| Couche | Choix | Justification |
|---|---|---|
| Interface | React ou Next.js | Écosystème riche pour les grilles éditables et les graphiques |
| Grille de validation | AG Grid (ou Handsontable) | Édition de cellules, aperçus, virtualisation sur gros volumes |
| Graphiques | ECharts (ou Recharts) | Export SVG natif, indispensable pour un PDF net |
| Backend | Python + FastAPI | Écosystème de traitement de données le plus mature |
| Lecture Excel | openpyxl + pandas (inspection fine) | Gestion des feuilles, cellules fusionnées, valeurs calculées |
| Moteur analytique | DuckDB | Lecture Excel/Parquet, agrégats rapides, SQL paramétré |
| Rédaction assistée | Modèle de langage, entrée limitée au dictionnaire de faits | Respect du principe P2 |
| Export Word | python-docx | Vrais tableaux et images, document éditable |
| Export PDF | Page HTML d'impression rendue par Chromium headless | Contrôle des sauts de page et de la qualité |

**Variante à considérer :** traitement entièrement côté navigateur avec DuckDB-WASM et SheetJS. Aucun fichier envoyé au serveur, argument de confidentialité très fort, mais limité en taille et plus coûteux à développer. À garder comme option de version 2 si la cible est sensible (RH, santé, finance).

**Points d'attention techniques :**
- Toujours lire la valeur calculée des formules, et signaler les formules non calculées.
- Détecter les dates stockées en nombre (numéro de série Excel) et les convertir explicitement, avec confirmation de l'utilisateur en cas d'ambiguïté jour/mois.
- Prévisualiser au maximum 1 000 lignes à l'écran ; tous les agrégats se font côté moteur.
- Ne jamais transmettre de lignes de données au service d'IA : uniquement noms de colonnes, types, cardinalités, statistiques agrégées et dictionnaire de faits.

---

## 8. Ordre de développement

Le découpage est volontairement vertical : chaque phase produit quelque chose d'utilisable de bout en bout. Les durées sont indicatives et supposent une personne à temps plein.

### Phase 0 — Socle et corpus de test (1 semaine)

Constituer un corpus de 15 à 20 fichiers Excel réels et difficiles : en-têtes décalés, cellules fusionnées, lignes de totaux, colonnes mixtes, dates en nombres, plusieurs feuilles, accents et encodages variés. Mettre en place le squelette technique (backend, frontend, stockage local).

*Sortie : le corpus est versionné et chaque fichier a une fiche décrivant le piège qu'il contient.*

### Phase 1 — Import, détection et validation des colonnes (3 à 4 semaines)

Écrans E1, E2, E3 ; moteur de détection de zone et de profilage ; contrat de dataset. À la fin de cette phase, l'utilisateur peut importer un fichier et repartir avec un tableau propre et validé.

### Phase 2 — Requêtes et visualisations (3 semaines)

Écrans E4 et E5 ; constructeur structuré ; moteur d'agrégation DuckDB ; les quatre rendus ; règles de suggestion de rendu. À la fin, l'utilisateur peut produire un ensemble de visuels corrects.

### Phase 3 — Texte d'analyse, assemblage et PDF (3 semaines)

Dictionnaire de faits, module de rédaction encadré, écrans E7 et E8 (PDF), page d'impression. À la fin, l'utilisateur télécharge un dashboard PDF complet.

### Phase 4 — Word et suggestions de requêtes (2 à 3 semaines)

Export Word natif ; écran E6 et règles de suggestion déterministes. À ce stade, le parcours complet décrit en §1 est disponible.

### Phase 5 — Réutilisation et durcissement (2 semaines)

Réutilisation d'un contrat de dataset sur un fichier de même structure, gestion des erreurs, performance sur 100 000 lignes, accessibilité de base, messages en français soignés.

**Durée totale réaliste : 3 à 4 mois** pour une personne, davantage si l'équipe est junior ou si le périmètre de la phase 1 s'élargit. La phase 1 est celle qui doit être la plus soignée : c'est elle qui détermine la qualité perçue de tout le produit.

---

## 9. Critères d'acceptation

Chaque critère est vérifiable sans interprétation. Format : *Étant donné … quand … alors …*.

### Phase 1

| # | Critère |
|---|---|
| A1 | **Étant donné** un fichier dont les en-têtes sont en ligne 3, **quand** j'importe le fichier, **alors** la ligne 3 est proposée comme en-tête et la zone de données exclut les deux premières lignes. |
| A2 | **Étant donné** un fichier de 3 feuilles, **quand** j'importe le fichier, **alors** les 3 feuilles sont listées avec leur nombre de lignes et de colonnes, et aucune analyse n'est lancée avant mon choix. |
| A3 | **Étant donné** une colonne contenant 96 nombres et 4 valeurs « n/a », **quand** le profilage s'exécute, **alors** la colonne est typée `decimal` avec le badge *à vérifier* et les 4 valeurs fautives sont listées. |
| A4 | **Étant donné** une colonne de dates au format américain ambigu, **quand** le profilage détecte l'ambiguïté, **alors** l'application demande explicitement le format attendu au lieu de choisir seule. |
| A5 | **Étant donné** l'écran de validation, **quand** je change le type d'une colonne, **alors** le profil est recalculé et les valeurs incompatibles sont signalées immédiatement. |
| A6 | **Étant donné** une colonne déclarée `date` sans aucune valeur valide, **quand** j'essaie de valider, **alors** le bouton reste désactivé et un message indique précisément quoi corriger. |
| A7 | **Étant donné** une validation réussie, **quand** elle se termine, **alors** un contrat de dataset versionné est enregistré et contient la zone, les colonnes, les types, les rôles et les alertes. |
| A8 | **Étant donné** un fichier protégé par mot de passe, **quand** je l'importe, **alors** un message explicite s'affiche et l'application ne se bloque pas. |
| A9 | **Étant donné** les 20 fichiers du corpus, **quand** je lance l'analyse, **alors** aucun import ne provoque d'erreur non gérée et chaque cas ambigu produit une alerte visible. |

### Phase 2

| # | Critère |
|---|---|
| B1 | **Étant donné** une requête somme du CA par région, **quand** je l'exécute, **alors** le résultat correspond au calcul de contrôle effectué manuellement sur 3 fichiers du corpus. |
| B2 | **Étant donné** une requête sans filtre correspondant, **quand** je l'exécute, **alors** l'écran affiche « Aucun résultat avec ces critères » et propose de retirer un filtre. |
| B3 | **Étant donné** 200 catégories distinctes, **quand** je choisis un rendu graphique, **alors** seules les 10 premières sont affichées et le reste est regroupé en « Autres ». |
| B4 | **Étant donné** une mesure sans dimension, **quand** j'ouvre l'écran de rendu, **alors** le rendu « chiffre clé » est suggéré par défaut. |
| B5 | **Étant donné** un axe temporel, **quand** j'ouvre l'écran de rendu, **alors** le rendu « courbe » est suggéré par défaut. |
| B6 | **Étant donné** une requête enregistrée, **quand** je recharge l'application, **alors** la requête et son rendu sont identiques à l'enregistrement. |
| B7 | **Étant donné** une requête de 50 000 lignes, **quand** je la modifie, **alors** l'aperçu se rafraîchit en moins de 2 secondes. |

### Phase 3

| # | Critère |
|---|---|
| C1 | **Étant donné** un bloc de dashboard, **quand** le texte d'analyse est généré, **alors** chaque nombre cité se retrouve à l'identique dans le dictionnaire de faits du bloc. |
| C2 | **Étant donné** des données sans axe temporel, **quand** le texte est généré, **alors** il ne contient aucune affirmation de tendance ni d'évolution. |
| C3 | **Étant donné** un dashboard de 8 blocs, **quand** j'exporte en PDF, **alors** aucun bloc n'est coupé entre deux pages et les graphiques restent nets à l'impression. |
| C4 | **Étant donné** un export PDF, **quand** je l'ouvre, **alors** il contient le titre, la date de génération, le nom du fichier source et tous les commentaires visibles à l'écran. |
| C5 | **Étant donné** un utilisateur qui masque un commentaire, **quand** il exporte, **alors** le commentaire est absent de l'export. |

### Phase 4

| # | Critère |
|---|---|
| D1 | **Étant donné** un dashboard exporté en Word, **quand** je l'ouvre dans un traitement de texte, **alors** les tableaux sont de vrais tableaux éditables et les images ne sont pas déformées. |
| D2 | **Étant donné** deux exports du même dashboard, **quand** je les compare, **alors** l'ordre des blocs, les titres, les chiffres et les commentaires sont identiques. |
| D3 | **Étant donné** un dataset contenant une colonne date et une dimension de 8 catégories, **quand** les suggestions s'affichent, **alors** une suggestion de tendance temporelle et une suggestion de répartition figurent parmi elles. |
| D4 | **Étant donné** une suggestion ignorée, **quand** je reviens sur l'écran, **alors** elle n'est pas re-proposée. |

### Phase 5

| # | Critère |
|---|---|
| E1 | **Étant donné** un contrat de dataset enregistré, **quand** j'importe un fichier de même structure, **alors** les types et intitulés validés sont réappliqués et les colonnes manquantes ou nouvelles sont signalées. |
| E2 | **Étant donné** un fichier de 100 000 lignes, **quand** je parcours le parcours complet, **alors** aucun écran ne devient inutilisable et l'analyse initiale reste sous 15 secondes. |
| E3 | **Étant donné** n'importe quel écran, **quand** une erreur technique survient, **alors** l'utilisateur voit un message en français compréhensible et non une trace technique. |

---

## 10. Risques et parades

| Risque | Impact | Parade |
|---|---|---|
| Les fichiers réels sont plus sales que prévu | Fort | Phase 1 prioritaire, corpus de test constitué avant tout développement |
| Le texte d'analyse invente un chiffre | Très fort (confiance) | Dictionnaire de faits fermé, rejet de toute phrase non rattachable à un fait, test C1 systématique |
| L'export PDF est laid ou coupe des blocs | Moyen | Page d'impression dédiée conçue dès la phase 3, tests sur dashboards de 1 à 12 blocs |
| Le périmètre s'élargit (multi-feuilles, langage naturel, comptes) | Fort (retard) | Liste explicite du hors-périmètre §3.2, toute demande nouvelle passe en version 2 |
| L'utilisateur ne comprend pas les types proposés | Moyen | Vocabulaire simple, aperçu des valeurs systématique, exemples à côté de chaque type |
| Données sensibles envoyées à un fournisseur d'IA | Très fort (juridique) | Seuls métadonnées et agrégats transmis, jamais de lignes brutes |

---

## 11. Indicateurs de réussite

- Un utilisateur produit son premier dashboard exporté **en moins de 15 minutes** sans aide.
- Sur le corpus de test, **aucune erreur silencieuse** : toute anomalie détectée est visible à l'écran.
- **Zéro chiffre non traçable** dans les exports (contrôle automatisé sur le dictionnaire de faits).
- Taux d'acceptation des suggestions de rendu supérieur à 70 % (signe que les règles sont pertinentes).
- Taux de validation des colonnes sans correction manuelle supérieur à 60 % sur les fichiers courants, ce qui mesure la qualité du profilage.
