
# Message de démarrage — Phase 0

*À copier-coller tel quel comme premier message dans le mode Code, après avoir ajouté au projet `specification-dashboard-excel.md`, `plan-de-developpement.md` et le dossier du kit de départ (`corpus/phase-0/kit-de-depart/`, voir plus bas).*

---

## Contexte du projet

Je construis une application qui génère un dashboard à partir d'un fichier Excel importé : l'utilisateur dépose un fichier, l'application analyse les colonnes, il corrige les types et les intitulés, il définit ses requêtes, choisit le rendu (graphique, chiffre clé, tableau, ou les deux), puis exporte le dashboard en PDF et en Word, avec un court texte d'analyse sous chaque visuel.

Deux documents font autorité dans ce projet :

- `specification-dashboard-excel.md` — la spécification complète (parcours, écrans, contrats de données, critères d'acceptation).
- `plan-de-developpement.md` — le plan en 6 phases avec les tâches `T…`.

**Lis-les en entier avant d'écrire une ligne de code**, lis aussi le `README.md` du kit décrit à la section suivante, puis résume-moi en dix lignes ce que tu en as retenu, pour que je vérifie que nous sommes d'accord.

## La règle du projet, non négociable : l'application n'invente rien

Cette règle passe avant toute considération de rapidité, d'esthétique ou de simplicité. Concrètement :

1. **Aucun chiffre sans calcul.** Tout nombre affiché, dans un graphique, un tableau, un export ou un texte, doit provenir d'une requête exécutée sur les données réellement importées. Jamais d'exemple, jamais d'ordre de grandeur, jamais de valeur « pour voir ».
2. **Pas d'IA générative dans le chemin des données.** La lecture du fichier, la détection des types, les agrégations et la rédaction des textes d'analyse sont déterministes : mêmes données en entrée, même résultat en sortie. Pas de modèle de langage pour deviner une colonne, une unité ou un total. Si tu penses qu'une IA serait utile quelque part, tu me le proposes, tu ne l'intègres pas.
3. **Le doute se voit et se corrige.** Dès que l'application n'est pas sûre — ligne d'en-tête incertaine, date ambiguë jour/mois, colonne à moitié numérique, unité inconnue — elle le dit à l'écran, avec un niveau de confiance et une action de correction. Elle ne choisit jamais en silence.
4. **Pas de correction silencieuse.** Une valeur qui ne correspond pas au type annoncé est listée et montrée à l'utilisateur, pas convertie en douce, pas remplacée par zéro, pas supprimée sans trace.
5. **Aucune donnée de démonstration dans le produit.** Les données de test vivent uniquement dans les tests et les scripts. Si l'interface a besoin d'un état vide, il est vide, pas rempli d'exemples plausibles.
6. **Les erreurs sont visibles, jamais avalées.** Pas de `try/except` muet, pas de valeur par défaut inventée, pas de message technique brut non plus : un message qui dit ce qui s'est passé et quoi faire.
7. **Tu ne devines pas mes intentions.** Si la spécification est ambiguë sur un point, tu poses la question au lieu de trancher seul, et tu notes la décision dans un fichier `DECISIONS.md` à la racine.
8. **Tu ne modifies jamais** `specification-dashboard-excel.md` ni `plan-de-developpement.md`. Si une tâche te semble mal conçue, tu me le dis dans le chat.

## Le kit de départ : dix fichiers Excel déjà dans le projet

Pour ne pas perdre de temps avant que mes vrais fichiers soient prêts, le projet contient un kit dans `corpus/phase-0/kit-de-depart/` :

- dix classeurs `01-…xlsx` à `10-…xlsx`, chacun construit autour d'un défaut précis : titre et commentaire au-dessus de l'en-tête, cellules fusionnées, dates écrites en texte, dates ambigües jour/mois, montants en texte avec unités, sous-totaux intercalés au milieu du tableau, plusieurs feuilles dont une masquée, doublons de casse et d'espaces, 35 colonnes dont 25 quasi vides, 50 000 lignes avec cinq anomalies noyées ;
- `fiches/` : une fiche Markdown par fichier — le piège, la réponse attendue (feuille, ligne d'en-tête, nombre de lignes, types, lignes à exclure), les anomalies numérotées ;
- `manifeste.json` : les mêmes informations dans un format lisible par un programme ;
- `README.md` : l'index, l'ordre dans lequel les aborder, et quatre contrôles à faire à la main ;
- `generer_kit_corpus.py` et `verifier_kit.py` : de quoi le régénérer à l'identique et le contrôler (31 vérifications).

Quatre règles sur ce kit. Elles ne sont pas négociables :

1. **L'application ne lit jamais les fiches, le manifeste ni le README.** Ces fichiers sont des références pour comparer, pour toi et pour les tests. Aucune ligne de code du produit ne s'en sert pour connaître une ligne d'en-tête, un type de colonne ou une ligne à exclure : elle doit le trouver en analysant le classeur, exactement comme pour un fichier que je déposerais demain. Un test automatisé, lui, a le droit de lire une fiche et de comparer le résultat — c'est même ce que je veux, à condition qu'il échoue franchement quand l'application se trompe.
2. **Le kit n'est pas une donnée de démonstration.** Ces dix fichiers ne s'affichent jamais dans l'interface, ne sont jamais préchargés, ne servent pas à remplir un état vide.
3. **On ne le modifie pas.** Il est reproductible et sert de référence stable. Les fichiers que j'ajoute vont dans le corpus, à côté, jamais dans ce dossier.
4. **Il ne termine pas la phase 0.** Dix fichiers ne font pas quinze, et ce ne sont pas de vrais fichiers : ils ne remplacent pas la tâche T0.1.

## Ce que je te demande maintenant : la phase 0 uniquement

Nous faisons **uniquement la phase 0 — Socle et corpus de test**. Tu n'anticipes aucune tâche des phases 1 à 5, même si tu vois comment faire. On valide la phase 0 ensemble, puis je te donnerai le feu vert pour la suite.

Ordre imposé par le plan :

1. **T0.3 (technique, de ton côté)** — Monter le squelette : un backend minimal, un frontend minimal, un dossier pour les fichiers Excel, un dossier pour les rapports. Je dois pouvoir lancer les deux et voir une page qui répond. Le dossier des fichiers Excel est celui où je déposerai mes vrais fichiers : il est distinct de `corpus/phase-0/kit-de-depart/`.
2. **T0.1 (moi)** — Je rassemble 15 à 20 fichiers Excel réels et difficiles (export d'outil, colonnes décalées, dates en texte, lignes de totaux…). Tu me dis exactement où les déposer et sous quel nom, sans rien inventer à leur place. Le kit ne compte pas pour ces quinze : il en faut au moins cinq à moi, en plus des dix du kit.
3. **T0.2 (moi, aidée par toi)** — Pour 3 fichiers, j'écris à la main la vérité terrain : quelle ligne est l'en-tête, quel type pour chaque colonne, quelles lignes doivent être exclues. Tu me fournis le gabarit (`tests/verite-terrain/*.json` ou équivalent) avec les champs à remplir et un exemple commenté. Commence par trois fichiers du kit (je te suggère `01`, `05` et `06`), que je remplis **avant** d'ouvrir leur fiche ; la fiche sert ensuite à comparer, et un écart entre les deux est une information sur ma lecture, pas une erreur à corriger en silence. Au moins un des trois doit être un fichier réel, dès que j'en ai déposé.
4. **T0.4 / T0.5** — Point de contrôle `/health` côté backend, page qui l'appelle côté frontend.
5. **T0.6** — Script d'inventaire du corpus : pour chaque fichier, les feuilles, les dimensions, et les suspicions (lignes vides, en-têtes décalés, colonnes vides, cellules fusionnées). Sortie : un rapport lisible dans un fichier texte ou Markdown, un résumé dans le terminal.

   Fais-le tourner d'abord sur les dix fichiers du kit, puis sur les miens. Sur le kit, le rapport doit retrouver les pièges documentés : l'en-tête en ligne 6 du fichier `01`, les trois sous-totaux au milieu du `06`, les 49 999 lignes de données du `10` (la ligne 1235 est vide), la feuille masquée du `07`, les 4 régions distinctes du `02` sur les 12 cellules après dépliage des fusions. Un piège non détecté est un résultat à me signaler, pas à contourner en codant en dur le nom du fichier.
6. **T0.7** — Dépôt initialisé avec un test automatisé minimal qui tourne en une commande.

## Choix techniques de départ

- Backend : Python avec FastAPI. Lecture Excel : openpyxl / pandas. Base de travail : DuckDB, en local.
- Frontend : React (Next.js) avec AG Grid et ECharts.

**La première version est 100 % locale, et doit le rester :**

- L'application démarre sur mon ordinateur et fonctionne sans connexion internet. Mes fichiers Excel, les données et les exports ne quittent jamais la machine.
- Pas de compte, pas d'authentification, pas de service externe, pas de clé d'API, pas de base distante, pas de télémétrie, aucun envoi de données vers un tiers — y compris pour « améliorer » une détection ou rédiger un commentaire.
- Elle pourra être hébergée plus tard, pour plusieurs personnes. Construis donc de façon à ce que ce soit possible sans tout réécrire : toute la logique métier côté serveur (jamais dans le navigateur), chemins de fichiers et dossiers configurables plutôt que codés en dur, et les données jamais stockées dans le navigateur.
- Mais **ne construis pas** maintenant l'authentification, les comptes, la gestion des droits ni l'hébergement : c'est explicitement hors du périmètre de cette phase et des suivantes. Si un choix technique t'y oblige, signale-le-moi avant.
- Si tu estimes qu'un de ces choix est mauvais, dis-le-moi **avant** de l'implémenter, avec une raison concrète. Sinon, tu t'y tiens.

## Comment je veux travailler avec toi

- Explique-moi ce que tu fais en français simple, sans jargon non expliqué : je ne suis pas développeuse.
- Une étape à la fois. À la fin de chaque étape : ce qui marche, ce qui ne marche pas encore, et la commande exacte que je dois lancer pour vérifier moi-même.
- Ne me demande pas mon avis sur des détails réversibles (nom d'une variable, organisation d'un dossier) : choisis et continue.
- Demande-moi mon accord avant d'ajouter une dépendance, un outil ou un service que le plan ne prévoit pas.
- Ne me dis jamais qu'une chose fonctionne sans l'avoir vérifiée : montre la sortie de la commande ou du test.

## La phase 0 sera terminée quand

- Le corpus contient au moins 15 fichiers, chacun avec sa fiche (le piège qu'il contient, ce que l'application devrait répondre) — dont au moins 5 fichiers réels que j'ai fournis, en plus des dix du kit.
- 3 fichiers ont une vérité terrain écrite à la main, dont au moins un fichier réel, et sans recopier les fiches du kit.
- Le script d'inventaire passe sur les 10 fichiers du kit **et** sur mes fichiers réels sans plantage, et retrouve dans le rapport les pièges attendus du kit (voir T0.6).
- Aucune ligne de code du produit ne lit `manifeste.json`, `fiches/` ni le `README.md` du kit ; tu me montres la recherche qui le prouve.
- L'application démarre, affiche une page, et cette page répond via `/health`.
- Le test automatisé passe en une seule commande.

## Pour commencer, maintenant

1. Lis les deux documents, le `README.md` du kit et deux fiches (celle du `01` et celle du `06`), puis résume-moi en dix lignes ce que tu en as retenu.
2. Dis-moi ce que tu vas installer et pourquoi, en une phrase par outil.
3. Crée le squelette (T0.3) et indique-moi le dossier exact où déposer mes fichiers Excel — un dossier distinct du kit.
4. Enchaîne sur le script d'inventaire (T0.6) et fais-le tourner sur les dix fichiers du kit : c'est le premier vrai test, et il ne dépend d'aucun fichier à moi.
5. Ne fabrique aucun fichier Excel de ton côté et ne touche à rien dans `corpus/phase-0/kit-de-depart/`. Montre-moi la sortie de l'inventaire sur le `06` et sur le `10`, puis arrête-toi et attends mes fichiers réels.