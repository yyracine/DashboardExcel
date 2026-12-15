# RESUME.md — état du projet

*Lu au début de chaque session, réécrit à la fin de chaque session. Voir `AGENT.md` §8. Toute valeur ci-dessous a été observée, pas supposée.*

**Dernière mise à jour : 15 décembre 2026.** Dernier commit poussé : voir `git log -1 --oneline` (aucun hash n'est écrit ici : il deviendrait faux dès le commit suivant). État de la CI : voir la page Actions du dépôt.

---

## 1. Le but

Une application **locale** qui prend un classeur Excel importé et produit un dashboard (PDF et Word) avec ses graphiques et ses textes. Le classeur est la seule source : aucune donnée de démonstration, aucun accès réseau, aucune IA dans le chemin des données.

La règle de fond, dite « l'application n'invente rien » :

- aucun chiffre sans calcul ;
- aucune correction silencieuse — un doute, une anomalie ou un écart s'affiche ;
- une erreur se voit, avec sa cause ;
- 100 % local, sans compte, sans service externe.

Le projet est découpé en phases. **La phase 0 est close** et **la phase 1 est ouverte par T1.1** (voir §5) : un détecteur de zone et de ligne d'en-tête existe dans le produit et se mesure contre la vérité terrain et contre l'inventaire.

## 2. Ce qui existe aujourd'hui

| Élément | État |
|---|---|
| Backend `backend/app/` (FastAPI) | `GET /health` → `{statut, service, version}`, plus les routes des écrans : `GET /fichiers`, `/feuilles`, `/feuille`, `POST /zone`, `GET /dates`, `POST /dates`, `GET /colonnes`, `POST /colonne`, `POST /colonnes`. Aucune réponse ne porte un chemin de la machine (décision 12). |
| Frontend `frontend/` (Next 16, React 19, TypeScript) | Une page qui appelle le serveur, affiche l'échec s'il échoue, et n'affiche jamais « ok » par défaut. Adresse via `DASHBOARD_API_URL`. |
| `scripts/inventaire.py` | Décrit un dossier de classeurs dans un rapport Markdown : feuilles, zone, ligne d'en-tête, types, complétude, alertes. Lecture seule, ne corrige rien, ne convertit rien (décision 9). |
| `scripts/etat_phase0.py` | Dit en une page ce qui manque pour clore la phase 0. Code 0 = close, 1 = point bloquant (décision 14). |
| `scripts/comparer_verite_terrain.py` | Compare un gabarit rempli à la main avec un rapport d'inventaire. Cinq niveaux (`=`, `·`, `≠`, `?`, `…`), aucun verdict global, codes 0/1/2 (décision 28). |
| `backend/app/detection.py` | **T1.1 et T1.5.** Détecteur du produit : zone utilisée, zone utile, ligne d'en-tête avec score et confiance, lignes vides et de total nommées, colonnes vides et colonnes remplies sans intitulé nommées. Ne lit ni fiche ni nom de fichier, ne corrige rien (décisions 29 et 34). |
| `scripts/mesurer_detection.py` | **T1.1.** Met côte à côte le détecteur, la vérité terrain et l'inventaire. Niveaux `=`, `≠`, `…`, `·`, codes 0/1/2. |
| `scripts/prouver_formules.py` | **Preuve T1.5.** Fabrique un classeur avec une formule sans valeur calculée, le fait lire par le détecteur, affiche les alertes et contrôle cinq points de la décision 19. Code 0 = preuve tenue, 1 = régression. Le classeur temporaire est effacé. |
| `backend/app/dates.py` | **T1.7.** Dates : lecture d'un numéro de série Excel avec le point de départ du classeur (1900 ou 1904), question jour/mois avec ses deux lectures, application des réponses. `verifier_reponses` refuse une réponse inconnue, et sert aussi `profil_type` et `_regles_dates` : les trois routes refusent la même valeur avec la même phrase. Rien n'est converti sans réponse et aucun fichier n'est modifié (décision 36, correction de §45). |
| `backend/app/validation.py` | **T1.8 à T1.12.** Écran E3 côté serveur : colonnes de la zone avec type, rôle, complétude, confiance et alertes ; aperçu borné des valeurs avec la raison de chaque faute ; lignes écartées nommées ; question des dates reprise de T1.7 ; profil recalculé pour le type et le rôle choisis (`profil_type`) ; règles bloquantes avec leur message (`_bloquants`) ; contrat de dataset construit avec les choix de l'écran, ou refusé avec tous ses problèmes ; réponse aux dates vérifiée, enregistrée dans le contrat, et colonne reprofilée avec sa règle ; lignes écartées par vous, réunies à celles de la détection, profilées sans elles et gardées dans le contrat ; colonne sans aucune valeur laissée hors du contrat et nommée dans `colonnes_vides` (décisions 37, 39, 40, 43, 44, 45, 46 et 47). |
| `backend/app/lecture.py` | Lecture commune d'une valeur : forme affichable (toutes les décimales), vide, accents, normalisation, valeur d'une cellule par ses coordonnées. Une seule version, partagée par la détection, le profilage, les dates et l'écran E3 (décision 31). |
| `backend/app/profilage.py` | **T1.2.** Profil d'une colonne : type, complétude, cardinalité, valeur fréquente, valeurs fautives avec leur ligne. Interprète pour classer, ne convertit rien (décision 30). |
| `backend/app/contrat.py` | **T1.3 et T1.11.** Contrat de dataset : schéma strict en français, un seul vocabulaire de confiance (`fiable`, `à vérifier`, `ambigu`, celui de la détection), validation qui liste tous les problèmes, sauvegarde JSON sans écrasement et relecture ; schéma en **version 2** (`regle_dates` par colonne, version 1 toujours relue) et historique en versions numérotées, aucune réécrite (décisions 32, 43 et 44). |
| `backend/app/donnees.py` | **T1.13.** Lecture d'un classeur **avec son contrat** : la feuille et la zone viennent du contrat, la ligne d'en-tête est retrouvée par les intitulés (un ou deux niveaux), les lignes écartées ne sont pas lues, et `regle_dates` est appliquée par `dates.convertir`. Un fichier qui ne correspond plus au contrat est refusé ; une colonne hors du contrat qui porte des valeurs est nommée (décision 48). |
| `scripts/bout_en_bout.py` | **T1.13.** Parcours complet sur tout le corpus : import → détection → profilage → contrat → lecture, un bloc par classeur, puis le taux de validation sans correction manuelle. Codes 0/1/2 ; `--ordre` répond à la question jour/mois pour la mesure seulement. |
| `backend/app/importation.py` | **T1.4.** Import d'un classeur et liste des feuilles (état, lignes, colonnes, zone) ; refus nommés `absent`, `verrou`, `format`, `taille`, `protege`, `corrompu`, `illisible`, limite de 50 Mo réglable (décision 33). |
| `backend/app/ecran.py` | **T1.6.** Écran E2 côté serveur : classeurs du dossier surveillé (nom et taille, jamais un chemin), feuilles d'un classeur, état d'une feuille avec aperçu borné à 12 × 12, correction de zone en cinq nombres vérifiés en Python. Une zone corrigée porte `origine: vous` et aucun score (décision 35). |
| `frontend/app/zone/page.tsx` | **T1.6.** Page E2 : choix du classeur et de la feuille, encadré de confiance, aperçu avec la zone surlignée, cinq champs de correction, alertes, lien vers E3. Elle n'analyse rien : elle affiche ce que le serveur calcule. |
| `frontend/app/colonnes/page.tsx` | **T1.8 à T1.12.** Page E3 : tableau des colonnes (intitulé, type, rôle, complétude, badge de confiance, alertes, marque « bloquant »), aperçu des valeurs avec les fautes en rouge, question des dates avec ses deux lectures, lignes écartées, liste des conflits bloquants avec la correction attendue, bouton *Valider le tableau* désactivé pendant un conflit, contrat affiché ou refusé, réponses aux dates gardées et envoyées, numéro de version enregistré et historique du dataset, lignes écartées listées avec la possibilité d'en ajouter et de retirer les vôtres, type « vide (aucune valeur) » pour une colonne sans valeur, et colonnes laissées hors du contrat nommées après validation. |
| `tests/` | 276 tests `unittest`, dont 7 pour la comparaison de gabarits, 22 pour la détection T1.1 et T1.5, 28 pour le profilage T1.2 et T1.9, 2 pour la lecture commune, 41 pour le contrat T1.3 et T1.11, 17 pour l'import T1.4, 1 qui exécute l'outil de preuve des formules, 15 pour l'écran E2, 22 pour les dates T1.7, 69 pour l'écran E3, 12 pour la lecture d'un contrat T1.13 et 40 pour la phase 0. |
| `.github/workflows/tests.yml` | Suite complète à chaque push, `ubuntu-latest` + Python 3.13, `timeout-minutes: 10` (décision 23). |
| `DECISIONS.md` | 52 arbitrages, chacun avec les options, la décision, les raisons, les conséquences. |
| `corpus/phase-0/kit-de-depart/` | 10 classeurs fictifs avec 5 pièges, stables byte pour byte (SHA-256 `d4684841…92b4cc`). |

## 3. Le corpus

- **Kit de départ : 10 classeurs sur 10**, intouchables, vérifiés par empreinte.
- **Fichiers réels : 5 lisibles sur 5 demandés.** Déposés dans `corpus/phase-0/fichiers-utilisateur/` : `MASSE SALARIALE.xlsx`, `MENAGER POUR TCD-.xlsx`, `PANNES.xlsx`, `VentesAgence.xlsx`, `SALARIES POUR TCD-.xlsx` — chacun avec sa fiche `.md` (le piège du fichier et ce que l'application devrait répondre).
- **`SALARIES POUR TCD-.xls` est devenu `.xlsx`** : l'utilisateur l'a converti depuis Excel (procédure dans `LISEZ-MOI.md`). La phase 0 ne compte plus de fichier non lu.
- Les classeurs réels ne sont **jamais versionnés** : `.gitignore` n'autorise que les `.md` dans ce dossier (décision 15).

Pièges mesurés sur les fichiers réels : MASSE SALARIALE 15 lignes avec en-tête ligne 2 ; MENAGER 14 lignes ; PANNES 5 feuilles dont 2 vides et une colonne ` COUT PIECES` à espace initial ; VentesAgence 47 lignes (2–48), zone A1:G51, colonne G vide ; SALARIES 28 lignes (2–29) en en-tête ligne 1, zone A1:S30 donc 1 ligne et 9 colonnes vides sans intitulé, salaire stocké avec seize décimales mais affiché en entier suivi de `F`, unité absente, 20 salaires distincts pour 28 personnes, 2 salaires hors échelle (lignes 3 et 4) et aucun tableau croisé malgré le nom du fichier.

## 4. La vérité terrain

Dossier `tests/verite-terrain/`, avec son `LISEZ-MOI.md`. Un gabarit se remplit **à la main, classeur ouvert, avant de lire la fiche du piège** : sinon la mesure est circulaire (décision 28).

| Gabarit | État |
|---|---|
| `_exemple.json` | Rempli, sur un classeur **imaginaire** (ne souffle aucune réponse). |
| `VentesAgence.json` | Rempli, commité. Colonnes lues A→F, écart tranché le 08/12/2026 (décision 27). |
| `01-titre-et-commentaire.json` | Rempli par l'utilisateur — **modifié, non commité**. |
| `05-nombres-en-texte.json` | Rempli par l'utilisateur — **modifié, non commité**. |
| `06-sous-totaux-au-milieu.json` | Rempli par l'utilisateur — **modifié, non commité**. |
| `11-…` à `20-…` | Dix gabarits des classeurs **fabriqués** (décision 42), écrits d'après `scripts/generer_classeurs.py` ; la mesure du dossier sort en code 0. Ils ne remplacent aucun gabarit réel. |
| `MASSE SALARIALE.json` | Vide : `redige_par`, `redige_le`, `feuille`, `ligne_entete`, `colonnes`. |
| `MENAGER POUR TCD-.json` | Vide : mêmes champs. |
| `PANNES.json` | Vide : mêmes champs sauf `feuille` (5 feuilles dans le classeur). |

## 5. Où en est la phase 0

**Phase 0 close.** Dernière exécution de `.venv/Scripts/python scripts/etat_phase0.py` (09/12/2026) → **code de sortie 0** :

```
État de la phase 0 — 2026-12-09
[OK  ] Kit de départ : 10 classeur(s) sur 10
[OK  ] Fichiers réels : 5 déposé(s) (minimum 5) ; total 15 (minimum 15)
        · phase 1 (décision 16) : 5/15 fichier(s) réel(s), trop peu pour juger la détection — indicatif, ne bloque pas la phase 0.
[OK  ] Fiches des fichiers réels : 5 fiche(s) pour 5 classeur(s)
[OK  ] Vérité terrain : 4 gabarit(s) rempli(s) sur 3 demandés, dont 1 sur un fichier réel
Phase 0 close : tout ce que ce contrôle sait vérifier est rempli.
CODE=0
```

Suite de tests, relancée le 09/12/2026 : `.venv/Scripts/python -m unittest discover -s tests` → `Ran 47 tests in 31.408s / OK`, code 0.
Contrôle du kit après ces commandes : `git status --short corpus/phase-0/kit-de-depart/ | wc -l` → `0`.

Ce qui n'est **pas** bloquant : trois gabarits réels restent vides (MASSE SALARIALE, MENAGER, PANNES) et il n'y a que 5 fichiers réels sur les 15 de la décision 16. Ces deux points ne bloquent pas la phase 0 ; ils limitent ce qu'on pourra affirmer sur la phase 1.

### 5 bis. T1.1 — détection de zone et d'en-tête (10/12/2026)

Sur les **5 classeurs réels**, `scripts/mesurer_detection.py` → **code 2** : 24 concordances, **0 écart**, 4 gabarits vides. Ce que le détecteur a proposé :

| Classeur | Feuille | En-tête | Zone utile | Données | Retenues | Confiance |
|---|---|---|---|---|---|---|
| MASSE SALARIALE | Masse salariale-Les sous-totaux | 2 | A2:F17 | 3–17 | 15 | fiable (0,90) |
| MENAGER POUR TCD- | saisie | 1 | A1:F15 | 2–15 | 14 | fiable (0,93) |
| PANNES | Pannes | 1 | A1:H57 | 2–57 | 56 | fiable (0,94) |
| SALARIES POUR TCD- | LISTE SALARIES | 1 | A1:J29 | 2–29 | 28 | fiable (0,91) |
| VentesAgence | Factures | 1 | A1:F48 | 2–48 | 47 | fiable (0,90) |

Contre l'inventaire (`scripts/inventaire.py`), les 5 fichiers donnent les mêmes en-têtes, les mêmes nombres de lignes retenues, les mêmes dernières lignes et colonnes : 0 écart.

Contre la vérité terrain, **un seul fichier est mesurable** (`VentesAgence.json`) : en-tête 1, première ligne 2, dernière ligne 48 — trois `=`. Les quatre autres sortent en `…` : leurs quatre gabarits sont vides (SALARIES a reçu le sien le 10/12/2026, encore vide). D'où le code 2.

Sur le kit, avec les trois gabarits remplis (`--kit`) : `01`, `05`, `06` donnent l'en-tête attendu (6, 1, 1) et les bonnes bornes de données → **code 0**, 25 concordances, 0 écart. Deux points à examiner y restent affichés : pour `05`, le détecteur ne voit aucun total alors que le gabarit écarte 8 lignes ; pour `06`, il voit 4 totaux et l'en-tête répété ligne 23, là où le gabarit écarte aussi les 3 lignes vides.

Les alertes du détecteur sur les fichiers réels : MASSE SALARIALE a son en-tête en ligne 2 et une zone Excel `A1:F17` plus large que la zone utile `A2:F17` ; SALARIES a `A1:S30` contre `A1:J29` ; VentesAgence a `A1:G51` contre `A1:F48`. Aucune de ces bordures n'est comptée comme une donnée.

### 5 ter. T1.2 — profilage d'une colonne (10/12/2026)

`backend/app/profilage.py` donne le type, la complétude, la cardinalité, la valeur fréquente et les valeurs fautives, chacune avec son numéro de ligne et sa raison. 23 tests unitaires, aucune lecture de classeur dans les tests.

Profil lu à la main pendant la session, sur `SALARIES POUR TCD-.xlsx`, colonne E `SALAIRE ACTUEL`, lignes 2 à 29 :

```
type décimal | remplies 28 / 28 | cardinalite 20
frequente {'valeur': '1859.1157652102197', 'occurrences': 3}
fautives 0
```

En incluant la ligne 30, qui est vide, la même colonne donne `complétude 97 % (28/29)` et une alerte « 1 valeur(s) manquante(s) sur 29 ».

Sur `05-nombres-en-texte.xlsx`, colonne B `Montant` : type `décimal`, 13 valeurs sur 14, 10 fautives dont « 1 234,56 » et « 987.5 » (nombres écrits en texte) et « 12 k€ » (non numérique : l'unité n'est pas multipliée). `n/a` et `-` sortent comme absences écrites, pas comme fautes.

### 5 quater. T1.4 — import et liste des feuilles (10/12/2026)

`backend/app/importation.py` : `lister_feuilles` rend le nom, la taille et les feuilles (état, lignes, colonnes, zone), ou lève `FichierRefuse` avec un code. 17 tests unitaires, aucun classeur du corpus.

### 5 quinquies. T1.5 — lignes et colonnes écartées (10/12/2026)

`backend/app/detection.py` nomme maintenant les colonnes : `colonnes["vides"]` pour une colonne sans une seule valeur dans la zone utile, `colonnes["sans_intitule"]` pour une colonne remplie que l'en-tête ne nomme pas. Les listes donnent des lettres Excel, calculées avec le décalage de la zone : une zone qui commence en `B` rend `C`, pas `B`. Aucune colonne n'est retirée.

Sur le fichier `01` du kit, nouvelle alerte : `colonne(s) remplie(s) sans intitulé : A, G` — `G` est le piège documenté, `A` porte le libellé de la ligne `TOTAL` sans intitulé. Sur les 5 classeurs réels, aucune alerte de colonne : les colonnes sans valeur (`G` de VentesAgence, `K` à `S` de SALARIES) sont aux bords, donc hors de la zone utile, et leur cas reste dit par l'alerte « zone déclarée par Excel plus large ». La mesure est inchangée : 24 concordances, 0 écart, code 2 sur les réels ; code 0 sur le kit.

Même tâche, les formules sans valeur calculée (décision 19) : `detecter_classeur` relit le classeur sans `data_only`, `_formules` donne les positions des formules, et une ligne qui n'en contient qu'une n'est pas « vide ». Elle est comptée dans les lignes retenues et nommée dans `donnees["lignes_formule"]` avec son numéro dans l'alerte. Une colonne qui ne porte que des formules n'est pas « entièrement vide ». Mesure réelle : aucune alerte de formule, parce qu'aucun des 15 classeurs du corpus n'a de formule sans valeur (PANNES en a 64, MENAGER 14, toutes calculées et enregistrées) ; les trois tests fabriqués sont donc la seule preuve du comportement.

Sur les 5 fichiers réels, lu à la main pendant la session :

| Classeur | Feuilles | Lecture |
|---|---|---|
| MASSE SALARIALE | 1 | `Masse salariale-Les sous-totaux`, 16 × 6, A2:F17 |
| MENAGER POUR TCD- | 1 | `saisie`, 15 × 6, A1:F15 |
| PANNES | 5 | `Pannes` 57 × 8 ; `nb services corrigé` et `sous totaux corrigé` 61 × 8 ; `Feuil2` et `Feuil3` vides, nommées en alerte |
| SALARIES POUR TCD- | 1 | `LISTE SALARIES`, 29 × 10, A1:J29 |
| VentesAgence | 1 | `Factures`, 48 × 6, A1:F48 |

Ces nombres sont ceux de la zone qui porte des valeurs : ils donnent les mêmes bornes que la détection T1.1. Les deux feuilles vides de PANNES sont nommées, jamais retirées en silence.

### 5 sexies. T1.6 — écran E2, choix de la feuille et correction de zone (10/12/2026)

`backend/app/ecran.py` sert l'écran E2 : classeurs du dossier surveillé (nom et taille, jamais un chemin), feuilles d'un classeur, état d'une feuille avec un aperçu borné à 12 × 12, et correction de zone en cinq nombres validés en Python. Quatre routes dans `main.py` (`GET /fichiers`, `/feuilles`, `/feuille`, `POST /zone`), page `frontend/app/zone/page.tsx`, 15 tests dans `tests/test_ecran.py`.

Vérifié dans le navigateur, sur `PANNES.xlsx` : feuille `Pannes` → zone `A1:H57`, fiable (0,94), 56 lignes. Correction `1/2/40/1/4` → `A1:D40`, « zone définie par vous », 39 lignes, alerte « en-tête fixé par vous ». Correction avec la dernière ligne `99` → refus « la dernière ligne (99) dépasse la dernière ligne de valeurs (57) ».

Limite de cette vérification : l'onglet d'aperçu reste en `visibilityState: "hidden"`, donc les clics souris réels n'arrivent pas. Le lien de la page d'accueil vers `/zone` a été vérifié par un clic JS, avec chargement constaté, pas par un clic souris.

### 5 septies. T1.7 — dates et numéros de série (10/12/2026)

`backend/app/dates.py` lit un nombre comme un numéro de série seulement si la colonne porte déjà une date, et avec le point de départ du classeur (1900 ou 1904, décision 20 et §36). Une date écrite ambiguë (`03/04/2026`) pose une question avec ses deux lectures. Sans réponse, la valeur reste avec sa raison. Aucun fichier n'est modifié. Deux routes : `GET /dates` donne les faits et les questions, `POST /dates` applique les réponses.

Mesures sur le kit :

| Classeur | Feuille | Lignes | Vraies dates | Dates écrites | Séries | Ambiguës | Converties |
|---|---|---|---|---|---|---|---|
| `03-dates-en-texte` | Factures | 24 | 4 | 17 | 3 | 0 | 20 avec `jj/mm` |
| `04-dates-ambigues` | Relevés | 18 | 0 | 18 | 0 | 15 | 18 avec `mm/jj` |

Les trois séries de `03` donnent 12/03/2026, 15/03/2026 et 20/03/2026, comme l'attend le manifeste du kit. Sur `03` sans réponse : 17 conversions, 3 valeurs restantes (les séries). Sur le fichier réel `PANNES.xlsx`, colonne `A` : 56 vraies dates, aucune question, aucune conversion.

Limites : le point de départ 1904 est testé par `lire_serie` seulement, sans vrai classeur Mac.

### 5 octies. T1.8 — écran E3, validation des colonnes (12/12/2026)

`backend/app/validation.py` sert l'écran E3 : une ligne par colonne de la zone avec intitulé, type et rôle **proposés**, complétude, confiance et alertes ; un aperçu de vingt valeurs avec la raison de chaque faute ; les lignes écartées nommées ; la question des dates de T1.7 avec ses deux lectures ; le contrat de dataset construit avec les choix de l'écran, ou la liste de tout ce qui bloque. Deux routes (`GET /colonnes`, `POST /colonnes`), page `frontend/app/colonnes/page.tsx`, 23 tests dans `tests/test_validation.py` (décision 37).

Mesure sur les **cinq classeurs réels** : cinq tableaux lus, chacun validé sans changement.

| Classeur | Zone | Lignes | Colonnes | Alertes de colonne |
|---|---|---|---|---|
| PANNES | A1:H57 | 56 | 8 | `D COUT PIECES` : 38 valeurs manquantes (32 %) |
| VentesAgence | A1:F48 | 47 | 6 | aucune |
| SALARIES POUR TCD- | A1:J29 | 28 | 10 | aucune |
| MASSE SALARIALE | A2:F17 | 15 | 6 | `A Nom` : 1 libellé en double après normalisation |
| MENAGER POUR TCD- | A1:F15 | 14 | 6 | aucune |

Sur le kit, la question s'affiche à l'écran : `04-dates-ambigues.xlsx`, feuille `Relevés`, colonne `A` → 18 dates écrites, 15 ambiguës, deux boutons ; la réponse `mm/jj` donne 18 conversions (`03/04/2026` → `04/03/2026`). Sur `PANNES.xlsx`, *Valider le tableau* affiche le contrat (`A1:H57`, 8 colonnes, 0 ligne exclue).

Limites : la réponse aux dates et le contrat ne sont pas enregistrés (T1.11), les lignes écartées ne sont pas réglables (T1.12). Un classeur à deux en-têtes identiques se valide après un renommage (décision 38). La page n'a pas de test : `next build` et une lecture à l'écran, avec des clics actionnés par script (l'onglet reste en arrière-plan).

### 5 nonies. T1.9 — recalcul du profil pour le type choisi (12/12/2026)

Changer le type d'une colonne dans l'écran E3 demande au serveur le profil recalculé de cette colonne : `POST /colonne` sert `validation.profil_type`, qui rend une colonne de la même forme que `GET /colonnes`. `profilage.profiler_colonne` reçoit `type_impose` ; le vocabulaire des types vit dans `profilage.TYPES`, importé par `contrat`. La page remplace la ligne, la complétude, la confiance, les alertes et la liste des valeurs avec leur raison ; une réponse qui arrive après un autre changement est ignorée (décision 39).

Mesure sur `PANNES.xlsx`, colonne `A` (dates) passée en « texte » : 56 valeurs fautives, raison « date dans une colonne de texte : à examiner », confiance « à vérifier » ; *Valider le tableau* donne un contrat dont la colonne `A` porte le type `texte` et la même alerte. Colonne `D` en « texte » : 18 valeurs fautives. Un type inconnu est refusé (400, code `type`).

Limites : chaque changement relit le classeur (durée non mesurée) ; rien n'est enregistré (T1.11) ; la page n'a pas de test automatique.

### 5 decies. T1.10 — règles bloquantes et messages (12/12/2026)

Un conflit bloquant est un choix qu'une colonne ne peut pas tenir. Trois règles, dans `validation._bloquants`, avec la correction attendue : type `date` sans aucune date lisible ; rôle `mesure` sur un type qui ne s'additionne pas ; rôle `date` sur un autre type. Une colonne `ignorée` ne bloque rien. Le serveur rend ces conflits avec chaque colonne (`bloquants`), `POST /colonne` reçoit aussi le rôle, et `valider_fichier` refuse un conflit avant de construire le contrat (décision 40).

L'écran liste « Colonne B — le type « date » ne lit aucune date dans 56 valeur(s) remplie(s) : choisissez un autre type, ou corrigez la colonne. », marque la ligne en rouge et désactive *Valider le tableau*. Les alertes non bloquantes restent un bandeau jaune.

Mesure sur `PANNES.xlsx` : colonne `A` en rôle « mesure » → un conflit (« une mesure doit être entier ou décimal, pas « date » »), bouton désactivé ; retour à « dimension » → plus de conflit, bouton actif. Colonne `B` en type `date` → « ne lit aucune date dans 56 valeur(s) remplie(s) » ; rôle « ignorée » → plus de conflit, et `POST /colonnes` répond `valide: true`. Avec la colonne `A` en « mesure », la validation répond `valide: false`, `contrat: null`, « colonne A : … ». Rôle « axe » → 400, code `role`.

Limites : un classeur dont toutes les colonnes sont ignorées se valide ; le rôle `identifiant` de la spécification n'existe pas encore ; la page n'a pas de test automatique.

**Relecture du 12/12/2026** : un type ou un rôle inconnu envoyé à `POST /colonnes` est refusé avec sa lettre de colonne, au lieu d'être ignoré en silence (amendement de §40) ; l'aperçu ne relit plus chaque cellule ; la page calcule le profil affiché une fois par colonne et rétablit le choix d'avant quand le recalcul échoue. Sortie comparée à la version du commit précédent sur `PANNES.xlsx` : identique pour la table lue, huit validations et six recalculs. Suite : 219 tests OK, `next build` OK, `etat_phase0.py` code 0. La page n'a pas été revue à l'écran après ce changement.

### 5 undecies. T1.11 — persistance et versionnement du contrat (13/12/2026)

Valider un tableau enregistre maintenant le contrat. Le dossier est `contrats/<fichier>-<feuille>/`, chaque contrat est écrit dans `v1.json`, `v2.json`… et aucune version n'est réécrite. Un contrat identique au dernier, à `cree_le` près, n'ouvre pas de version de plus : la réponse porte `nouvelle: false`. Le schéma du contrat ne change pas (`version` reste 1). `POST /colonnes` enregistre et rend `enregistrement: {version, nouvelle, fichier}` puis `versions`, l'historique du dataset ; une version illisible y est listée avec son problème, et un dossier déjà occupé par un autre dataset est refusé (409). L'écran E3 affiche le numéro enregistré et l'historique reçu avec la validation (décision 43).

Mesure sur `PANNES.xlsx`, feuille `Pannes`, API relancée : première validation → version 1, `nouvelle: true`, fichier `contrats/pannes-pannes/v1.json` ; seconde validation des mêmes choix → version 1, `nouvelle: false` ; `versions` → une version, `cree_le` 2026-12-13T21:04:15Z, 8 colonnes, 0 ligne exclue. Suite : 233 tests OK, `next build` OK, `etat_phase0.py` code 0.

Limites : la réponse aux dates n'est toujours pas gardée (elle demanderait une clé de plus, donc une version 2 du schéma) ; aucune route de retour arrière ; l'écran n'a pas été revu à l'écran après ce changement.

### 5 duodecies. T1.11 (suite) — la réponse aux dates dans le contrat (13/12/2026)

Le schéma du contrat passe en **version 2** : une colonne peut porter `regle_dates` (`jour_mois`, `series`), seulement si son type est `date`. Un contrat version 1 reste relu, avec son sens de l'époque : aucune réponse aux dates. `POST /colonnes` reçoit `dates`, refuse une réponse sur une colonne absente ou non date avec une phrase qui nomme la colonne, et l'écrit dans le contrat. L'écran E3 garde chaque réponse, l'envoie à la validation, l'affiche sous le contrat, et la retire quand le type de la colonne change en le disant (décision 44).

Mesure sur `04-dates-ambigues.xlsx`, feuille `Relevés`, dossier de contrats temporaire : `POST /colonnes` avec `dates: {"A": {"jour_mois": "mm/jj"}}` rend `valide: true`, un contrat version 2 dont la colonne `A` porte `regle_dates: {"jour_mois": "mm/jj"}`, écrit en `v1.json`. Une réponse sur la colonne `B` (texte) est refusée : « colonne B : la réponse aux dates ne s'applique qu'à une colonne de type date, pas « texte » ». L'ancien `contrats/pannes-pannes/v1.json`, version 1, se relit sans erreur. Suite : 243 tests OK, `next build` OK, `etat_phase0.py` code 0.

Limites : l'écran n'a pas de test automatique et n'a pas été revu à l'écran après ce changement ; rejouer un contrat sur un fichier de même structure reste la tâche T1.13.

### 5 terdecies. T1.11 (suite) — la réponse reprofile la colonne (13/12/2026)

Une réponse aux dates ne se contente plus d'être enregistrée : la colonne est reprofilée avec sa règle. `dates.analyser_colonne` reçoit `reponses` (plus de question déjà répondue, plus d'ambiguïté comptée), `profilage.profiler_colonne` reçoit `ordre` (plus d'alerte « dates ambiguës »), `validation._colonne` reçoit `reponses`, `valider_fichier` reprofile la colonne avec sa règle avant les conflits et le contrat, et `POST /colonne` reçoit `dates` pour que la ligne change à la réponse. Les dates écrites restent des fautes de forme : la confiance passe de `ambigu` à `à vérifier` (décision 45).

Mesure sur `04-dates-ambigues.xlsx` / `Relevés` : avant la réponse, `ambigu` avec l'alerte « dates ambiguës jour/mois : 15 — … indiscernables » ; après `mm/jj`, `à vérifier` avec la seule alerte « 18 valeur(s) fautive(s) ». Contrat version 2 avec `regle_dates`, historique de 1 à 2. À l'écran, la ligne de la colonne `A` affiche « à vérifier » et « 1 » alerte dès la réponse. Suite : 250 tests OK, `next build` OK, `etat_phase0.py` code 0.

Limites : une réponse « oui » sur les numéros de série ne bloque plus une colonne `date`, mais le profil les compte encore comme fautes de forme ; la conversion effective reste T1.13 ; la page n'a pas de test.

**Correction du 13/12/2026** : `POST /colonne` lisait `jour_mois: "aa/bb"` comme `jj/mm` en silence. La vérification est maintenant dans `dates.verifier_reponses`, appelée par `dates.appliquer`, `profil_type` et `_regles_dates` : `POST /dates`, `POST /colonne` et `POST /colonnes` rendent 400, code `reponse`, « « aa/bb » n'est pas un ordre de lecture : jj/mm ou mm/jj ». Un test compare les trois messages.

### 5 quaterdecies. T1.12 — les lignes écartées par vous (14/12/2026)

L'écran E3 ne se contente plus de lister les lignes que la détection écarte : vous pouvez écarter une ligne de données, et retirer les vôtres. Les trois routes reçoivent `exclues` (liste de numéros), `validation._lignes_demandees` vérifie chaque numéro, `_lecture` recalcule les lignes de données sans elles, et le contrat reçoit la réunion des deux listes. Une ligne demandée qui sort de la zone, qui est déjà écartée par la détection ou qui est demandée deux fois est refusée (400, code `ligne`). L'écran relit le tableau avec vos exclusions et redemande le profil des colonnes dont le type ou le rôle a changé (décision 46).

Mesure sur `04-dates-ambigues.xlsx`, feuille `Relevés`, API relancée : `GET /colonnes` 18 lignes et aucune écartée ; `GET /colonnes?exclues=4` 17 lignes, `[{"ligne": 4, "raison": "exclue par vous"}]` ; `POST /colonnes` avec `exclues: [4]` donne un contrat valide dont `"lignes_exclues": [4]`, enregistré. Refus : `exclues=19` sur `01-titre-et-commentaire.xlsx` → « la ligne 19 est déjà écartée (ligne vide) » ; `exclues=99` → « la ligne 99 sort de la zone de données (7 à 20) ». À l'écran : 18 → 17 lignes de données, la ligne 4 listée « exclue par vous » avec son bouton, `Remettre cette ligne` ramène à 18, et une ligne 1 demandée affiche « la ligne 1 sort de la zone de données (2 à 19) ». Suite : 257 tests OK, `next build` OK, `etat_phase0.py` code 0.

Limites : la page n'a pas de test automatique (vue à l'écran, clic par script) ; une ligne de la détection ne se remet pas depuis l'écran ; le contrat garde les numéros, pas la raison de chaque exclusion.

**Correction du 14/12/2026 — une colonne sans valeur sort du contrat (décision 47).** Le défaut trouvé en ouvrant T1.12 est tranché : le schéma ne reçoit pas de type `vide`, et une colonne qui n'a aucune valeur n'entre pas dans le contrat. `validation._choix` l'écarte et rend ses lettres, `valider_fichier` les rend dans `colonnes_vides` sur chaque réponse, le type `vide` renvoyé par l'écran est ignoré au lieu d'être refusé, et un type choisi par vous la fait entrer. L'écran affiche « vide (aucune valeur) » dans le menu et nomme les colonnes laissées dehors après validation. Mesure sur `01-titre-et-commentaire.xlsx` : contrat valide à six colonnes, `colonnes_vides: ["A"]` ; avec le type `texte` sur `A`, sept colonnes et `[]`. Suite : 262 tests OK, `next build` OK, `etat_phase0.py` code 0.

### 5 quindecies. T1.13 — le parcours complet sur tout le corpus (14/12/2026)

Le parcours va maintenant jusqu'au bout : un contrat se relit sur le fichier qui l'a produit. `backend/app/donnees.py` lit un classeur **avec son contrat** : la feuille et la zone viennent du contrat, la ligne d'en-tête est retrouvée par les intitulés (un en-tête sur deux lignes est accepté), les lignes écartées ne sont pas lues, et une colonne qui porte `regle_dates` est convertie par `dates.convertir` — la même règle que `dates.appliquer`, donc l'écran et la lecture ne peuvent pas diverger. Un fichier qui ne correspond plus au contrat est refusé (code `entete` ou `ligne`), et une colonne du fichier hors du contrat qui porte des valeurs est nommée (décision 48).

`scripts/bout_en_bout.py` fait le parcours sur les 25 classeurs du corpus (kit, fichiers réels, classeurs fabriqués) : import, détection, profilage, contrat, lecture. Sans réponse aux dates : 24 contrats valides sur 25 (96 %), 1 refusé, 0 erreur non gérée, 0 date convertie, 5 questions en attente. Avec `--ordre jj/mm` (option de mesure) : 91 dates converties, 1 question restante (les numéros de série). Le refusé est `12-effectifs-deux-niveaux.xlsx`, dont l'en-tête à deux niveaux donne deux fois « Entrées » et deux fois « Sorties » : l'écran permet de renommer, le script ne renomme rien.

**Correction trouvée par T1.13** : un en-tête sur deux lignes comptait sa seconde ligne comme une donnée. `validation._lignes` et `dates._colonne` lisent maintenant la première ligne de données de la détection au lieu de `entete["ligne"] + 1`. Sur `02-cellules-fusionnees.xlsx`, le profil passe de 13 à 12 lignes, et le nombre de lignes lu par le contrat est égal au nombre de lignes profilées sur les 24 contrats valides.

**Relecture du 14/12/2026** : `_bornes` lit la zone avec une seule expression régulière, `_chercher` refuse une lettre qui désigne une autre colonne que le texte du même nom, `_correspondance` ne fabrique plus de phrases de non-correspondance, `_hors_contrat` perd un paramètre inutilisé, et `bout_en_bout.py` n'a plus qu'un parcours pour les réponses et les questions en attente. Une régression est corrigée : une feuille dont l'en-tête est reconnu et qui n'a aucune ligne de données était profilée comme si l'en-tête était une donnée ; elle est maintenant refusée, et deux tests le vérifient (dont une feuille sans en-tête reconnu, qui profile toute sa zone).

Suite : 276 tests OK, `etat_phase0.py` code 0, mesure du script inchangée. Le script n'a pas de test automatique : il se lit à l'écran.

### 5 sexdecies. Critères A1 à A9 de la phase 1 (14/12/2026)

Mesure faite sur le corpus présent : 10 classeurs du kit, 5 fichiers réels, 10 classeurs fabriqués. Le script de mesure est temporaire (`rapports/verifier_a1_a9.py`, non versionné) ; les faits ci-dessous sont sa sortie, relue ligne à ligne.

| # | Critère | Verdict | Ce qui a été mesuré |
|---|---|---|---|
| A1 | en-têtes en ligne 3 | **passe** | `09-colonnes-creuses.xlsx` : en-tête ligne 3, données 4–303. `11-ventes-titre-et-date-texte.xlsx` : en-tête ligne 3, données 4–28. |
| A2 | 3 feuilles listées, aucune analyse avant le choix | **passe** | `07-plusieurs-feuilles.xlsx` : 5 feuilles listées avec lignes, colonnes et zone, dont une vide et une masquée, chacune avec son alerte. `PANNES.xlsx` : 5 feuilles, dont 2 vides. `lister_feuilles` ne lit que les dimensions, aucune détection. |
| A3 | 96 nombres et 4 « n/a » → `décimal`, badge *à vérifier*, 4 valeurs fautives | **écart assumé** (décisions 49 et 50) | Classeur fabriqué : type `décimal`, confiance **fiable**, **0** valeur fautive et 4 **absences écrites** nommées à part. Le critère A3 se lit avec la décision 30 : « n/a » est une absence écrite, pas une faute. Le badge `fiable` avec des absences écrites est confirmé (décision 50, option A) : l'absence est dite par l'alerte et la raison « absence écrite » de l'aperçu. Écart assumé, comme celui de la décision 6 ; la spécification reste intacte. |
| A4 | dates ambiguës → question explicite | **passe** | `04-dates-ambigues.xlsx` : 15 ambiguës, question posée avec les deux lectures (`03/04/2026` → 03/04 ou 04/03). `14-clients-dates-ambigues.xlsx` : 27. |
| A5 | changement de type → profil recalculé | **passe** | `PANNES.xlsx` colonne A en `texte` : 56 fautives avec leur raison. `05-nombres-en-texte.xlsx` colonne B en `entier` : 11 fautives. |
| A6 | colonne `date` sans date → bouton désactivé et message | **passe** | `PANNES.xlsx` colonne B en `date` : conflit « le type « date » ne lit aucune date dans 56 valeur(s) remplie(s) : choisissez un autre type, ou corrigez la colonne », validation refusée. La page désactive *Valider le tableau* quand un conflit existe (`page.tsx`, ligne 906). |
| A7 | contrat versionné enregistré | **passe** | `04-dates-ambigues.xlsx` avec la réponse `mm/jj` : `v1.json`, version 1, clés `source` (zone A1:C19), `colonnes` (type, rôle, confiance, alertes, `regle_dates`), `lignes_exclues`, `cree_le`. |
| A8 | fichier protégé → message explicite | **passe** (défaut corrigé, décision 52) | Un vrai classeur `secret-a8.xlsx` chiffré par Excel (mot de passe à l'ouverture, fichier temporaire supprimé après la mesure) était refusé en **`format`** au lieu de `protege` (décision 51). Cause : `MARQUES_CHIFFREMENT` cherchait les noms de flux OLE2 en ASCII alors que le conteneur les écrit en UTF-16LE (`EncryptedPackage` à 1 152, `EncryptionInfo` à 3 328). Corrigé (option A, décision 52) : marques cherchées en UTF-16LE, test factice au même format. Mesure après correction sur un vrai classeur chiffré recréé dans Excel : `lister_feuilles` rend **`protege`** et « classeur protégé par mot de passe ; il ne peut pas être lu sans ce mot de passe ». Aucun fichier protégé dans le corpus : la mesure reste manuelle. |
| A9 | 20 fichiers, aucune erreur non gérée, chaque cas ambigu alerté | **partiel** | Les **25** classeurs présents passent l'import, la détection, le profilage et la validation : **0 erreur non gérée**. Les cas ambigus sont visibles : en-tête sur deux niveaux (02, 12), en-tête décalé (01, 09, 18), lignes de total (01, 06), en-tête répété (06), colonne vide (18), colonne sans intitulé (01, 09), question de dates (03, 04, 08, 11, 14). Mais le corpus compte **15** fichiers, dont **5 réels** : la décision 16 en demande 15 réels, et la spécification parle de 20 fichiers. |

**Ce qui manque encore pour clore la phase 1**

1. **A3** (tranché le 14/12/2026, décision 49) : écart assumé, la décision 30 est gardée. La question séparée du badge est close depuis le 15/12/2026 (décision 50, option A) : le badge reste `fiable` sur une colonne qui porte des absences écrites. L'écart A3 reste.
2. **A9** : 10 fichiers réels de plus (décision 16), et les quatre gabarits réels encore vides.
3. **A9, suite** : le contrat de `12-effectifs-deux-niveaux.xlsx` est refusé (deux intitulés identiques) ; c'est le taux de 24 contrats valides sur 25. L'écran permet de renommer, le script non.

## 6. Les décisions, en bref

Détail et raisons dans `DECISIONS.md`. Résumé des points qui contraignent le travail quotidien :

- §1–2 : numérotation T0.x du message de démarrage ; ordre T0.3 → T0.1 → T0.2 assumé.
- §3, §18 : le `README.md` du kit annonce 4 régions à tort (« 8 ») ; le kit n'est **pas** corrigé, l'erreur reste et est consignée.
- §5, §12 : aucun chemin ni URL en dur (`DASHBOARD_FICHIERS_DIR`, `DASHBOARD_RAPPORTS_DIR`, `DASHBOARD_API_URL`).
- §6, §17 : **aucune IA**, même en phase 3 ; gabarits déterministes.
- §7 : aucune donnée de démonstration ; le « fichier d'exemple » de l'écran E1 reste à trancher en phase 1.
- §9 : l'inventaire est un diagnostic, pas un détecteur.
- §10 : `.xlsx`/`.xlsm` et `.csv` lus ; `.csv` sans dépendance, séparateur et encodage **mesurés et écrits** ; `.xls` non lu.
- §13 : tests en bibliothèque standard, attendus écrits dans le test et non importés du manifeste.
- §15 : corpus réel local, jamais poussé.
- §16 : **5 réels pour clore la phase 0, 15 pour mesurer la phase 1**.
- §19 : une formule sans valeur calculée est signalée, hors complétude, et sa ligne n'est pas « vide ».
- §20 : un classeur en dates 1904 est signalé (écart de 1 462 jours), pas converti.
- §21 : aucun chemin absolu dans un rapport.
- §22 : lignes et colonnes masquées gardées et signalées, jamais retirées ; deux colonnes explicites dans la synthèse.
- §25 : les verrous `~$…` d'Excel sont ignorés en silence.
- §26 : un fichier non lisible est nommé, jamais compté.
- §27 : en cas d'écart gabarit / mesure, **la mesure fait foi**, mais l'écart est écrit et tranché par l'utilisateur.
- §28 : la mesure va du gabarit vers l'inventaire ; le script montre, ne tranche pas.
- §29 : le détecteur T1.1 vit dans `backend/app/detection.py`, séparé de l'inventaire ; deux lectures indépendantes se contrôlent ; la mesure sort en code 2 tant que les gabarits réels manquent.
- §30 : le profil T1.2 interprète pour classer mais ne convertit rien ; il nomme les absences écrites à part ; `12 k€` reste non numérique ; un décimal s'affiche avec toutes ses décimales.
- §33 : l'import T1.4 refuse par un code nommé (`absent`, `verrou`, `format`, `taille`, `protege`, `corrompu`, `illisible`) ; limite de 50 Mo réglable par `DASHBOARD_TAILLE_MAX_MO` ; protégé et corrompu distingués par les octets OLE2 ; aucune analyse avant le choix de la feuille.
- §34 : le détecteur T1.5 nomme les colonnes vides et les colonnes remplies sans intitulé, en lettres Excel, et n'en retire aucune ; une ligne de formules sans valeur n'est pas « vide ».
- §35 : l'écran E2 lit le dossier surveillé (`DASHBOARD_FICHIERS_DIR`) ; la zone se corrige en cinq nombres validés en Python ; une zone corrigée porte `origine: vous` et aucun score.
- §36 : les dates T1.7 lisent le numéro de série avec le point de départ du classeur ; une date ambiguë pose une question avec ses deux lectures ; rien n'est converti sans réponse et aucun fichier n'est modifié ; une réponse inconnue est refusée (code `reponse`).
- §37 : l'écran E3 (T1.8) profile côté serveur, propose type et rôle, calcule la confiance sur des faits, nomme une colonne sans intitulé par sa lettre, pose la question des dates, et construit le contrat de dataset ; un refus de contrat répond 200 avec `valide: false` et tous ses problèmes ; aucun fichier n'est écrit.
- §38 : l'unicité d'une colonne porte sur l'**intitulé affiché** (casse, accents et espaces ignorés), pas sur l'en-tête du fichier ; deux en-têtes identiques sont un fait, et renommer une colonne débloque la validation. Une seule règle, dans le contrat.
- §39 : changer le type d'une colonne recalcule son profil **sur le serveur** (`POST /colonne`) ; les fautes sont celles du type choisi, et le contrat porte les mêmes alertes ; un décimal ne passe pas un type entier ; un type inconnu est refusé (code `type`).
- §40 : un conflit bloquant est un choix que la colonne ne peut pas tenir (type `date` sans date lisible, mesure non numérique, rôle date sur un autre type) ; une colonne ignorée ne bloque rien ; le serveur rend le conflit **et son message**, l'écran désactive le bouton, et la validation refuse sans l'écran ; un rôle inconnu est refusé (code `role`).
- §41 : dix classeurs **fabriqués** éprouvent la détection (`scripts/generer_classeurs.py`, dossier `corpus/phase-0/classeurs-fabriques/`, graine fixe, provenance dans les propriétés). Ils ne comptent **pas** comme les fichiers réels de la décision 16 : `etat_phase0.py` affiche toujours 5/15.
- §42 : chaque classeur fabriqué a son gabarit de vérité terrain (`tests/verite-terrain/11-…` à `20-…`), écrit d'après `scripts/generer_classeurs.py` et non d'après la sortie du détecteur ; la mesure du dossier sort en **code 0** (83 concordances, 0 écart), sans prouver la détection sur de vrais fichiers.
- §43 : le contrat s'enregistre en versions numérotées, un dossier par dataset (`contrats/<fichier>-<feuille>/vN.json`) ; aucune version n'est réécrite, un contrat identique au dernier n'en crée pas, une version illisible est listée avec son problème ; `POST /colonnes` enregistre et rend l'historique.
- §44 : la réponse aux dates entre dans le contrat, par colonne (`regle_dates`, facultative, seulement sur une colonne `date`), et le schéma passe en **version 2** ; la version 1 reste relue (« aucune réponse enregistrée »), la version 3 et au-delà est refusée. L'écran envoie ses réponses avec la validation et les affiche.
- §45 : une réponse aux dates reprofile sa colonne : plus de question ni d'ambiguïté comptée, l'alerte « dates ambiguës » disparaît, les dates écrites restent des fautes de forme, et la ligne de l'écran est redemandée dès la réponse ; `POST /colonne` reçoit `dates`.
- §46 : une ligne s'écarte par vous, la détection garde les siennes ; les trois routes reçoivent `exclues`, le profil se recalcule sans ces lignes, le contrat reçoit la réunion des deux listes, et une ligne hors zone, déjà écartée ou demandée deux fois est refusée (code `ligne`).
- §47 : une colonne sans aucune valeur sort du contrat et la réponse la nomme (`colonnes_vides`) ; le schéma ne reçoit pas de type `vide`, le type `vide` renvoyé par l'écran est ignoré, et un type choisi par vous la fait entrer.
- §48 : un contrat se relit sur un fichier de même structure ; la zone vient du contrat, la ligne d'en-tête est retrouvée par les intitulés (deux niveaux acceptés), un fichier qui ne correspond plus est refusé, et `regle_dates` est appliquée à la lecture par `dates.convertir`. Le schéma ne change pas : la ligne d'en-tête n'y entre pas.
- §49 : A3 est un écart assumé — la décision 30 est gardée, « n/a » est une absence écrite et non une faute ; l'écart est écrit dans `RESUME.md`, la spécification reste intacte. La question séparée du badge est tranchée par la décision 50.
- §50 : le badge reste `fiable` sur une colonne qui porte des absences écrites (option A retenue le 15/12/2026) ; B (`à vérifier` pour tous types) et C (colonnes numériques seulement) sont refusées. Une absence écrite est un manque, dit par l'alerte, `absences_ecrites` et la raison « absence écrite » de l'aperçu, pas une irrégularité. Aucun code ni test changé.
- §51 : A8, option B retenue le 15/12/2026 : un vrai classeur chiffré par Excel a été fabriqué et mesuré ; `lister_feuilles` le refusait avec le code `format` au lieu de `protege`, parce que les noms de flux OLE2 sont en UTF-16LE et que le code les cherchait en ASCII. La correction est tranchée par la décision 52.
- §52 : le refus `protege` lit les noms de flux OLE2 en UTF-16LE dans les 16 premiers Ko (option A retenue le 15/12/2026) ; B (fenêtre plus grande ou fichier entier), C (tout OLE2 sous `.xlsx`/`.xlsm` = `protege`) et D (lire le répertoire OLE2) sont refusées. Le test factice écrit ses marques en UTF-16LE ; la règle de la décision 33 reste entière (un `.xls` renommé reste `format`), aucune dépendance ajoutée. Mesure sur un vrai classeur chiffré par Excel : code `protege` ; A8 passe.
- `AGENT.md` §8 : `RESUME.md` ne cite **aucun hash de commit fixe** ; on écrit `git log -1 --oneline`, et « voir la page Actions » pour la CI. Seul le journal des sessions cite des hashes, car ils racontent un événement passé.

## 7. Historique des sessions

| Date | Ce qui a été fait |
|---|---|
| 15/12/2026 | **Fin de session.** Commit `b22951e` (`RESUME.md` seul : journal §7 et état §9 de la décision 52) poussé ; CI verte (run 49561424988, conclusion `success`). Liste des tâches restantes du projet donnée à la demande de l'utilisateur (§8) : phase 1 à clore (4 gabarits réels vides, 5 fichiers réels sur 15, contrat refusé sur `12-effectifs-deux-niveaux.xlsx`, écran E1 absent, type et rôle `identifiant` absents) ; phases 2 à 5 non commencées, bloquées par la phase 1, par l'accord sur les dépendances (DuckDB, bibliothèque de graphiques, outil PDF, `python-docx`) et par des fichiers d'épreuve (50 000 et 100 000 lignes). Aucun autre fichier changé. Vérifié : 276 tests OK, `etat_phase0.py` code 0, kit 0 fichier modifié ; seuls les gabarits `01`, `05` et `06` restent modifiés hors index (à l'utilisateur). Reprise à la prochaine session. |
| 15/12/2026 | **Décision 52** (tranchée par vous) : option A retenue pour corriger le refus `protege`. `backend/app/importation.py` cherche `EncryptionInfo` et `EncryptedPackage` en UTF-16LE dans les 16 premiers Ko (`MARQUES_CHIFFREMENT`) ; `tests/test_importation.py` écrit `ENTETE_CHIFFRE` en UTF-16LE, comme un vrai conteneur OLE2. Mesure sur un vrai classeur `secret-a8.xlsx` recréé dans Excel (15 360 octets, OLE2, aucun zip, noms en UTF-16LE à 1 152 et 3 328 octets, absents en ASCII, fichier temporaire supprimé après) : `lister_feuilles` rend **`protege`** et « classeur protégé par mot de passe ; il ne peut pas être lu sans ce mot de passe ». A8 passe. 17 tests d'import OK. `DECISIONS.md` §51 (état) et §52, `RESUME.md` (§2, §5 sexdecies, §6, §7, §8, §9) mis à jour. Commit `7bc4bf8` (4 fichiers : `DECISIONS.md`, `RESUME.md`, `backend/app/importation.py`, `tests/test_importation.py`) poussé ; CI verte (run 49561132102, conclusion `success`). |
| 15/12/2026 | **Décision 51** (tranchée par vous) : A8, option B retenue. Un vrai classeur `secret-a8.xlsx` a été créé dans Excel et enregistré avec un mot de passe à l'ouverture, dans le dossier temporaire (hors dépôt, supprimé après la mesure). Mesure : 15 360 octets, signature OLE2, aucun zip ; `EncryptedPackage` en UTF-16LE à l'octet 1 152 et `EncryptionInfo` en UTF-16LE à 3 328 (les deux dans les 16 Ko), absents en ASCII. `lister_feuilles` rend le code `format` (« contenu au format Excel 97-2003… enregistrez une copie en .xlsx ») au lieu de `protege` : `MARQUES_CHIFFREMENT` cherche les noms de flux en ASCII. Le test à en-tête factice ne voit pas ce défaut. L'option A est réfutée par la mesure ; A8 reste ouvert, correction à décider. `DECISIONS.md` §52 (proposition du même jour, non tranchée) compare quatre options pour corriger ce refus et propose A : chercher les noms de flux en UTF-16LE dans les 16 premiers Ko. `DECISIONS.md` §51 et §52, `RESUME.md` (§2, §5 sexdecies, §6, §7, §8, §9) mis à jour. Aucun code ni test changé. Commit `fa1ad8f` (2 fichiers : `DECISIONS.md` et `RESUME.md`) poussé ; CI verte (run 49557159912, conclusion `success`). |
| 15/12/2026 | **Décision 50** (tranchée par vous) : le badge reste `fiable` sur une colonne qui porte des absences écrites (option A). §50 de `DECISIONS.md` compare trois options (A statu quo, B `à vérifier` pour tous types, C pour les colonnes numériques seulement) puis tranche : A retenue, B et C refusées, la question séparée de la décision 49 est close. La décision 30, le schéma et la spécification ne changent pas ; aucun code ni test. `RESUME.md` (§2, §5 sexdecies, §6, §7, §8, §9) suit. Commit `bcbbde3` (2 fichiers : `DECISIONS.md` et `RESUME.md`) poussé ; CI verte (run 49547343961, conclusion `success`). |
| 14/12/2026 | **Décision 49** (tranchée par vous) : A3 reste un écart assumé, la décision 30 est gardée (« n/a » est une absence écrite, pas une faute). L'écart A3 est écrit dans `RESUME.md` (§5 sexdecies, §6, §8). Aucun code, aucun test ni la spécification ne changent. La question du badge `fiable` avec des absences écrites reste ouverte. Commit `8585da9` (2 fichiers : `DECISIONS.md` et `RESUME.md`) poussé ; CI verte (run 49415934262, conclusion `success`). |
| 14/12/2026 | Commit `fc6a29d` (T1.13, décision 48, relecture et mesure A1 à A9, 8 fichiers) poussé ; CI verte (run 49411943168, conclusion `success`). Les gabarits `01`, `05` et `06` sont restés hors index. |
| 14/12/2026 | **T1.13** : le parcours complet sur tout le corpus. `backend/app/donnees.py` (`lire_contrat` : zone du contrat, en-tête retrouvé par les intitulés sur un ou deux niveaux, lignes écartées non lues, `regle_dates` appliquée par `dates.convertir`, colonnes hors contrat nommées) ; `scripts/bout_en_bout.py` (import → détection → profilage → contrat → lecture, 25 classeurs, codes 0/1/2, `--ordre` pour la mesure) ; `dates.convertir` partagé avec `dates.appliquer`. Correction trouvée : un en-tête sur deux lignes comptait sa seconde ligne comme une donnée (`validation._lignes`, `dates._colonne`). `DECISIONS.md` §48, 11 tests dans `test_donnees.py`. Mesure : 24 contrats valides sur 25 (96 %), 1 refusé (`12-effectifs-deux-niveaux.xlsx`, deux intitulés identiques), 0 erreur non gérée, 91 dates converties avec `--ordre jj/mm`. Relecture du même jour : code simplifié, une régression corrigée (feuille sans ligne de données), 3 tests de plus. Suite : 276 tests OK, `etat_phase0.py` code 0. |
| 13/12/2026 | **T1.11** : persistance et versionnement du contrat. `contrat.enregistrer_version` (dossier `contrats/<fichier>-<feuille>/`, `vN.json`, aucune réécriture, contrat identique au dernier non dupliqué), `lister_versions`, `charger_version`, `nom_dossier_contrat` ; `_ecrire` partagé avec `enregistrer_contrat`. `POST /colonnes` enregistre le contrat valide et rend `enregistrement` puis `versions`. L'écran E3 affiche le numéro et l'historique reçu. `DECISIONS.md` §43, 12 tests dans `test_contrat.py`, 3 dans `test_validation.py`. Mesure réelle sur `PANNES.xlsx` : v1 écrite, seconde validation `nouvelle: false`, historique à une version. Suite : 233 tests OK, `next build` OK, `etat_phase0.py` code 0. |
| 13/12/2026 | Commit `6a6f9e9` (T1.11, 8 fichiers) poussé ; CI verte (run 49164702820, conclusion `success`). Les gabarits `01`, `05` et `06` sont restés hors index. |
| 13/12/2026 | **Décision 45** : une réponse aux dates reprofile sa colonne. `dates.analyser_colonne` et `profilage.profiler_colonne` acceptent la réponse, `validation._colonne` et `valider_fichier` reprofilent la colonne avec sa règle, `POST /colonne` reçoit `dates`, l'écran redemande la ligne à la réponse. Mesure sur `04-dates-ambigues.xlsx` : `ambigu` → `à vérifier`, l'alerte d'ambiguïté disparaît, le contrat reste version 2. Suite : 250 tests OK, `next build` OK, `etat_phase0.py` code 0. |
| 13/12/2026 | Commit `4942484` (décisions 44 et 45, 12 fichiers) poussé ; CI verte (run 49168037344, conclusion `success`). Les gabarits `01`, `05` et `06` sont restés hors index. |
| 13/12/2026 | **Correction de la décision 45** : `dates.verifier_reponses` partagée par `dates.appliquer`, `profil_type` et `_regles_dates` ; `POST /dates`, `POST /colonne` et `POST /colonnes` refusent un ordre inconnu avec la même phrase (400, code `reponse`). 1 test de plus dans `test_validation.py`. Suite : 250 tests OK, `next build` OK, `etat_phase0.py` code 0. |
| 13/12/2026 | Commit `c404293` (correction de la décision 45, 5 fichiers) poussé ; CI verte (run 49168763795, conclusion `success`). Les gabarits `01`, `05` et `06` sont restés hors index. |
| 13/12/2026 | **T1.11 (suite), décision 44** : `regle_dates` par colonne, schéma en version 2, version 1 toujours relue. `contrat.VERSION = 2`, `VERSIONS_LUES`, `_regle_dates`, `_colonne_contrat` ; `validation._regles_dates` et `dates` dans `valider_fichier` ; `ReponseDate` et `dates` dans `POST /colonnes` ; l'écran garde, envoie et affiche les réponses, et les retire quand le type change. Mesure sur `04-dates-ambigues.xlsx` : contrat version 2 avec `regle_dates`, réponse sur une colonne texte refusée, ancien contrat v1 relu. Suite : 243 tests OK, `next build` OK, `etat_phase0.py` code 0. |
| 08/12/2026 | Socle : backend `/health`, page Next, `requirements.txt`, `.venv`. T0.3 à T0.5. |
| 08/12/2026 | `scripts/inventaire.py` et ses tests : CSV, dates 1904, formules sans valeur, masquage, chemins relatifs, verrou Excel. Décisions 9 à 22. |
| 08/12/2026 | CI GitHub Actions (Décision 23). Corpus : 4 classeurs réels + 4 fiches. `scripts/etat_phase0.py` (décision 14) ; gel de la phase 1 (décision 24). |
| 08/12/2026 | Vérité terrain : 3 gabarits `01`/`05`/`06` fournis puis remplis par l'utilisateur ; `VentesAgence.json` rempli, colonnes corrigées A→F (décision 27). Commit `e7083f8`. |
| 08/12/2026 | `scripts/comparer_verite_terrain.py` + `DECISIONS.md` §28 : commit `7ef20dc`, CI verte. |
| 08/12/2026 | 7 tests pour le script de comparaison : commit `a5198e3`, CI verte (run 48144743484). |
| 09/12/2026 | Procédure de conversion `.xls` → `.xlsx` écrite dans `corpus/phase-0/fichiers-utilisateur/LISEZ-MOI.md` : commit `a7a2f5e`, CI verte (run 48146339203). |
| 09/12/2026 | Création de `AGENT.md` et `RESUME.md` : commit `9a8b647`, CI verte (run 48358109004). |
| 09/12/2026 | `RESUME.md` : hash fixe remplacé par `git log -1 --oneline`, journal corrigé : commits `473145d` (run 48360518707) et `ede9383` (run 48360926915), CI verte. |
| 09/12/2026 | `AGENT.md` §8 : règle « aucun hash de commit fixe dans `RESUME.md` » : commit `fd8a89f`, CI verte (run 48362343239). |
| 09/12/2026 | `SALARIES POUR TCD-.xls` converti en `.xlsx` par l'utilisateur ; mesure et fiche du piège du salaire ; la phase 0 est close (`etat_phase0.py` code 0, 47 tests OK, kit intact) : commit `afaf1d9`, CI verte (run 48374040042). |
| 10/12/2026 | Ouverture de la phase 1 par **T1.1** : `backend/app/detection.py` (zone utilisée, en-tête, score, confiance, alertes), `scripts/mesurer_detection.py`, `tests/test_detection.py` (14 tests) et `DECISIONS.md` §29. Mesure réelle : 0 écart contre l'inventaire sur 5 classeurs, 3 `=` contre le seul gabarit réel rempli, code 2. Kit `--kit` : code 0. Suite : 61 tests OK. Commit `0d08dfa`, CI verte. |
| 10/12/2026 | **T1.2** : `backend/app/profilage.py`, `tests/test_profilage.py` (23 tests), `DECISIONS.md` §30. Contrôle sur la vraie colonne `SALAIRE ACTUEL` : décimal, 28/29, cardinalité 20, valeur fréquente `1859.1157652102197` trois fois. Suite : 84 tests OK. |
| 10/12/2026 | Lecture commune : `backend/app/lecture.py` (décision 31). `detection.py` et `profilage.py` importent les mêmes fonctions ; la copie `:g` de la détection disparaît au profit de `repr`. Suite : 84 tests OK. Commit `52ae1f9`, CI verte. |
| 10/12/2026 | `tests/test_lecture.py` : 2 tests qui empêchent une copie de lecture de revenir sans être vue (identité des fonctions ; comparaison du corps compilé, qui voit aussi une copie renommée). Commit `da030dd`, CI verte. Suite : 86 tests OK. |
| 10/12/2026 | **T1.3** : `backend/app/contrat.py` (schéma strict, validation, sauvegarde sans écrasement, relecture), `tests/test_contrat.py` (25 tests), `DECISIONS.md` §32, `DASHBOARD_CONTRATS_DIR` dans `config.py`, `contrats/` ignoré. Un seul vocabulaire de confiance depuis la détection (`fiable`, `à vérifier`, `ambigu`), rôle `ignorée` accentué. Suite : 111 tests OK. |
| 10/12/2026 | `scripts/prouver_formules.py` : la preuve des formules sans valeur devient rejouable (5 contrôles, classeur temporaire effacé, code 0 constaté), avec une ligne dans `AGENT.md` §5. La suite reste à 135 tests. |
| 10/12/2026 | Relecture de cette correction : commentaires et docstring raccourcis, `detecter_feuille` compare à `FIABLE` au lieu du texte `"fiable"`, les deux tests de refus de confiance fusionnés en un seul (`sûre`, `haute`, `moyenne`, `basse`), le test du vocabulaire unique construit un seul contrat à trois colonnes. Comportement vérifié inchangé : 24 tests pour T1.3, 110 au total. Commit `6d3dd68`, CI verte. |
| 10/12/2026 | **T1.4** : `backend/app/importation.py` (`lister_feuilles`, `FichierRefuse` avec ses 7 codes), `tests/test_importation.py` (17 tests), `DASHBOARD_TAILLE_MAX_MO` dans `config.py`, `DECISIONS.md` §33. Mesure réelle : les 5 classeurs lus, 9 feuilles listées, 2 feuilles vides nommées. Suite : 127 tests OK. |
| 10/12/2026 | **T1.5** : `analyser_colonnes` dans `backend/app/detection.py` (colonnes vides, colonnes remplies sans intitulé, en lettres Excel), `DECISIONS.md` §34, 5 tests de plus dans `tests/test_detection.py`. Kit : alerte `A, G` sur le fichier `01` ; mesure inchangée (0 écart). Suite : 132 tests OK. |
| 10/12/2026 | **T1.6** : écran E2. `backend/app/ecran.py` (liste des classeurs sans chemin, feuilles, état d'une feuille avec aperçu borné, correction de zone), 4 routes dans `main.py` (`GET /fichiers`, `/feuilles`, `/feuille`, `POST /zone`), `frontend/app/zone/page.tsx`, `tests/test_ecran.py` (15 tests), `DECISIONS.md` §35. `detecter_feuille` accepte `plage` et `entete_ligne`, et `lire_feuille` sert la même lecture que `detecter_classeur`. Suite : 151 tests OK, `next build` OK. Aucune dépendance ajoutée. |
| 10/12/2026 | **T1.7** : `backend/app/dates.py` (numéros de série lus avec le point de départ du classeur, question jour/mois avec les deux lectures, application des réponses), routes `GET /dates` et `POST /dates`, `profilage.date_ecrite` reçoit `ordre`, `ecran.lire_fichier` rend la grille et le point de départ des dates, `DECISIONS.md` §36, 17 tests dans `test_dates.py`. Mesure kit : `03` convertit 20 valeurs dont les 3 séries attendues ; `04` pose 15 questions et convertit 18 valeurs en `mm/jj`. Suite : 169 tests OK. |
| 10/12/2026 | Relecture de T1.7 : une date écrite sans ambiguïté porte la règle « date écrite, sans ambiguïté » (elle disait « (None) » sans réponse), une réponse inconnue est refusée par le code `reponse` au lieu de passer pour « pas répondu », la borne haute de `lire_serie` disparaît (elle était fausse en 1904). `tests/test_dates.py` : 19 tests. Suite : 171 tests OK, `scripts/etat_phase0.py` code 0, kit 0 ligne modifiée. Commit `daf9073`, CI verte (run 48553881834). |
| 12/12/2026 | **T1.8** : écran E3. `backend/app/validation.py` (colonnes proposées, aperçu avec la raison de chaque faute, lignes écartées, question des dates, contrat), routes `GET /colonnes` et `POST /colonnes`, `frontend/app/colonnes/page.tsx`, lien E2 → E3, `tests/test_validation.py` (23 tests), `DECISIONS.md` §37 ; `profilage.profiler_colonne` reçoit `limite`, `dates.analyser_colonne` reçoit `numeros`. Mesure réelle : les 5 classeurs validés sans changement ; kit `04` → 18 conversions en `mm/jj`. Suite : 194 tests OK, `next build` OK, `etat_phase0.py` code 0. |
| 12/12/2026 | Commit `0578e38` (T1.8, unicité sur l'intitulé, relecture) poussé ; CI verte (run 48975013816, job `tests` success, 5 étapes utiles OK). |
| 12/12/2026 | **Relecture de T1.8 et de la règle d'unicité** : `lecture.valeur` remplace les deux copies de l'accès à une cellule (`validation._case`, `dates._valeur`), et `test_lecture.py` garde les quatre modules ; `profilage` borne aussi les absences écrites par `limite`, donc l'aperçu E3 donne la raison de chaque valeur ; `_choix` construit chaque colonne une seule fois ; le champ `alertes` inutilisé quitte la réponse E3 et l'en-tête s'affiche ; `aria-label` sur les champs. Suite : 197 tests OK, `next build` OK. |
| 12/12/2026 | **Relecture de T1.9** : `profil_type` refuse une lettre invalide par `None` au lieu d'un indice 0 ; `_table` nomme `imposes` son dictionnaire et passe `type_impose` par mot-clé ; `valider_fichier` construit ce dictionnaire par une boucle lisible ; `_confiance` perd le test redondant sur le type « vide » (`nb_remplies` le couvre) ; la page regroupe ses trois appels dans `lancer` (message d'attente, refus affiché, rien à appliquer si l'appel échoue). Suite : 207 tests OK, `next build` OK. |
| 12/12/2026 | **T1.10** : règles bloquantes et messages. `validation._bloquants` (type `date` sans date lisible, mesure non numérique, rôle date sur un autre type ; une colonne ignorée ne bloque rien) ; `_colonne` rend `bloquants` et reçoit le rôle ; `profil_type` et `POST /colonne` reçoivent le rôle (rôle inconnu : 400, code `role`) ; `valider_fichier` refuse avant le contrat avec les mêmes phrases ; la page liste les conflits, marque la ligne et désactive le bouton ; bandeau jaune pour les alertes non bloquantes. `DECISIONS.md` §40, 12 tests. Mesure réelle : `PANNES` colonne `B` en `date` → « ne lit aucune date dans 56 valeur(s) remplie(s) » ; colonne `A` en « mesure » → conflit, bouton désactivé ; rôle « ignorée » → validation `valide: true`. Suite : 219 tests OK, `next build` OK, `etat_phase0.py` code 0, kit 0 ligne modifiée. |
| 12/12/2026 | Commit `6ad78e3` (T1.10, 8 fichiers) poussé ; CI verte (run 48981199117, `head_sha` 6ad78e3, job `tests` success, toutes les étapes OK). Les gabarits `01`, `05` et `06` sont restés hors index. |
| 12/12/2026 | **T1.9** : recalcul du profil au changement de type. `profilage.profiler_colonne` reçoit `type_impose`, le vocabulaire des types passe dans `profilage.TYPES` (importé par `contrat`), un décimal devient une faute dans une colonne « entier » ; `validation.profil_type` et `POST /colonne` rendent la colonne recalculée ; `valider_fichier` recalcule avant le contrat ; la page remplace la ligne et liste les valeurs fautives avec leur raison. `DECISIONS.md` §39, 7 tests dans `test_validation.py`, 3 dans `test_profilage.py`. Mesure réelle : `PANNES` colonne `A` en « texte » → 56 valeurs fautives, contrat avec la même alerte. Suite : 207 tests OK, `next build` OK, `etat_phase0.py` code 0, kit 0 ligne modifiée. |
| 12/12/2026 | **Correction de T1.8** (demandée par vous) : le contrat refusait deux `nom` identiques, donc renommer une colonne ne débloquait pas un fichier à deux en-têtes identiques. `contrat.valider_contrat` fait porter l'unicité sur `intitule` et laisse `nom` libre ; la règle de doublon de l'écran E3 est retirée pour n'en garder qu'une. `DECISIONS.md` §38, amendement de §32 et §37. Tests : `test_meme_nom_d_origine_accepte`, `test_intitule_en_double`, `test_renommer_debloque_deux_en_tetes_identiques`. Suite : 196 tests OK. Les 15 classeurs du corpus n'ont aucune collision d'en-tête : la preuve est un classeur fabriqué. |
| 12/12/2026 | **Relecture de T1.10** (demandée par vous) : un type ou un rôle inconnu envoyé hors écran est refusé avec sa lettre de colonne au lieu d'être ignoré en silence (`_erreur_type`, `_erreur_role`, partagées par `profil_type` et `valider_fichier`, refus avant toute lecture) ; `_apercu_valeurs` ne relit plus les cellules ; l'écran E3 calcule le profil une fois par colonne et par rendu, et rétablit le choix d'avant quand le serveur refuse ; `_zone` partage la lecture de la zone entre les deux routes. Sortie comparée à la version du commit précédent sur `PANNES.xlsx` : identique (table lue, 8 validations, 6 recalculs), sauf le message voulu d'un type inconnu. Amendement de `DECISIONS.md` §40. Suite : 219 tests OK, `next build` OK, `etat_phase0.py` code 0. Commit `49d1c45` (5 fichiers), pas poussé. L'API a été relancée : `POST /colonne` avec le type `pourcentage` rend 400 « « pourcentage » n'est pas un type connu (…) » et un rôle inconnu rend 400 code `role`. La page n'a pas été revue à l'écran après ce changement. |
| 12/12/2026 | **Dix classeurs d'épreuve** (demandés par vous) : `scripts/generer_classeurs.py` écrit `corpus/phase-0/classeurs-fabriques/` (graine fixe, provenance dans les propriétés du fichier, `.xlsx` ignorés par Git, notice versionnée). `DECISIONS.md` §41 : ils ne comptent **pas** comme fichiers réels, `etat_phase0.py` affiche toujours 5/15. Détection mesurée sur le dossier : 40 concordances contre `inventaire.py`, 0 écart, 10 non mesurables (aucun gabarit), code 2. Inventaire : 10 fichiers, 18 alertes, rapport `rapports/inventaire-fabriques.md`, code 0. `mesurer_detection.py` accepte maintenant un `--dossier` relatif (il appelait `relative_to` sur un chemin non résolu). Non commité. |
| 12/12/2026 | **Relecture des dix gabarits fabriqués** (demandée par vous) : comparaison ligne à ligne avec les `.xlsx` réellement écrits (feuille, en-tête, données, colonnes, fusions, lignes vides, exclusions), pas avec la sortie du détecteur. Cinq textes ne correspondaient pas et sont corrigés dans les gabarits `12`, `17`, `18`, `19` et `20` : « sans fusion » alors que l'en-tête en porte trois ; raison du doute sur les doublons mal placée ; ancien libellé « colonne au bord » resté dans `18` ; phrase cassée dans `19` ; exemple de durée « 3,5 » qui n'existe pas dans `20` (remplacé par « 5,4 » ligne 9). Aucune valeur de structure ne changeait. Mesure du dossier inchangée : 83 concordances, 0 écart, code 0. |
| 12/12/2026 | Commit `cfa3ef8` (17 fichiers : générateur, notice du dossier, dix gabarits, `.gitignore`, `mesurer_detection.py`, `DECISIONS.md`, `RESUME.md`, les deux notices) poussé ; CI verte (run 48990587030, conclusion `success`). Les gabarits `01`, `05` et `06` sont restés hors index. |
| 12/12/2026 | Commit `172f1b8` (`RESUME.md` seul : §9 et journal) poussé ; CI verte (run 48990759713, conclusion `success`). **Fin de session** : `main` à jour avec `origin/main`, le kit `corpus/phase-0/kit-de-depart/` n'est pas touché, seuls les gabarits `01`, `05` et `06` restent modifiés hors index (ils sont à vous). L'API (`127.0.0.1:8000`) et Next (`127.0.0.1:3000`) tournent encore : rien n'a été arrêté. |
| 12/12/2026 | **Gabarits des dix classeurs fabriqués** (demandés par vous) : un gabarit par classeur dans `tests/verite-terrain/` (`11-…` à `20-…`), écrit d'après `scripts/generer_classeurs.py` et non d'après la sortie du détecteur ; `_source` nomme la fonction et `redige_par` dit « construction du classeur ». `DECISIONS.md` §42. Mesure du dossier : **83 concordances, 0 écart, 0 non mesurable, code 0**. Un `?` reste affiché sur `13`, non compté : le gabarit écarte trois lignes vides, la comparaison ne sait confronter que des totaux ; le détecteur, lui, nomme ces trois lignes vides. Les quatre gabarits réels restent vides et `etat_phase0.py` reste à 5/15. Non commité. |
| 14/12/2026 | Commit `8ee3c57` (T1.12 et décisions 46 et 47, 6 fichiers) poussé ; CI verte (run 49396394019, conclusion `success`). Les gabarits `01`, `05` et `06` sont restés hors index. |
| 14/12/2026 | **Relecture de T1.12 et de la décision 47** : `_lecture` ne réutilise plus le nom du paramètre `exclues` (variable `hors`), les appels passent `exclues=` par mot-clé, les refus de `valider_fichier` passent par `_refus`, et la page n'a plus qu'une demande de profil (`demanderProfil`) pour ses trois changements ; `recharger` rend `false` sur refus et la saisie n'est vidée qu'en cas de succès ; un numéro non entier est refusé par l'écran. Comportement vérifié inchangé : 262 tests OK, `next build` OK, écarter/remettre/type/validation revus à l'écran. |
| 14/12/2026 | **Décision 47** : une colonne sans valeur sort du contrat. `validation._choix` rend ses lettres à part, `valider_fichier` les rend dans `colonnes_vides` sur chaque réponse, le type `vide` renvoyé par l'écran est ignoré, un type choisi la garde ; l'écran affiche « vide (aucune valeur) » et nomme les colonnes laissées dehors. `DECISIONS.md` §47, 5 tests dans `test_validation.py`. Mesure sur `01-titre-et-commentaire.xlsx` : contrat valide à six colonnes, `colonnes_vides: ["A"]`. Suite : 262 tests OK, `next build` OK, `etat_phase0.py` code 0. |
| 14/12/2026 | **T1.12** : les lignes écartées par vous. `validation._lignes_demandees` (numéro entier, dans la zone, pas déjà écarté, pas deux fois), `_lecture(..., exclues)` qui recalcule les lignes de données, `colonnes_fichier`, `profil_type` et `valider_fichier` reçoivent `exclues`, le contrat reçoit la réunion des deux listes ; `exclues` dans `GET /colonnes`, `POST /colonne` et `POST /colonnes` (remplace la liste venue de l'écran). L'écran ajoute « Numéro de ligne à écarter », liste les raisons et offre « Remettre cette ligne » sur les vôtres. `DECISIONS.md` §46, 7 tests dans `test_validation.py`. Mesure réelle sur `04-dates-ambigues.xlsx` : 18 → 17 lignes, contrat `lignes_exclues: [4]`. Suite : 257 tests OK, `next build` OK, `etat_phase0.py` code 0. |
| 10/12/2026 | **T1.5, formules sans valeur** : `detecter_classeur` relit le classeur sans `data_only`, `_formules` donne leurs positions ; une ligne qui n'en contient qu'une n'est plus « vide », elle est comptée et nommée (`lignes_formule`), et une colonne de formules n'est pas dite vide (décision 19, §34). 3 tests de plus. Suite : 135 tests OK. Aucun classeur du corpus n'a de formule sans valeur : seule la preuve par tests existe. |

## 8. Prochaine action

1. **Remplir les quatre gabarits réels encore vides** (MASSE SALARIALE, MENAGER, PANNES, SALARIES), à la main et classeur ouvert : sans eux, `scripts/mesurer_detection.py` reste en code 2 et T1.1 ne peut pas être déclarée bonne.
2. **Augmenter le corpus réel vers 15 classeurs** (décision 16) avant de conclure sur la détection. Dix classeurs d'épreuve existent (décision 41) et chacun a maintenant son gabarit (décision 42, mesure du dossier en code 0), mais ils sont inventés : ils ne remplacent aucun fichier réel.
3. **T1.3 et T1.4 sont faites** : contrat de dataset (décision 32), import et liste des feuilles avec refus nommés (décision 33).
4. **T1.5 à T1.12 sont faites** : lignes vides et colonnes (décision 34), écran E2 et correction de zone (décision 35), dates et numéros de série (décision 36), écran E3 de validation des colonnes (décision 37), recalcul du profil pour le type choisi (décision 39), règles bloquantes et messages (décision 40), contrat enregistré en versions numérotées (décision 43). La réponse aux dates entre dans le contrat avec la version 2 du schéma (décision 44) et elle reprofile sa colonne (décision 45) : faites le 13/12/2026. L'exclusion de lignes par vous est faite le 14/12/2026 (décision 46). **T1.13 est faite le 14/12/2026** (décision 48) : le parcours va de l'import à la lecture du contrat sur les 25 classeurs du corpus, et le taux de validation sans correction manuelle est mesuré à 24 sur 25. Les critères **A1 à A9** sont mesurés le 14/12/2026 (§5 sexdecies) : A1, A2, A4, A5, A6 et A7 passent ; A3 est un écart assumé (décisions 49 et 50 : « n/a » est une absence écrite, pas une faute, et le badge reste `fiable`) ; A8 passe depuis le 15/12/2026 (décision 52 : les noms de flux OLE2 sont lus en UTF-16LE ; un vrai classeur chiffré par Excel reçoit `protege`) ; A9 est partiel (0 erreur non gérée, mais 5 fichiers réels sur 15).
5. Après chaque étape : `.venv/Scripts/python scripts/etat_phase0.py; echo "CODE=$?"` doit rester à **0**, et la suite de tests doit passer.

## 9. Ce qui est modifié et non commité (au 15/12/2026)

```
 M tests/verite-terrain/01-titre-et-commentaire.json   (rempli par l'utilisateur)
 M tests/verite-terrain/05-nombres-en-texte.json      (rempli par l'utilisateur)
 M tests/verite-terrain/06-sous-totaux-au-milieu.json (rempli par l'utilisateur)
```

T1.1 à T1.13 sont commités et poussés, décision 48 comprise (T1.13, sa relecture et la mesure A1 à A9). La décision 49 (A3, écart assumé) est écrite dans `DECISIONS.md` et `RESUME.md`, commitée et poussée, avec une CI verte (journal §7). La décision 50 (badge `fiable`, option A) est écrite dans `DECISIONS.md` et `RESUME.md`, commitée et poussée, avec une CI verte (journal §7). La décision 51 (A8, option B : mesure sur un vrai classeur chiffré) est commitée et poussée, avec une CI verte (journal §7). La décision 52 (option A : marques OLE2 en UTF-16LE dans le code et le test, mesure sur un vrai classeur chiffré) est écrite, appliquée, commitée et poussée, avec une CI verte (journal §7). Les dix classeurs d'épreuve (décision 41), leurs dix gabarits (décision 42), le générateur, le `.gitignore`, le `--dossier` relatif de `mesurer_detection.py` et les deux notices sont commités et poussés, avec la relecture de T1.10. La CI se lit sur la page Actions du dépôt ; `git log -1 --oneline` donne le dernier commit.

Ces trois fichiers appartiennent à l'utilisateur : ne pas les committer sans demande explicite (`AGENT.md` §3).

## 10. Vérifier soi-même, sans me croire

```
.venv/Scripts/python -m unittest discover -s tests -v
.venv/Scripts/python scripts/etat_phase0.py; echo "CODE=$?"
.venv/Scripts/python scripts/mesurer_detection.py; echo "CODE=$?"
.venv/Scripts/python scripts/mesurer_detection.py --kit; echo "CODE=$?"
.venv/Scripts/python scripts/bout_en_bout.py; echo "CODE=$?"
.venv/Scripts/python scripts/prouver_formules.py; echo "CODE=$?"
.venv/Scripts/python scripts/inventaire.py --dossier corpus/phase-0/fichiers-utilisateur --sortie rapports/inventaire.md
.venv/Scripts/python scripts/comparer_verite_terrain.py --rapport rapports/inventaire-kit.md
```

Chaque commande dit ce qu'elle a trouvé et sort avec un code : `0` accord ou phase close, `1` écart ou point bloquant, `2` incomplet. Ces rapports vont dans `rapports/`, qui n'est pas versionné. La mesure de T1.1 n'écrit aucun fichier : elle affiche tout à l'écran.
