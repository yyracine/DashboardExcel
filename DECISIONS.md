# Décisions prises pour la phase 0

*Journal des points où la spécification, le plan ou le message de démarrage ne disaient pas la même chose, ou ne disaient rien. Une décision par ligne, avec sa raison. À compléter au fil du projet.*

---

## 1. Numérotation des tâches

Le plan emploie deux numérotations différentes : sa partie « Commencer par » appelle T0.2 la vérité terrain et T0.3 le squelette, alors que sa liste cochable appelle T0.2 « une fiche par fichier », T0.3 « la vérité terrain » et T0.4 le backend.

**Décision (phase 0)** : on retient la numérotation du message de démarrage, qui est celle utilisée dans tous les échanges et rapports d'avancement :

| Réf. | Contenu |
|---|---|
| T0.1 | Rassembler les fichiers réels (vous) |
| T0.2 | Vérité terrain écrite à la main sur 3 fichiers (vous, gabarit fourni par moi) |
| T0.3 | Squelette technique (backend, frontend, dossiers) |
| T0.4 | Backend minimal + point de contrôle `/health` |
| T0.5 | Page qui appelle `/health` |
| T0.6 | Script d'inventaire du corpus |
| T0.7 | Dépôt initialisé + test automatisé |

**Conséquence** : « T0.2 » ne veut jamais dire « squelette » dans ce projet.

## 2. Ordre d'exécution

Le plan impose T0.1 → T0.2 → T0.3 et interdit d'inverser. Le message impose T0.3 d'abord.

**Décision** : T0.3 puis T0.1 puis T0.2, comme le demande le message. Raison : le travail technique ne dépend d'aucun fichier de vous, alors que T0.1 et T0.2 dépendent de votre temps. Écart assumé et signalé par rapport au plan.

## 3. Critère du fichier `02` (régions)

Le message (et le `README.md` du kit, ligne 37) annonçait « 8 valeurs de région après dépliage ». C'est faux : le classeur contient 4 blocs fusionnés de 3 lignes, soit 12 cellules couvertes et **4 valeurs distinctes** (Nord, Sud, Ouest, Est). La fiche `02` le décrivait déjà correctement (« 8 lignes exploitables sur 12 » en lecture naïve).

**Décision** : le critère de l'inventaire est « 4 régions distinctes sur 12 cellules après dépliage ». Le message de démarrage est corrigé. **Le `README.md` du kit n'est pas modifié**, puisque la règle 3 du message interdit de toucher au kit : l'erreur y reste, elle est signalée ici et dans le compte rendu.

**Tranché et confirmé le 8 décembre 2026 — voir la décision 18.**

## 4. Emplacements

- Fichiers Excel réels : `corpus/phase-0/fichiers-utilisateur/` — dossier distinct du kit, jamais préchargé, jamais affiché.
- Rapports : `rapports/` (rapport d'inventaire en Markdown).
- Le kit reste en lecture seule : `corpus/phase-0/kit-de-depart/`.

**Décision** : le code produit ne connaît aucun chemin du kit. L'inventaire reçoit les dossiers à analyser en argument (`--dossier`), et son défaut est le dossier des fichiers réels.

## 5. Chemins configurables

**Décision** : deux variables d'environnement, avec des valeurs par défaut raisonnables :

- `DASHBOARD_FICHIERS_DIR` — dossier des fichiers Excel déposés ;
- `DASHBOARD_RAPPORTS_DIR` — dossier des rapports.

Aucun chemin absolu n'est écrit dans le code. L'hébergement ultérieur ne demandera pas de réécriture.

## 6. IA générative

La spécification (P1, §7) autorise un modèle de langage pour trois usages (proposer des intitulés, suggérer des requêtes, rédiger le commentaire). Le message de démarrage l'interdit partout et exige des textes déterministes.

**Décision pour la phase 0** : aucune IA, aucun service externe, aucune clé d'API.

**Tranché le 8 décembre 2026 — voir la décision 17 : gabarits déterministes, aucune IA, y compris en phase 3.**

## 7. Données de démonstration

**Décision** : aucune donnée de démonstration dans le produit, aucun état vide rempli d'exemples, aucun préchargement du kit. L'écran E1 de la spécification prévoit pourtant « un lien vers un fichier d'exemple » : ce point est en suspens et sera tranché en phase 1. Rien n'est construit pour l'instant.

## 8. Pile technique de la phase 0

- Backend : Python 3.15 + FastAPI + Uvicorn, dans un environnement virtuel local `.venv/`.
- Frontend : Next.js (React) + TypeScript, polices système (aucune police téléchargée chez Google), télémétrie Next.js désactivée par variable d'environnement dans les scripts.
- AG Grid et ECharts ne sont pas installés : ils serviront en phase 1 et 2, et les installer maintenant serait du poids sans usage.
- Dépendances de la phase 0 : `fastapi`, `uvicorn`, `openpyxl`. Toutes sont prévues par la spécification ou le kit.

## 9. L'inventaire est un diagnostic, pas un détecteur

**Décision** : `scripts/inventaire.py` décrit et signale ; il ne corrige rien, ne convertit rien, n'écrit jamais dans le dossier analysé. Il n'anticipe pas la phase 1 : pas de moteur de détection caché dedans. Ses heuristiques d'en-tête sont annoncées avec un score et un niveau de confiance, jamais comme une vérité.

## 10. Formats : ce qui est lu, ce qui ne l'est pas

Les `.xlsx` et `.xlsm` sont lus par `openpyxl`.

**Le `.csv` est lu depuis le 8 décembre 2026, sans aucune dépendance** : `csv` et `io` de la bibliothèque standard. Règle appliquée : le séparateur et l'encodage sont mesurés puis **écrits dans le rapport avec leur raison**, jamais choisis en silence. Quand le fichier est entièrement ASCII, le rapport dit que le choix de l'encodage n'est pas décisif — c'est un doute montré, pas une décision cachée. Quand un encodage résiste, il tombe en `latin-1` et le dit, au lieu de remplacer les caractères fautifs.

Un CSV ne porte aucun type : le rapport précise que les types du tableau sont déduits des valeurs, pas lus dans le fichier. Il n'a ni fusions ni feuille masquée : l'analyse reçoit une liste de fusions vide, ce qui est exact.

`.xls` (format 97-2003) reste non lu : `openpyxl` ne le gère pas. Le support demande une dépendance (`python-calamine` recommandée, `xlrd` possible), donc votre accord, et l'installation attend qu'un fichier `.xls` réel apparaisse dans le corpus. L'inventaire le signale comme « non lu » au lieu de planter.

## 11. Gabarit de vérité terrain (T0.2)

Le JSON n'accepte pas de commentaires.

**Décision** : les clés qui commencent par `_` sont des commentaires (`_note`, `_colonnes_note`…). Le gabarit est en place dans `tests/verite-terrain/` : un `LISEZ-MOI.md` qui explique l'exercice et l'ordre (remplir avant de lire la fiche), un `_exemple.json` entièrement rempli mais portant sur un classeur **imaginaire** — un exemple pris sur le `01`, le `05` ou le `06` aurait soufflé la réponse — et les trois gabarits vides `01`, `05`, `06`, sans aucune valeur préremplie.

## 12. La page appelle le serveur (T0.5)

**Décision** : l'adresse de l'API n'est pas écrite en dur dans la page. Elle vient de `DASHBOARD_API_URL`, avec `http://127.0.0.1:8000` par défaut, ce qui reste cohérent avec la décision 5 (aucun chemin figé).

L'appel est fait par le serveur Next, pas par le navigateur : `cache: "no-store"` et `dynamic = "force-dynamic"`. Sans le second, Next figerait la réponse du serveur à la construction et servirait ensuite un état périmé — c'est exactement le genre de chiffre inventé que le projet s'interdit.

**Si le serveur ne répond pas, la page l'affiche** (raison de l'échec, adresse interrogée, commande pour démarrer le backend). Elle n'affiche jamais « ok » par défaut.

## 13. Le test automatisé (T0.7)

**Commande unique** : `.venv/Scripts/python -m unittest discover -s tests -v`

**Décision** : bibliothèque standard seulement (`unittest`, `subprocess`). Pas de `pytest`, pas de `httpx` : le `.venv` n'en contient aucun, et en ajouter un violerait la règle « pas de dépendance sans accord ». `/health` est donc appelé directement à travers l'interface ASGI, sans ouvrir de port.

Ce qu'il vérifie :

1. `/health` répond 200 avec exactement `statut`, `service`, `version`, et la réponse ne contient aucun chemin de la machine.
2. Passé sur les dix fichiers du kit, l'inventaire retrouve les cinq pièges documentés, et les empreintes SHA-256 des fichiers du kit sont identiques avant et après (l'inventaire n'écrit jamais dans le dossier analysé).
3. Aucun fichier de `backend/`, `frontend/app/` ou `scripts/` ne lit les fiches, le manifeste ni le `README.md` du kit. Nommer le dossier du kit reste permis : c'est le corpus à analyser, et le contrôle de la phase 0 doit compter ses dix fichiers ; `backend/` et `frontend/app/`, qui n'ont jamais à le faire, ne le nomment pas du tout. Première version du test trop large : elle refusait le mot `kit-de-depart` partout, ce qui n'est pas la règle écrite.

Les attendus sont écrits dans le test, pas importés du `manifeste.json` : le test a le droit de lire les fiches (règle 1 du message), mais s'il recopiait le manifeste, une erreur du kit rendrait le test complice de cette erreur.

Ce qu'il ne fait pas, et qui reste vérifié à la main : la page web (aucun navigateur n'est piloté par le test).

## 14. Contrôle d'état de la phase 0

`scripts/etat_phase0.py` dit en une page ce qui manque pour clore la phase 0. Il est en **lecture seule** : il compte les classeurs du kit et les fichiers réels déposés, cherche une fiche par fichier réel, lit les gabarits de vérité terrain et liste leurs champs encore vides. Code de sortie `1` tant qu'il reste un point bloquant, `0` sinon.

**Ce qu'il ne prétend pas savoir** : les critères techniques (`/health`, inventaire sans plantage, code du produit sans lien vers les réponses du kit). Il les renvoie à la commande de test au lieu de les deviner.

**Point non tranché** : où vivent les fiches des fichiers réels. Le contrôle cherche une fiche portant le même nom que le classeur dans `corpus/phase-0/fichiers-utilisateur/`, et signale l'absence — il n'impose pas un dossier que personne n'a décidé. À trancher quand les premiers fichiers arriveront.

## 15. Les classeurs réels ne sont pas versionnés

Le dossier `corpus/phase-0/fichiers-utilisateur/` se trouve dans le dépôt, lui-même poussé sur GitHub. Y déposer des données de clients puis lancer `git add -A` les enverrait chez l'hébergeur — et un commit poussé ne s'efface pas vraiment.

**Décision** : tout ce qui se trouve dans ce dossier est ignoré, **sauf les documents Markdown** (le `LISEZ-MOI.md`, et les fiches si on les y place). Un classeur ne peut donc pas partir par accident, quelle que soit son extension (`.xlsx`, `.xls`, `.xlsb`, `.ods`, `.csv`…), y compris dans un sous-dossier.

**Conséquence assumée** : le corpus réel n'est pas sauvegardé par GitHub. Il doit l'être ailleurs. Si un classeur doit un jour être versionné, il faut une copie anonymisée, dans un autre dossier, et un ajout explicite : l'ignorance n'est pas contournée en silence.

**Conflict possible** : le plan de développement veut que le corpus vive dans le dépôt. Ce n'est vrai que pour le kit, qui est fictif. Les fichiers réels restent locaux — écart assumé, pour la même raison qui interdit les données de démonstration dans le produit.

## 16. Volume du corpus réel : 5 pour clore, 15 pour mesurer

Le plan et le message ne demandent pas la même chose. Le plan (T0.1) : « 15 à 20 fichiers réels et difficiles ». Le message : au moins 15 fichiers au total, dont au moins 5 réels en plus des dix du kit — donc 5 réels. Le même mot « 15 » ne désigne pas la même chose.

**Options**

| Option | Conséquence |
|---|---|
| 5 réels (15 au total avec le kit) | La phase 0 se clôt dès 5 fichiers, sans changer l'outil de contrôle (`MINIMUM_REELS = 5`, `MINIMUM_TOTAL = 15`). Mais 5 fichiers ne couvrent pas la variété des exports réels : c'est assez pour démarrer, pas assez pour conclure. |
| 15 réels (25 au total) | Couverture bien meilleure pour la détection de la phase 1, mais repousse toute la suite tant que les 15 ne sont pas réunis, anonymisés et autorisés. |
| Aucun seuil chiffré | Impossible à contrôler : le critère « le corpus est suffisant » n'est vérifiable par personne, et `scripts/etat_phase0.py` n'aurait plus rien à mesurer. |

**Décision** : **5 fichiers réels pour clore la phase 0**, et **15 fichiers réels comme seuil d'entrée de la phase 1**, avant que la détection (T1.1) soit déclarée bonne.

**Raison** : les deux nombres servent deux buts différents. 5 débloque la mesure tout de suite ; 15 sans délai repousserait tout le reste pour un gain qui ne sert qu'à la détection. Le seuil de clôture existant est déjà celui de l'outil de contrôle : rien à modifier dans le code.

**Conséquence assumée** : entre les deux, la détection de phase 1 sera mesurée sur 5 fichiers seulement — insuffisant pour conclure. Ce déséquilibre doit apparaître dans le critère de sortie de T1.1, pas être oublié.

## 17. IA générative : aucune, décision ferme

Rappel du conflit (décision 6) : le message interdit l'IA, la spécification (§7, phase 3) l'autorisait pour proposer des intitulés, suggérer des requêtes et rédiger le commentaire.

**Options**

| Option | Conséquence |
|---|---|
| Aucune IA : gabarits déterministes | Les phrases d'analyse sont construites à partir des seuls nombres calculés. Reproductible, hors ligne, testable. Coût : un travail éditorial pour que les textes restent lisibles sans modèle. |
| IA en phase 3 seulement | Conforme à la spécification, mais exige une clé, un appel réseau et une politique de données dans le chemin du texte. Un modèle peut formuler un chiffre qu'il n'a pas calculé, même nourri d'agrégats exacts. |
| IA optionnelle, désactivée par défaut, avec repli déterministe | Sauve la spécification et le hors-ligne, mais double le chemin du texte, donc double les tests et les cas d'erreur, pour un bénéfice non mesuré. |

**Décision** : **option A — aucune IA, aucun service externe, aucune clé, y compris en phase 3.**

**Raisons** : 1) le message exige « 100 % local, sans compte, sans service externe, sans télémétrie » ; les deux autres options rendent cette exigence conditionnelle. 2) La règle « l'application n'invente rien » est structurellement incompatible avec un modèle qui peut produire une affirmation non calculée. 3) L'option C double la surface de test sans preuve d'un gain.

**Conséquences** : la spécification §7 reste en écart et **n'est pas modifiée** (elle est intouchable, comme tout le reste de ce document). T3.1 devra produire ses phrases avec des gabarits par type de visuel, à partir des seuls agrégats calculés. Le coût est éditorial, pas technique — et il se planifie.

## 18. Le README du kit garde son erreur

Le `README.md` du kit annonce « 8 valeurs de région » pour le fichier `02` ; la réalité est 4 valeurs sur 12 cellules (décision 3).

**Options**

| Option | Conséquence |
|---|---|
| Ne pas toucher au kit | Le kit reste identique à ce qui a été livré, donc comparable et reproductible. Une phrase fausse subsiste dans un fichier de référence. |
| Corriger le `README.md` seul | L'erreur disparaît du kit, mais `generer_kit_corpus.py` la réécrirait à la prochaine génération : le kit cesse d'être reproductible à l'identique. |
| Corriger le `README.md` et le générateur | Cohérent, mais le kit n'est plus byte pour byte celui du départ, et `verifier_kit.py` (31 vérifications) doit être relu et rejoué. |

**Décision** : **ne pas toucher au kit**. L'erreur reste dans `corpus/phase-0/kit-de-depart/README.md` ; elle est corrigée dans `docs/message-demarrage-phase-0.md` et consignée ici (décisions 3 et 18).

**Raison** : le kit est une référence stable et reproductible, pas une documentation à maintenir. Sa valeur vient de ce qu'il ne bouge pas ; corriger une phrase pour un lecteur hypothétique coûterait sa fiabilité pour tous les autres usages (tests, comparaison, régénération).

**Conséquence** : qui lit ce `README.md` sans lire ce journal lira une erreur. C'est le prix, et il est écrit ici. Si le kit est un jour régénéré volontairement, la correction du générateur devient possible en une passe — mais ce n'est pas la phase 0.

## 19. Une formule sans valeur calculée n'est pas une cellule vide

`openpyxl` en `data_only=True` ne rend que la valeur qu'Excel a calculée et enregistrée. Un classeur écrit par un script, ou jamais recalculé, n'en a aucune : ses formules arrivaient comme des cellules vides, et l'inventaire pouvait annoncer « colonne entièrement vide » sur du contenu réel.

**Options**

| Option | Conséquence |
|---|---|
| Compter ces cellules comme vides (comportement d'avant) | Simple, mais faux : le rapport affirme l'absence d'un contenu qu'il n'a pas pu lire. |
| Les compter comme remplies | Faux dans l'autre sens : aucune valeur n'existe, la complétude et les types seraient inventés. |
| Les exclure des deux et les signaler | Le rapport nomme les cellules, la complétude ne porte que sur les valeurs connues, et le doute est visible. |

**Décision** : troisième option. Une formule dont Excel a enregistré la valeur reste une valeur normale et n'est jamais signalée — sinon chaque classeur réel serait couvert d'alertes. Une formule **sans** valeur est signalée avec ses coordonnées ; elle n'entre ni dans les cellules remplies ni dans le dénominateur de la complétude, et une ligne qui ne contient qu'une telle formule n'est pas classée « ligne vide » (sans quoi elle disparaîtrait des données retenues).

**Conséquence assumée** : quand des formules manquent, le dénominateur de la complétude n'est plus le nombre de lignes retenues. Le rapport l'écrit alors en clair (« 100 % (1/1 connues) »), pour que le chiffre reste vérifiable.

**Coût** : une seconde lecture du classeur, sans `data_only`, pour connaître les positions des formules. Elle double la lecture du fichier ; la suite de tests passe d'environ 20 s à 21 s sur les dix fichiers du kit.

## 20. Un classeur en système de dates 1904 est signalé

Excel pour Mac comptait les dates depuis le 1er janvier 1904 ; le classeur le déclare par un drapeau (`date1904="1"`), et rien d'autre ne le trahit. Un outil qui ignore ce drapeau relit les mêmes numéros de série avec 1 462 jours de plus — quatre ans — et aucune erreur n'apparaît : ni dans Excel, ni dans un export, ni dans un rapport.

**Options**

| Option | Conséquence |
|---|---|
| Ne rien dire, lire avec le drapeau | Les dates du rapport sont justes pour ce fichier, mais rien ne prévient que le fichier est piégé pour tout le reste de la chaîne. |
| Convertir les dates en 1900 dans le rapport | Le rapport afficherait des dates qui ne sont plus celles du fichier ; c'est une correction silencieuse, interdite. |
| Lire avec le drapeau et signaler le classeur | Les valeurs restent celles du fichier, et le danger est écrit en clair, avec sa cause et son ampleur. |

**Décision** : troisième option. Le drapeau est lu par `openpyxl` (`wb.epoch`), donc les dates du rapport sont celles du classeur. Une alerte au niveau du fichier — pas de la feuille, le choix appartient au classeur — dit que les dates partent de 1904, que l'écart est de 1 462 jours (quatre ans), et que toute copie, tout export ou tout outil qui ignore le drapeau les décalera sans erreur visible. Elle apparaît dans la section du fichier, dans la sortie terminal et dans le compte d'alertes.

**Conséquence assumée** : aucun classeur du kit n'est en 1904, donc l'alerte n'y apparaît pas. Le test la vérifie sur un classeur fabriqué : le drapeau est injecté dans `xl/workbook.xml` (`<workbookPr date1904="1" />`), exactement comme un fichier Mac le porte, et un classeur identique sans le drapeau sert de témoin pour vérifier que le signal n'est pas permanent.

## 21. Le rapport ne recopie aucun chemin absolu

Un fichier déposé hors du dépôt (dossier temporaire, dossier de travail) faisait écrire dans le rapport son chemin complet : `C:\Users\PC\AppData\Local\Temp\…`. C'est le nom d'utilisateur et l'arborescence de la machine dans un document destiné à être relu, transmis ou collé dans un ticket.

**Options**

| Option | Conséquence |
|---|---|
| Garder le chemin absolu | Le rapport est exact, mais il décrit la machine et ne peut plus être partagé tel quel. |
| N'afficher que le nom du fichier | Rien de la machine ne sort ; deux fichiers homonymes venus de dossiers différents deviennent indiscernables. |
| Chemin relatif au dépôt, sinon au dossier analysé, sinon nom | Rien de la machine ne sort, et le fichier reste situé par rapport à ce qui a été demandé. |

**Décision** : troisième option, dans cet ordre de préférence. Le dossier analysé étant celui que la personne a nommé elle-même, un chemin relatif à lui reste vérifiable sans rien révéler de plus. Aucun chemin absolu n'est écrit dans le rapport, y compris pour un dossier hors dépôt.

**Conséquence** : la ligne d'en-tête de section peut afficher le seul nom du fichier quand il est à la racine du dossier analysé ; c'est redondant avec le titre, pas faux. Le test fabrique un dossier temporaire hors dépôt et vérifie qu'aucun chemin absolu, aucune lettre de lecteur et aucune racine personnelle n'apparaissent dans le rapport, tout en gardant le fichier identifiable.

## 22. Les lignes et colonnes masquées sont signalées, pas retirées

Masquer une ligne ou une colonne dans Excel ne supprime rien : la valeur reste dans le fichier, elle n'est simplement plus affichée. Un classeur peut donc contenir des montants ou des dates qu'aucun lecteur ne voit, sans la moindre erreur.

**Options**

| Option | Conséquence |
|---|---|
| Les exclure de l'analyse | Le rapport décrirait un tableau qui n'est pas celui du fichier : des valeurs réelles disparaîtraient, ce qui est exactement le piège à montrer. |
| Les inclure sans rien dire | Les chiffres du rapport resteraient justes, mais personne ne saurait qu'ils viennent en partie de lignes invisibles. |
| Les inclure et signaler | Le contenu analysé est celui du fichier, et l'écart entre le fichier et ce qu'un lecteur voit est écrit. |

**Décision** : troisième option. `openpyxl` lit les valeurs des lignes et colonnes masquées ; elles restent donc dans les lignes retenues, les types et la complétude. Une alerte par feuille nomme les lignes et les colonnes concernées (tronquées au-delà de dix, sans dissimuler la suite) et dit en clair que ces valeurs sont dans le fichier et restent comptées, mais n'apparaissent pas à l'écran.

**Conséquence assumée** : un classeur dont les lignes masquées sont vides produira quand même l'alerte, puisqu'Excel ne masque pas des lignes vides par hasard. Un CSV n'a pas de masquage : aucune alerte ne peut y apparaître, ce qui est exact et non un oubli.

**Tableau de synthèse** : la colonne « Masquées » de la vue d'ensemble ne comptait que les feuilles ; elle pouvait donc afficher 0 alors qu'une feuille cachait des lignes ou des colonnes — un chiffre juste sous un libellé faux. Elle est remplacée par deux colonnes explicites : « Feuilles masquées » (nombre de feuilles) et « Lignes/colonnes masquées » (détail, ou « — » quand il n'y en a pas). Le test le vérifie sur trois classeurs : contenu masqué sans feuille masquée (0 feuille ; 1 ligne et 1 colonne), feuille masquée sans contenu masqué (1 feuille ; —), et aucun masquage (0 ; —).

**Test** : un classeur fabriqué masque la ligne 4 (qui porte 999) et la colonne C ; le rapport doit nommer la ligne 4 et la colonne C, dire que le contenu reste compté, et confirmer que la ligne est bien dans les lignes retenues. Un classeur témoin, identique sans masquage, ne doit rien déclencher.

## 23. La suite de tests tourne dans GitHub Actions à chaque push

Les 36 tests ne tournaient que sur une machine Windows, avec un Python 3.15 local : une régression pouvait être poussée sans que personne ne la voie avant de tirer le dépôt.

**Décision** : `.github/workflows/tests.yml` lance `python -m unittest discover -s tests -v` à chaque push, sur toutes les branches, sur `ubuntu-latest` avec Python 3.13, après `pip install -r requirements.txt`.

**Raisons**

- Python 3.13 plutôt que le 3.15 local : 3.13 est disponible sur `setup-python` et couvre toute la syntaxe employée ; le but est de détecter une régression, pas de reproduire à l'identique la machine de développement.
- `on: push` seulement, sans `pull_request` : c'est la demande. Ajouter les pull requests plus tard est une ligne.
- Aucun secret, aucune donnée réelle : le kit du corpus est versionné, les autres classeurs sont fabriqués par les tests eux-mêmes. La CI ne peut donc pas échouer faute de fichiers.
- `permissions: contents: read` : la CI lit le dépôt et n'écrit rien.
- `cache: pip` met en cache les téléchargements de paquets, pas un environnement virtuel (il n'existe pas sur le runner).
- `timeout-minutes: 10` : la suite dure environ 26 s ; au-delà de dix minutes, c'est un blocage, pas une lenteur.

**Limites assumées** : la CI ne construit pas le frontend Next (aucun test ne le couvre), ne lit pas les `.xls` (format non supporté), et ne remplace pas un passage sur Windows — les chemins, encodages et fins de ligne Windows restent vérifiés localement. Aucun `gh` n'étant installé sur la machine, le premier résultat devra être lu dans l'onglet Actions du dépôt.

## 24. Aucune ligne de code de la phase 1 avant la clôture de la phase 0

Au 2026-12-08, `scripts/etat_phase0.py` sort en code 1 avec trois blocages : aucun fichier réel déposé (0 sur 5), les trois gabarits de vérité terrain encore vides, aucune vérité terrain portant sur un fichier réel.

**Décision** : on n'écrit pas la phase 1 tant que ces trois blocages tiennent. T1.1 (détection de zone et de ligne d'en-tête) sera mesurée contre la vérité terrain, pas réglée à l'intuition ; T1.2 et T1.3, qui n'en dépendent pas, attendent aussi, pour ne pas figer un profil de colonne ni un schéma de contrat avant d'avoir vu de vrais classeurs.

**Raisons**

- La règle « l'application n'invente rien » s'applique aussi au développement : un seuil de détection choisi sans référence humaine est une invention, même s'il passe les tests qu'on a écrits pour lui.
- Les gabarits de vérité terrain doivent être remplis à la main, avant de lire la fiche du piège. Les remplir depuis la sortie de l'inventaire rendrait la mesure circulaire, donc sans valeur.
- Un profil de colonne conçu sans fichier réel risque de ne pas couvrir les cas qui existent vraiment (nombres en texte, unités collées, colonnes vides au milieu).

**Conséquence** : la reprise se fait par `python scripts/etat_phase0.py` (doit sortir en code 0), puis T1.1 mesurée sur au moins une vérité terrain de fichier réel.

## 25. Un fichier de verrou d'Excel n'est pas un classeur

Excel crée `~$nom.xlsx` à côté de chaque classeur ouvert. Ce fichier porte l'extension d'un classeur, mais Windows le refuse à la lecture tant qu'Excel le tient : la suite de tests tombait en `PermissionError`, l'inventaire l'aurait pris pour un fichier de données, et le contrôle d'état annonçait « kit : 11 classeur(s) sur 10 ».

**Décision** : tout fichier dont le nom commence par `~$` est ignoré par la découverte des fichiers de `scripts/inventaire.py`, par `scripts/etat_phase0.py` et par la comparaison d'empreintes du kit dans `tests/test_phase0.py`. Il n'est ni analysé ni signalé : ce n'est pas une donnée, c'est un détail d'affichage d'Excel.

**Raisons**

- Sa lecture échoue par construction : le traiter comme une donnée rendrait la suite dépendante d'Excel ouvert ou fermé.
- Le signaler comme « fichier ignoré » serait du bruit : l'utilisateur n'a rien déposé, il a seulement ouvert un classeur.

**Limite assumée** : un vrai fichier de données nommé `~$…` serait ignoré. Le motif appartient à Excel et ce cas ne s'est pas présenté ; s'il arrive, l'ignorance sera visible dans le compte des fichiers.

**Test** : `TestVerrouExcelIgnore` fabrique un classeur et un faux verrou `~$ouvert.xlsx` dans un dossier temporaire ; l'inventaire sort en code 0 sans nommer le verrou, et les empreintes ne le contiennent pas.

## 26. Un fichier déposé que rien ne sait lire est nommé, jamais compté

Le dépôt contenait `SALARIES POUR TCD-.xls`, un vrai fichier 97-2003 (signature OLE2 `d0 cf 11 e0 a1 b1 1a e1`, pas un `.xlsx` renommé). L'inventaire l'écartait proprement (« ignoré : … format 97-2003 »), mais le contrôle d'état ne le mentionnait pas : la boucle prévue parcourait les classeurs déjà filtrés sur les extensions lues, donc ne pouvait jamais tomber sur un `.xls`. L'utilisateur qui a déposé cinq fichiers lisait « 4 fichier(s) réel(s) » sans explication.

**Décision** : `scripts/etat_phase0.py` nomme, sous le compte des fichiers réels, chaque fichier déposé dont l'extension est connue mais non lue, avec la raison. Ces fichiers n'entrent dans aucun compteur et ne bloquent rien de plus : le seuil reste à cinq classeurs lisibles.

**Raisons** : un fichier ignoré en silence ressemble à un oubli de l'utilisateur ou à un comptage faux, et la règle « le doute se voit » demande de le nommer. La distinction compte : un `.xls` est un fichier voulu, un verrou `~$…` (§25) est un détail d'Excel et reste tu.

**Limite assumée** : lire réellement le 97-2003 demande une dépendance (`python-calamine` ou `xlrd`), non approuvée à ce jour. En attendant, réenregistrer le classeur en `.xlsx` depuis Excel suffit à le faire compter.

**Test** : `TestFichierNonLuSignale` place un `vieux.xls` et un `recent.xlsx` dans un dossier temporaire ; le premier est rendu par `fichiers_non_lus()` et absent de `classeurs()`, le second l'inverse.

## 27. Les colonnes de `VentesAgence.xlsx` se lisent en A→F, et la mesure du classeur fait foi

Le gabarit de vérité terrain `tests/verite-terrain/VentesAgence.json`, rempli à la main, plaçait les six colonnes en B à G (CODE FACTURE en B, MONTANT en G). La lecture directe du classeur les place en A à F, la colonne G étant vide et sans intitulé.

**Preuves, deux lectures indépendantes** : par `openpyxl`, `A1 = 'CODE FACTURE'`, `B1 = 'DATE FACTURE'`, …, `F1 = 'MONTANT'`, `G1 = None`, et les colonnes A à F portent chacune 48 cellules remplies contre 0 pour G ; dans le XML du fichier écrit par Excel, `<c r="A1" s="4" t="s"><v>0</v></c>` renvoie à la chaîne `CODE FACTURE`, `<c r="G1" s="5"/>` est une cellule vide qui n'a qu'un style. La zone déclarée `A1:G51` vient de ces cellules G vides stylées en G1 et G49 à G51, pas d'une donnée.

**Décision** : la lecture A→F est retenue, confirmée par l'utilisateur le 08/12/2026 ; les six lettres du gabarit sont corrigées, ses intitulés, types et lignes n'ont pas changé. En cas de désaccord entre un gabarit rempli à la main et la mesure du classeur, **c'est la mesure qui fait foi**, mais l'écart est écrit (dans la fiche du fichier) et tranché par l'utilisateur — jamais corrigé en silence.

**Raisons** : le décalage était uniforme (chaque lettre valait la vraie + 1), signature d'un comptage démarrant à 2 et non d'une lecture différente ; les attributs `r=` du XML sont écrits par Excel lui-même, ils ne dépendent d'aucune bibliothèque. Laisser l'écart visible a permis de le constater sans deviner : une correction silencieuse aurait produit un gabarit juste sans qu'on sache pourquoi il ne l'était plus.

**Conséquence** : toute comparaison automatique des colonnes d'un fichier réel compare désormais des lettres justes. Le même contrôle devra être refait pour chaque nouveau gabarit rempli à la main.

## 28. La mesure va du gabarit vers l'inventaire, jamais l'inverse ; le script de comparaison montre, il ne tranche pas

Le 08/12/2026, `scripts/comparer_verite_terrain.py` a été écrit pour mesurer la détection sans attendre la phase 1 : d'un côté un gabarit de vérité terrain rempli à la main, de l'autre le rapport Markdown de `scripts/inventaire.py`.

**Décision** : un gabarit se remplit **à la main, classeur ouvert, avant de lancer l'inventaire** (et avant de lire la fiche du piège). Ensuite seulement, `comparer_verite_terrain.py` relit les deux et affiche les écarts. Le script ne corrige rien, ne choisit pas la bonne valeur et ne modifie aucun fichier : il écrit les deux versions et c'est l'utilisateur qui juge (suite du §27, où l'écart est écrit mais tranché par l'utilisateur).

**Le sens de la flèche compte** : le rapport d'inventaire sert à *vérifier* le gabarit, jamais à le *remplir*. Un gabarit recopié depuis le rapport mesure la cohérence du script avec lui-même, pas sa justesse — le chiffre serait bon par construction. Le script le signale d'ailleurs : si le gabarit a été modifié après la génération du rapport, il affiche un avertissement « la mesure serait circulaire » et demande de relancer l'inventaire si le classeur a changé.

**Ce que le script affiche** : cinq niveaux, aucun verdict global — `=` identique, `·` information vraie mais hors mesure (ligne vide au-delà de la zone, colonne vide), `≠` écart (les deux sources se contredisent), `?` à examiner (l'une signale ce que l'autre ne mentionne pas), `…` non mesurable (le point existe dans le gabarit, le rapport ne le publie pas). Code de sortie : 0 tout est identique, 1 au moins un écart, 2 incomplet sans écart.

**Raisons**

- Une mesure circulaire ne mesure rien : elle garantit seulement que deux morceaux du même raisonnement se ressemblent.
- Un script qui trancherait les désaccords prendrait la place de la vérité terrain ; il deviendrait la référence, et la référence ne serait plus humaine.
- Les absences ne sont pas des erreurs : la ligne d'en-tête à deux niveaux, le format d'affichage (pourcentage contre décimal) ou les champs `redige_par` / `redige_le` ne sont pas publiés par le rapport. Les compter comme écarts inventerait un désaccord. Ils sont annoncés « non mesurable » et n'entrent dans aucun total.
- Le script relit le rapport **tel qu'il est écrit** : si `inventaire.py` change la forme de son rapport, la lecture le dit au lieu de deviner. Un rapport absent arrête la comparaison en code 2 avec la commande exacte pour le générer.

**Limites assumées** : les tests de `tests/test_comparer_verite_terrain.py` couvrent l'accord, un écart réel, un point non mesurable, un gabarit encore vide, un rapport absent et l'avertissement de mesure circulaire — mais pas la justesse du rapport lui-même (c'est `tests/test_phase0.py`) ; il ne lit pas le classeur lui-même (il compare deux textes, il ne peut donc pas arbitrer une lecture) ; la liste des lignes écartées est parfois tronquée dans le rapport, auquel cas la comparaison ligne à ligne est annoncée « non mesurable » plutôt que faussée.

**Conséquence** : la vérification se fait par ces commandes, et un écart constaté se règle dans le gabarit ou dans le code de l'inventaire, jamais dans la sortie du script.

```
.venv/Scripts/python scripts/inventaire.py --dossier corpus/phase-0/kit-de-depart --sortie rapports/inventaire-kit.md
.venv/Scripts/python scripts/comparer_verite_terrain.py --rapport rapports/inventaire-kit.md
```

## 29. T1.1 : un détecteur de production, séparé de l'inventaire, mesuré avant d'être cru

La décision 9 dit que `scripts/inventaire.py` est un diagnostic, pas un détecteur. Ce même script contient pourtant déjà une heuristique de ligne d'en-tête. T1.1 demande « l'algorithme de détection de zone et de ligne d'en-tête, mesuré immédiatement contre la vérité terrain ». Faut-il brancher le produit sur l'heuristique de l'inventaire, ou écrire un détecteur distinct ?

**Options**

| Option | Conséquence |
|---|---|
| Le produit importe l'heuristique de l'inventaire | Un seul code à maintenir. Mais le produit dépend d'un script d'outillage, l'inventaire change pour des raisons de rapport, et la comparaison « produit contre inventaire » devient une comparaison de l'inventaire avec lui-même : elle ne prouve rien. |
| Aucun détecteur avant les 15 fichiers réels (décision 16) | Strict, mais T1.1 resterait fermée alors que 5 fichiers et 3 gabarits remplis permettent déjà de mesurer. |
| Un module de production distinct, mesuré contre la vérité terrain **et** contre l'inventaire | Deux implémentations indépendantes se contrôlent l'une l'autre sur les mêmes fichiers ; le désaccord est visible au lieu d'être partagé. Coût : deux heuristiques à faire évoluer. |

**Décision** : `backend/app/detection.py` est le détecteur du produit. L'inventaire garde son heuristique de diagnostic. `scripts/mesurer_detection.py` met les trois sources côte à côte (détecteur, vérité terrain, inventaire) et affiche les niveaux `=`, `≠`, `…`, `·` avec les codes 0 / 1 / 2, sur le même principe que la décision 28. Le détecteur ne lit ni fiche, ni manifeste, ni nom de fichier ; il ne corrige rien ; il écrit dans `alertes` tout ce qui gêne (en-tête décalé, deux niveaux, lignes vides, lignes de total, bord de zone sans valeur).

**Raisons**

- Un détecteur est un chemin de données : il rend une zone et une ligne, et tout le reste du parcours en dépend. Il doit vivre dans le produit, pas dans un outil de rapport.
- La mesure la plus utile n'est pas « le produit a raison », c'est « deux lectures indépendantes du même fichier donnent-elles la même réponse ». Un désaccord pointe un cas douteux, et ce cas mérite d'être regardé, pas moyenné.
- La vérité terrain reste humaine : un gabarit se remplit classeur ouvert, avant de voir la sortie du détecteur (décision 28). Le script ne remplit et ne corrige aucun gabarit.

**Conséquences assumées**

- Deux heuristiques coexistent. Elles partagent les mêmes seuils par convention (texte majoritaire, unicité, données en dessous, bascule de type, non-répétition), mais pas le même code : une correction dans l'une ne se propage pas dans l'autre. La divergence apparaîtra dans la mesure, ce qui est le but.
- La zone « utile » n'est pas la zone déclarée par Excel. Le détecteur ignore une cellule vidée mais encore stylée (`A1:G51` contre `A1:F48` sur `VentesAgence.xlsx`) et l'écrit en alerte. C'est un choix : une cellule sans valeur n'est pas une donnée.
- Les formules sans valeur calculée arrivent comme des cellules sans valeur : le détecteur ne les distingue pas encore. C'est laissé à une tâche à part (décision 34), et c'est écrit dans le module.
- Avec 5 fichiers réels et un seul gabarit réel rempli, la mesure sort en code 2 (« incomplète, aucun écart »). Une détection juste sur 5 fichiers ne prouve rien (décision 16) : le code 2 doit rester visible tant que les gabarits réels ne sont pas remplis.

**Vérifier**

```
.venv/Scripts/python scripts/mesurer_detection.py; echo "CODE=$?"
.venv/Scripts/python scripts/mesurer_detection.py --kit; echo "CODE=$?"
.venv/Scripts/python -m unittest discover -s tests -p "test_detection.py" -v
```

**Limites** : 19 tests unitaires couvrent l'en-tête en ligne 1 ou 2, un titre et un commentaire au-dessus, un en-tête à deux niveaux, un tableau de nombres sans en-tête, une zone déclarée plus large que la zone utile, une feuille vide, une ligne de total, une ligne vide au milieu, les colonnes vides et les colonnes sans intitulé (T1.5) et l'indépendance au nom de fichier. Ils ne prouvent pas la justesse sur de vrais classeurs : c'est le rôle de la mesure ci-dessus.

## 30. Le profil d'une colonne interprète pour classer, ne convertit rien, et nomme ses absences

T1.2 demande le profil d'une colonne : type, complétude, cardinalité, valeurs fautives. La demande ne dit pas ce qu'il faut faire d'un nombre écrit en texte (`1 234,56`), d'une absence écrite (`n/a`, `-`), d'un montant avec unité (`12 k€`) ni d'une valeur répétée. Trois attitudes étaient possibles.

**Options**

| Option | Conséquence |
|---|---|
| Convertir les textes en nombres, remplacer les absences par des vides | Le profil serait propre, mais deux valeurs du fichier auraient changé sans trace : c'est exactement ce que la règle « aucune correction silencieuse » interdit. |
| Refuser toute colonne qui contient un cas douteux | Aucune donnée inventée, mais une colonne sur trois deviendrait inutilisable à cause d'une seule cellule. |
| Interpréter pour classer, afficher la valeur brute, nommer les fautes | Le type reste juste, chaque cellule douteuse est visible avec sa ligne et sa raison, et rien n'est modifié. |

**Décision** : `backend/app/profilage.py` applique la troisième attitude.

- Le **type** est choisi par majorité des valeurs *interprétées* : 60 % de nombres → colonne numérique ; 60 % de dates → colonne de dates ; sinon `mixte`, et les types sont écrits.
- Un mélange d'entiers et de décimaux reste une **colonne numérique** (`décimal`), pas une anomalie.
- Un **nombre écrit en texte** ou une **date écrite en texte** est une faute de forme : la valeur se lit, elle est listée avec sa raison, elle n'est pas convertie.
- Une **absence écrite** (`-`, `n/a`, `n/d`, `non renseigné`, `inconnu`) n'est ni vide ni fautive : elle est comptée comme remplie (la cellule n'est pas vide) et nommée à part. La complétude ne la masque pas.
- Un montant avec unité (`12 k€`) reste **non numérique** : le lire comme 12 000 demanderait une multiplication que la cellule n'écrit pas.
- Une **répétition exacte** n'est pas un doublon : `SALARIES` compte 20 salaires distincts pour 28 personnes, et trois personnes peuvent partager le même salaire. Seules les variantes de casse, d'accents ou d'espaces sont signalées, et seulement comme point à examiner.
- Les **dates ambiguës** (jour et mois tous deux ≤ 12) sont signalées, jamais tranchées.
- L'affichage d'un décimal garde **toutes** ses décimales : `1859.1157652102197` ne doit pas s'afficher `1859.12`.

**Raisons** : un profil sert à décider quoi importer. S'il cache les cas douteux, l'utilisateur valide une colonne qu'il n'a pas vue ; s'il les refuse, il ne peut plus rien valider. Interpréter pour classer donne un type utile, et la valeur brute reste la seule chose affichée.

**Conséquences assumées**

- Le seuil de 60 % est une convention. Une colonne à 55 % de nombres sort en `mixte`, et ses valeurs deviennent toutes des points à examiner : c'est bruyant, mais ce bruit est vrai.
- Les unités de montant ne sont pas reconnues. `12 k€`, `1 234 €` et `15 %` sont traités comme du texte : le symbole est retiré pour lire la valeur, mais aucune multiplication ni division n'est faite. Une règle d'unité devra être décidée avant l'import (phase 1, écran E3).
- Le profil porte sur une colonne déjà extraite : le choix de la zone et de la ligne d'en-tête reste T1.1. Aucune colonne n'est découpée ni renommée ici.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_profilage.py" -v
```

**Limites** : 23 tests unitaires couvrent la lecture des nombres et des dates écrits en texte, les types entier, décimal, date, texte, booléen, mixte et vide, la complétude, la cardinalité, la valeur fréquente, les fautes de forme, les absences écrites, les dates ambiguës, les variantes de casse et la répétition légitime. Aucun test ne lit un vrai classeur : la colonne `SALAIRE ACTUEL` de `SALARIES POUR TCD-.xlsx` a été profilée à la main pendant la session (décimal, 28 valeurs sur 29 lignes, cardinalité 20, valeur fréquente `1859.1157652102197` trois fois), sans que ce résultat soit figé dans un test, car le classeur n'est pas versionné.

## 31. La lecture d'une valeur n'existe qu'une fois, dans `backend/app/lecture.py`

T1.1 et T1.2 ont chacun écrit leurs quatre fonctions de lecture (`sans_accents`, `texte`, `est_vide`, `normaliser`). Les copies ont déjà divergé : `detection.py` affichait un décimal avec `:g` (six chiffres, `1859.12`), `profilage.py` avec `repr` (tous les chiffres, `1859.1157652102197`). Deux copies, c'est deux occasions de se contredire sur la même cellule.

**Options**

| Option | Conséquence |
|---|---|
| Laisser les deux copies | Aucun nouveau fichier, mais la divergence continue et rien ne la signale : le prochain changement touchera une copie sur deux. |
| `profilage.py` importe `detection.py` | Une seule version, mais le profilage dépend alors d'`openpyxl` et de tout le détecteur pour lire une chaîne. |
| Un module commun de lecture | Une version unique, sans dépendance nouvelle, importée par les deux modules. Coût : un fichier de plus et deux lignes d'import. |

**Décision** : les quatre fonctions vivent dans `backend/app/lecture.py`. `detection.py` et `profilage.py` les importent (`from backend.app.lecture import est_vide, normaliser, texte`). La forme affichable est celle du profilage, `repr` : elle montre toutes les décimales de la cellule. `detection.py` perd son affichage `:g` et gagne cette règle ; ses en-têtes sont des textes, donc aucun résultat mesuré ne change.

**Raisons**

- Une seule règle de lecture pour tout le produit : une valeur s'affiche pareil dans une alerte de détection et dans un profil de colonne.
- La règle « ne rien inventer » choisit `repr` : arrondir une valeur du fichier, même à l'affichage, cache une donnée.
- Le module ne fait que lire. Il ne classe pas, ne convertit pas, ne corrige pas : le classement reste dans `profilage.py` (`type_stockage`, `categorie`), le score d'en-tête reste dans `detection.py`.

**Conséquences assumées**

- `detection.py` perd `type_simple`, copie inutilisée venue de l'inventaire : plus personne ne l'appelait. Le type d'une valeur se lit désormais dans `profilage.py`, avec `type_stockage`.
- `scripts/inventaire.py` garde ses propres copies. C'est voulu : la décision 29 exige une lecture indépendante pour contrôler le détecteur. Partager le formateur ne changerait pas l'heuristique, mais rendrait la comparaison moins indépendante et ferait bouger le rapport à chaque retouche d'affichage.
- `tests/test_lecture.py` garde la règle avec deux tests : les deux modules emploient la fonction du module commun (`assertIs`), et aucune fonction qu'ils définissent n'a le corps compilé d'une fonction de lecture. La comparaison porte sur le code compilé (`co_code`), pas sur le texte du fichier : une copie renommée (`_lire`) est vue, et un simple changement de commentaire ou de mise en forme ne fait pas échouer le test. Vérifié en réintroduisant une copie renommée de `texte` dans `detection.py` : le test échoue avec `backend.app.detection._lire recopie lecture.texte`.
- Ce garde a une limite : il reconnaît un corps **identique**. Une copie retouchée (un test en plus, un arrondi) passe. Aucun test ne peut décider qu'un code « ressemble » à un autre ; c'est la relecture qui tranche, et la mesure de T1.1 qui montrerait l'écart.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests
```

## 32. Le contrat de dataset parle français, refuse les clés inconnues et ne s'écrase jamais

La spécification (§6.1) donne un exemple de contrat en anglais : `source.file`, `columns[].name`, `type: "category"`, `role: "measure"`, `confidence: "high"`, `warnings`, `excludedRows`, `createdAt`. Le profilage T1.2, lui, nomme ses types en français (`entier`, `décimal`, `date`, `texte`, `booléen`, `mixte`). Faut-il copier l'exemple mot pour mot, garder le vocabulaire français, ou accepter un objet libre ?

**Options**

| Option | Conséquence |
|---|---|
| Recopier l'exemple anglais | Fidèle au document, mais deux vocabulaires de types dans le produit : le profil dit `décimal`, le contrat dirait `decimal`, et une traduction de plus peut se tromper. |
| Vocabulaire français, schéma strict | Un seul vocabulaire du profil jusqu'au contrat. Le contrat s'écarte de la forme de l'exemple, et cet écart doit être écrit. |
| Objet JSON libre, validé au minimum | Souple, mais une clé mal orthographiée disparaîtrait en silence : le contrat dirait moins que ce qu'on croit. |

**Décision** : le contrat vit dans `backend/app/contrat.py`, en français, avec un schéma strict.

| Spécification §6.1 | Contrat |
|---|---|
| `version` | `version` (1) |
| `source.file` / `.sheet` / `.zone` | `source.fichier` / `.feuille` / `.zone` |
| `columns[].name` | `colonnes[].nom` (l'en-tête tel qu'il est écrit) |
| `columns[].label` | `colonnes[].intitule` |
| `columns[].type` (`category`, `date`, `decimal`) | `colonnes[].type` (`texte`, `date`, `décimal`, …) |
| `columns[].role` (`dimension`, `date`, `measure`) | `colonnes[].role` (`dimension`, `date`, `mesure`, `ignorée`) |
| `columns[].confidence` (`high`, `medium`, `low`) | `colonnes[].confiance` (`fiable`, `à vérifier`, `ambigu` — ceux de la détection) |
| `columns[].warnings` | `colonnes[].alertes` |
| `excludedRows` | `lignes_exclues` |
| `createdAt` | `cree_le` |

**Correction du 10/12/2026 — un seul vocabulaire de confiance.** Le contrat disait `haute`, `moyenne`, `basse` alors que la détection T1.1 dit `fiable`, `à vérifier`, `ambigu` : la même idée sous deux vocabulaires, donc une traduction à tenir à jour et une erreur de traduction invisible. Le contrat reprend désormais le tuple de `detection.py` (`CONFIANCE = (FIABLE, A_VERIFIER, AMBIGU)`), importé et non recopié ; un test vérifie que c'est le même objet (`assertIs`) et que chaque niveau est accepté. Aucune table de correspondance ne subsiste. Le rôle `ignoree` est corrigé en `ignorée`, avec l'accent, comme `décimal` et `booléen` : un rôle s'affiche à l'écran, et une faute d'orthographe dans un choix visible n'a aucune raison d'être.

Règles tenues :

- **Toute clé est vérifiée.** Une clé inconnue est refusée, pas ignorée. Une version différente de 1 est refusée aussi : un contrat d'une autre version peut vouloir dire autre chose.
- **Tous les problèmes sont listés** avec leur chemin (`colonnes[2].type`). Le premier ne cache pas les suivants.
- **Aucune confiance par défaut.** `confiance` est obligatoire : sans elle, le contrat est incomplet, il n'est pas « fiable » par hypothèse.
- `intitule` prend le texte de `nom` s'il n'est pas donné : c'est le même texte, donc rien d'inventé.
- Deux colonnes dont les **intitulés affichés** ne diffèrent que par la casse, les accents ou les espaces sont refusées : toute requête dessus serait ambiguë. L'unicité portait sur le nom d'origine ; la décision 38 l'a déplacée sur l'intitulé affiché, le seul que l'utilisateur peut renommer.
- `source.fichier` est un **nom**, pas un chemin. Un chemin est refusé, pour qu'aucun chemin de la machine n'entre dans un contrat (décision 21).
- `cree_le` est une date UTC terminée par `Z` : sans fuseau, l'heure ne veut rien dire.
- La sauvegarde **valide d'abord**, **n'écrase jamais** (`EnregistrementRefuse`) et écrit par fichier temporaire puis renommage. Un demi-fichier ne peut pas passer pour un contrat.
- Le **nom du fichier vient du contrat** (`ventes-2025-20261207101200.json`), pas de l'horloge : deux sauvegardes du même contrat visent le même fichier, et la seconde est refusée.
- Le dossier par défaut est `contrats/` à la racine, déplaçable par `DASHBOARD_CONTRATS_DIR`, et ignoré par Git : un contrat décrit un fichier local et une validation locale.

**Raisons** : le contrat est la source de vérité de tout le parcours. S'il parle deux langues de types, une erreur de traduction devient invisible ; s'il accepte des clés inconnues, il promet des champs que personne ne lit. Un refus explicite coûte une correction ; un champ ignoré coûte un dashboard faux.

**Conséquences assumées**

- L'exemple de la spécification n'est pas relu tel quel : un contrat écrit à la main en anglais est refusé. La correspondance est dans le tableau ci-dessus.
- `category` n'existe pas comme type : une catégorie est un `texte` avec le rôle `dimension`. Si un vrai besoin de type « catégorie » apparaît (E3, T1.8), il faudra une décision et une version 2.
- Les rôles sont limités à `dimension`, `mesure`, `date` et `ignorée`. Un rôle « identifiant » ou « pourcentage » n'existe pas encore : il sera ajouté avec un usage réel, pas avant.
- Le versionnement de l'historique (plusieurs contrats pour un même fichier, retour arrière) est la tâche T1.11, pas celle-ci.
- Aucun lien n'est encore fait avec un classeur : le contrat est construit à partir de données déjà lues (profilage T1.2). Le chaînon complet import → détection → profilage → contrat est la tâche T1.13.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_contrat.py" -v
```

**Limites** : 24 tests couvrent la forme du contrat, chaque refus du schéma, l'absence de confiance par défaut, la liste complète des problèmes, l'aller-retour sauvegarde/relecture, le refus d'écrasement, l'absence de fichier temporaire après écriture, et des messages d'erreur qui ne citent pas le chemin du fichier. Aucun test ne lit un classeur.

## 33. L'import refuse un fichier par un motif nommé, avec une limite de 50 Mo

La spécification (F1, écran E1) demande d'afficher « nom du fichier, taille, liste des feuilles détectées, nombre de lignes et de colonnes par feuille », et de refuser un fichier « protégé par mot de passe ou corrompu » par un message explicite. Elle ne dit ni la taille maximale, ni les formats lus, ni comment distinguer un fichier protégé d'un fichier corrompu.

**Options**

| Option | Conséquence |
|---|---|
| Une limite et une liste de formats choisies au hasard | Le comportement existe, mais personne ne sait d'où vient le chiffre, et le premier classeur réel trop gros est refusé sans recours. |
| Aucune limite de taille | Aucun refus arbitraire, mais un fichier de 2 Go bloque l'écran sans explication. |
| Limite écrite, réglable, et formats nommés | Le refus est prévisible et l'utilisateur peut relever la limite. Coût : une variable d'environnement de plus. |

**Décision** : l'import vit dans `backend/app/importation.py`, avec `lister_feuilles` et l'erreur `FichierRefuse` (un `code` stable et une phrase).

| Code | Cas | Ce que la phrase dit |
|---|---|---|
| `absent` | fichier introuvable, ou nom qui désigne un dossier | le fichier manque |
| `verrou` | `~$budget.xlsx` | fichier de verrou d'Excel, aucune donnée |
| `format` | extension hors `.xlsx` et `.xlsm`, ou contenu 97-2003 | les formats lus, ou la copie `.xlsx` à faire |
| `taille` | au-delà de la limite | la taille du fichier et la limite |
| `protege` | conteneur OLE2 avec `EncryptionInfo` ou `EncryptedPackage` | le classeur demande un mot de passe |
| `corrompu` | ni zip lisible, ni classeur reconnu | le fichier est illisible |
| `illisible` | droits d'accès refusés | la lecture est impossible |

- La limite est **50 Mo**, réglable par `DASHBOARD_TAILLE_MAX_MO`, lue dans `config.py`. Une limite passée en argument sert aux tests : aucun test n'écrit 50 Mo.
- **Protégé et corrompu se distinguent par les octets, pas par le message d'openpyxl** : un classeur chiffré est un conteneur OLE2 qui porte les flux `EncryptionInfo` et `EncryptedPackage` ; un fichier tronqué ou étranger ne les porte pas. Aucun des deux n'est ouvert.
- `lister_feuilles` **ne choisit pas de feuille et ne cherche pas d'en-tête** : critère A2, l'analyse commence après le choix de l'utilisateur. La détection T1.1 est appelée ensuite, sur la feuille choisie.
- Les nombres de lignes et de colonnes comptent les **valeurs**, via `zone_utilisee` de `detection.py`, pas la zone déclarée par Excel. Une feuille vide sort à `0 × 0` avec une alerte ; une feuille masquée est listée avec son état et une alerte.
- Aucun chemin de la machine dans un message : seul le nom du fichier est cité (décision 21). Le dossier temporaire des tests n'apparaît dans aucune phrase.

**Raisons** : un fichier refusé sans motif oblige l'utilisateur à deviner, et un motif faux (« corrompu » pour un classeur protégé) l'envoie réparer un fichier qui n'a rien. Un code stable permet à l'écran E1 d'afficher le bon état sans lire la phrase. Une limite écrite et réglable évite un refus opaque.

**Conséquences assumées**

- `.csv` est refusé à l'import, alors que l'inventaire de la phase 0 le lit (décision 10). Un CSV n'a pas de feuilles : il faudra une tâche et une décision pour l'écran E1. En attendant, le refus est explicite.
- `.xls` reste non lu, comme dans l'inventaire : la phrase demande une copie `.xlsx`, elle ne convertit rien.
- Le test du fichier protégé écrit un **en-tête OLE2 factice** : il vérifie la reconnaissance des marques, pas le déchiffrement d'un vrai classeur. Un vrai fichier chiffré se comporte comme le test tant qu'il porte ces marques.
- Compter les lignes traverse toute la feuille : un classeur de 50 Mo proche de la limite peut prendre plusieurs secondes. Le critère A9 demande qu'aucun fichier ne provoque d'erreur non gérée, pas une vitesse ; la mesure sur un gros fichier viendra avec le corpus de 15.
- Le verrou `~$…` est refusé à l'import avec un message, alors que l'inventaire l'ignore en silence (décision 25). Ce n'est pas une contradiction : un balayage de dossier peut passer, un fichier déposé à la main mérite une réponse.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_importation.py" -v
```

**Limites** : 17 tests couvrent la liste des feuilles, la feuille vide, la feuille masquée, le classeur sans feuille visible, la taille annoncée, `.xlsm`, et chaque refus avec son code et sa phrase. Aucun test ne lit un vrai classeur protégé ; la mesure sur les cinq fichiers réels a été faite à la main pendant la session.

## 34. Les colonnes vides et les colonnes sans intitulé sont nommées, jamais retirées

T1.5 demande de détecter et de signaler les lignes vides, les lignes de totaux et les colonnes vides (spécification, « ce que l'application doit faire »). Les lignes vides et les totaux étaient nommés depuis T1.1 ; les colonnes ne l'étaient pas. Une colonne pose deux questions : celle qui ne porte aucune valeur, et celle qui porte des valeurs sans intitulé — c'est le cas de la colonne `G` du fichier `01` du kit. La décision 19 ajoute un troisième cas : une formule sans valeur calculée n'est ni une valeur ni une cellule vide, et une ligne qui n'en contient qu'une ne doit pas être dite vide.

**Options**

| Option | Conséquence |
|---|---|
| Retirer ces colonnes de la zone utile | Le tableau paraîtrait plus propre, mais une colonne disparaîtrait sans que personne ne l'ait demandé : c'est une correction silencieuse. |
| Les laisser sans rien dire | Rien n'est perdu, mais une colonne vide au milieu fausse la lecture du tableau et personne ne le sait. |
| Les laisser et les nommer | Le tableau reste celui du fichier, et l'écart est écrit avec des lettres Excel. |

**Décision** : troisième option, dans `analyser_colonnes`.

- `vides` : colonnes sans une seule valeur dans toute la zone utile. La zone utile écarte déjà les bords vides, donc une colonne vide ne peut être qu'à l'intérieur.
- `sans_intitule` : colonnes qui portent des valeurs mais aucun intitulé sur les niveaux de l'en-tête. L'intitulé se cherche sur tous les niveaux, parce qu'une fusion peut le placer au-dessus.
- Les deux listes donnent des **lettres Excel** (`get_column_letter` avec le décalage de la zone), jamais des indices de sous-grille.
- Une alerte par cas, avec les douze premières lettres et `…` au-delà : une liste coupée sans le dire ferait croire à une colonne de moins.
- Aucune colonne n'est retirée : le critère A2 veut que l'utilisateur choisisse.

**Conséquences assumées**

- Sur le fichier `01` du kit, l'alerte dit `colonne(s) remplie(s) sans intitulé : A, G`. `G` est le piège documenté. `A` porte le libellé de la ligne `TOTAL` et n'a pas d'intitulé : c'est vrai, et la fiche demande de proposer ces colonnes, pas de les écarter.
- Sur les 5 classeurs réels, aucune alerte de colonne n'apparaît : les colonnes sans valeur (`G` de VentesAgence, `K` à `S` de SALARIES) sont aux bords, donc hors de la zone utile. Leur cas est déjà dit par l'alerte « zone déclarée par Excel plus large ». La mesure ne change pas : 24 concordances, 0 écart, code 2 ; sur le kit, code 0.
- Une formule sans valeur calculée (décision 19) n'est pas une valeur et n'est pas non plus une cellule vide. Son repérage demande une seconde lecture du classeur, sans `data_only` : `_formules` donne ses positions, et une ligne qui n'en contient qu'une n'est donc jamais « vide ». Elle est comptée dans les lignes retenues et nommée dans `lignes_formule`, avec son numéro dans l'alerte. Une colonne qui ne porte que des formules n'est pas « entièrement vide » non plus : la dire vide serait faux.
- Une formule seule **sous** la dernière valeur reste invisible : la zone utile s'arrête au dernier contenu, et rien ne doit être inventé au-delà. C'est une limite écrite et testée, pas un oubli.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_detection.py" -v
.venv/Scripts/python scripts/mesurer_detection.py --kit; echo "CODE=$?"
```

**Limites** : 22 tests dans `test_detection.py`, dont 8 pour T1.5 : colonne vide au milieu d'une zone qui commence en B, colonne remplie sans intitulé, tableau complet sans alerte de colonne, feuille vide sans colonne, deux sous-totaux plus un total général, une ligne de formule distincte d'une ligne vide, une colonne de formules qui n'est pas vide, et une formule seule au-delà de la zone qui n'ajoute rien. Ces tests ne prouvent pas la justesse sur de vrais classeurs : c'est le rôle de la mesure.

## 35. L'écran E2 choisit la feuille et corrige la zone, sans rien inventer

T1.6 demande l'écran E2 : la liste des feuilles, un aperçu du haut du tableau, la zone détectée surlignée, un encadré de confiance, et le réglage manuel de la ligne d'en-tête et de la plage. Le backend n'avait aucune route : `importation.lister_feuilles` et `detection.detecter_feuille` existaient, mais aucun chemin HTTP ne les exposait. L'écran E1 (dépôt du fichier) n'existe pas, et le plan ne le compte pas comme tâche : E2 n'avait donc aucun fichier à recevoir.

**Décision** : le fichier se choisit dans le dossier surveillé, `DASHBOARD_FICHIERS_DIR`. L'écran liste les classeurs par leur nom et leur taille, jamais par un chemin (décision 21). Aucun dépôt de fichier n'est ajouté : cela demanderait `python-multipart`, une dépendance nouvelle, et reviendrait à construire E1 sans l'avoir décidé.

- **Quatre routes de lecture, une de correction** : `GET /fichiers`, `GET /feuilles?fichier=…`, `GET /feuille?fichier=…&feuille=…`, `POST /zone`. Elles vivent dans `backend/app/ecran.py`, qui ne lit rien lui-même : il appelle `lister_feuilles` (T1.4) et `detecter_feuille` (T1.1). Un refus de fichier sort en HTTP 400 avec son code et sa phrase.
- **Un nom, pas un chemin** : un nom qui contient un dossier ou remonte l'arborescence (`../budget.xlsx`) est refusé en `absent`. Un écran ne choisit pas un fichier hors du dossier prévu.
- **La correction vit en Python** : cinq entiers — ligne d'en-tête, première et dernière ligne, première et dernière colonne — vérifiés par `valider_zone`. Chaque refus dit la limite réelle (« la dernière ligne (99) dépasse la dernière ligne de valeurs (57) »). Le navigateur n'a aucune règle.
- **Une zone corrigée n'est pas une détection** : le résultat porte `origine: "vous"`, `entete.score` vaut `None` et l'alerte « en-tête fixé par vous » s'affiche. L'écran écrit « zone définie par vous » et n'affiche aucun score : reprendre le score d'une autre zone serait un chiffre inventé. Le vocabulaire de confiance ne change pas (décision 32) ; la correction ne lui ajoute aucune valeur, elle annonce son origine.
- **La plage s'applique telle quelle** : `detecter_feuille` accepte `plage` et `entete_ligne`. La zone analysée va de la ligne d'en-tête à la dernière ligne demandée, et de la première à la dernière colonne. Une ligne vide à l'intérieur reste dite vide, une colonne sans valeur reste dite vide : rien n'est retiré en silence. L'alerte sur la zone déclarée par Excel ne se déclenche que pour une zone détectée : comparer une correction à la déclaration d'Excel n'aurait pas de sens.
- **L'aperçu ne fabrique rien** : au plus 12 lignes et 12 colonnes depuis le début de la zone appliquée, chaque cellule rendue par `lecture.texte` — toutes les décimales, aucun arrondi, une cellule vide reste vide.
- **Une seule lecture du classeur** : `lire_feuille` et `_lire_onglet` sont extraits de `detecter_classeur`, qui les utilise aussi. L'écran et la mesure lisent donc par le même chemin.
- **Les fiches ne sont pas des erreurs** : `lister_classeurs` nomme un `.xls` ou un `.csv` déposé (« format non lu »), parce que l'utilisateur croit l'avoir déposé pour quelque chose. Une fiche `.md` reste tue : six lignes de documentation noieraient les vraies alertes.

**Raisons** : la règle du projet est qu'aucun chiffre n'apparaît sans calcul et qu'aucun doute ne disparaît. Une zone corrigée à la main est un choix, pas une mesure : lui donner une confiance ou un score fabriquerait une autorité que personne n'a calculée. Et faire porter la validation par le serveur garde une seule règle, celle qui se teste.

**Conséquences assumées**

- **Pas de dépôt de fichier** : il faut poser le classeur dans le dossier surveillé avant d'ouvrir l'écran. C'est E1 qui changera cela, avec une décision et la dépendance qui va avec.
- **Pas de test de la page** : le projet n'a aucun outil de test pour React. La page est vérifiée par `next build` (TypeScript) et par une lecture à l'écran, pas par la suite `unittest`.
- **Un dossier lu à chaque appel** : `GET /fichiers` n'a pas de cache. Sur un dossier de quinze classeurs, c'est sans effet mesurable ; sur un dossier réseau lent, il faudra en reparler.
- **`POST` entre dans les méthodes autorisées** : la correction part du navigateur vers le serveur local, avec `NEXT_PUBLIC_DASHBOARD_API_URL` comme adresse. Les origines restent limitées à `127.0.0.1:3000` et `localhost:3000`.
- **Le bouton de poursuite n'existe pas** : l'étape suivante est l'écran E3 (T1.8). L'écran le dit au lieu d'afficher un bouton mort.
- Le fichier `frontend/next-env.d.ts` est réécrit par `next dev` et par `next build` : c'est un fichier engendré, il n'est pas commité dans ces changements.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_ecran.py" -v
cd frontend && bun run build

# serveur local, puis deux exemples réels
.venv/Scripts/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
curl -s "http://127.0.0.1:8000/feuille?fichier=PANNES.xlsx&feuille=Pannes"
curl -s -X POST http://127.0.0.1:8000/zone -H "content-type: application/json" -d '{"fichier":"PANNES.xlsx","feuille":"Pannes","entete_ligne":1,"premiere_ligne":2,"derniere_ligne":40,"premiere_colonne":1,"derniere_colonne":4}'
```

Contrôlé à l'écran, sur `http://127.0.0.1:3000/zone`, le 10/12/2026 : `PANNES.xlsx`, feuille `Pannes`, zone `A1:H57`, en-tête ligne 1, confiance `fiable`, score 0.94, 56 lignes retenues ; après correction `1 / 2 / 40 / 1 / 4`, zone `A1:D40`, « zone définie par vous », 39 lignes retenues, aucune trace de score ; une correction avec la dernière ligne 99 affiche « « PANNES.xlsx » : la dernière ligne (99) dépasse la dernière ligne de valeurs (57) » et laisse la zone précédente en place.

**Limites** : 15 tests dans `test_ecran.py` — liste sans chemin, format non lu nommé, fiche `.md` tue, dossier vide, feuilles listées, classeur illisible, nom hors dossier, détection avec aperçu, aperçu fidèle au classeur, aperçu borné, feuille absente, zone corrigée appliquée, en-tête sans score, sept corrections refusées avec leur limite, champ non entier refusé. Ces tests ne prouvent pas l'affichage : c'est la lecture à l'écran qui le fait.

## 36. Les dates : lire le numéro de série, poser la question, ne convertir qu'après la réponse

T1.7 demande trois choses : les dates, les numéros de série Excel, et une question explicite quand jour et mois sont indiscernables. Le fichier `03` du kit contient les trois numéros de série attendus (`46093`, `46096`, `46101`), stockés en nombres : le détecteur les lisait comme des nombres. `profilage.date_ecrite` signalait déjà l'ambiguïté jour/mois, mais personne ne pouvait y répondre.

**Décision** : le traitement vit dans `backend/app/dates.py`, sans écran pour l'instant. Deux routes le servent : `GET /dates?fichier=…&feuille=…&colonne=A` donne les faits et les questions, `POST /dates` applique les réponses. La question sera affichée par l'écran E3 (T1.8) : c'est sa place, une colonne à la fois.

- **Le point de départ vient du classeur.** `lire_feuille` rend `epoch`, lu par openpyxl dans le fichier : 1900 pour un classeur Windows, 1904 pour un classeur Mac. Rien n'est supposé (décision 20). La conversion est celle d'Excel, y compris son 29 février 1900 inexistant : le numéro 60 vaut le 28 février, et tout ce qui suit est décalé d'un jour.
- **Un nombre n'est proposé comme date que si la colonne porte déjà une date**, réelle ou écrite. Sinon, un montant de 46 093 deviendrait une date. Quand une colonne ne contient que des nombres, aucune question n'est posée et une alerte le dit.
- **L'ambiguïté se demande, elle ne se tranche pas.** La question jour/mois porte les deux lectures et leur date : `03/04/2026` donne `03/04/2026` en `jj/mm` et `04/03/2026` en `mm/jj`. Aucun défaut n'est écrit, donc aucune réponse ne part sans vous.
- **Rien n'est converti sans réponse.** Sans réponse, une date ambiguë et un numéro de série restent tels quels, et `restantes` porte la raison de chacun. Une date écrite non ambiguë est convertie, et la conversion est nommée dans `conversions` avec sa règle.
- **Aucun fichier n'est modifié.** Le résultat est une liste de conversions, que l'écran et le contrat de dataset garderont : c'est réversible parce que rien n'a été écrit.
- **Une réponse inconnue est refusée, pas ignorée.** `jour_mois` hors `jj/mm`/`mm/jj`, ou `series` qui n'est pas un booléen, donne un refus de code `reponse`. Sinon, une faute de frappe passerait pour « pas encore répondu » et la raison affichée serait fausse.
- **Une date écrite sans ambiguïté n'est pas attribuée à un ordre.** Sa conversion porte la règle « date écrite, sans ambiguïté », jamais « (jj/mm) » alors qu'aucune question n'a été posée.
- **Un seul analyseur de dates écrites.** `profilage.date_ecrite` reçoit `ordre` (`jj/mm` par défaut, `mm/jj` après réponse). Deux analyseurs donneraient deux lectures possibles du même texte.
- **Une seule lecture du classeur.** `ecran.lire_fichier` rend l'état, la grille et `epoch` ; `etat_feuille` en est maintenant l'enveloppe.

**Raisons** : la spécification demande une conversion explicite et une confirmation en cas d'ambiguïté ; la règle du projet interdit de choisir à votre place. Un 46 093 affiché tel quel est faux ; un 46 093 transformé sans le dire serait pire.

**Conséquences assumées**

- **Répondre `mm/jj` peut rendre une valeur illisible** : `31/12/2026` n'existe pas dans cet ordre. Elle est nommée dans `restantes`, jamais corrigée.
- **Une heure est perdue** : un numéro de série comme `46093.5` désigne un jour et une heure ; ce module ne garde que le jour, et l'alerte le dit. Les heures viendront si une tâche les demande.
- **Aucun écran en T1.7** : la question attend E3. En attendant, elle se pose par l'API.
- **Le classeur 1904 reste signalé, pas converti** par l'inventaire (décision 20) ; ici il est lu avec son point de départ, donc ses dates sont justes.
- **Un `.csv` n'est pas couvert** : il n'a pas de système de dates ni de feuille.

**Mesure sur le kit**

- `03-dates-en-texte.xlsx`, feuille `Factures`, colonne `A` : 24 lignes, 4 vraies dates, 17 dates écrites, 3 numéros de série, 0 valeur illisible. Avec `jj/mm` et « oui » aux séries : 20 conversions, 0 valeur restante. Les trois séries donnent 12/03/2026, 15/03/2026 et 20/03/2026, exactement ce qu'attend le manifeste du kit.
- `04-dates-ambigues.xlsx`, feuille `Relevés`, colonne `A` : 15 dates ambiguës, aucune série. La question montre les deux lectures ; avec `mm/jj`, 18 conversions et 0 valeur restante.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_dates.py" -v

.venv/Scripts/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
curl -s "http://127.0.0.1:8000/dates?fichier=03-dates-en-texte.xlsx&feuille=Factures&colonne=A"
curl -s -X POST http://127.0.0.1:8000/dates -H "content-type: application/json" -d '{"fichier":"03-dates-en-texte.xlsx","feuille":"Factures","colonne":"A","jour_mois":"jj/mm","series":true}'
```

**Limites** : 17 tests dans `test_dates.py` et 1 de plus dans `test_profilage.py` pour la lecture `mm/jj`. Le point de départ 1904 est testé par `lire_serie` seulement : aucun vrai classeur Mac n'a été essayé. La question n'a pas encore d'écran.

## 37. L'écran E3 valide les colonnes, pose la question des dates et construit le contrat

T1.8 demande l'écran E3 : un tableau des colonnes avec intitulé, type, rôle, complétude, badge de confiance et alertes, un aperçu des valeurs de la colonne choisie avec les valeurs non lisibles mises en évidence, la liste des lignes exclues et un bouton *Valider le tableau*. La décision 36 avait renvoyé la question jour/mois à cet écran. Deux choses manquaient : aucune route ne rendait un profil de colonne, et `contrat.py` (T1.3) n'était appelé par aucun écran.

**Options**

| Option | Conséquence |
|---|---|
| Une page qui profile elle-même dans le navigateur | Le profil existerait deux fois, en Python et en TypeScript, avec deux lectures possibles du même fichier. |
| Un écran qui affiche seulement, sans valider | La question des dates resterait sans réponse possible, et le bouton *Valider* serait mort. |
| Un module serveur qui profile, affiche et construit le contrat | Une seule règle, testée ; l'écran ne calcule rien. |

**Décision** : troisième option, dans `backend/app/validation.py`. Deux routes : `GET /colonnes?fichier=…&feuille=…` rend le tableau des colonnes, `POST /colonnes` construit le contrat de dataset avec les choix de l'écran. La page `frontend/app/colonnes/page.tsx` affiche et renvoie les choix ; elle n'a aucune règle de lecture.

- **Le profil décrit les lignes de données.** Les lignes que la détection écarte (vide, total, en-tête répété) ne sont pas profilées ; elles sont listées à part avec leur raison. Le profil d'une colonne ne dit donc pas « 38 valeurs manquantes » à cause de la ligne de total.
- **Proposer n'est pas décider.** Le rôle vient d'une table écrite, `ROLE_PAR_TYPE` : date → `date`, nombre → `mesure`, texte et booléen → `dimension`, colonne vide → `ignorée`. Le type vient du profilage (T1.2). L'écran change les deux.
- **La confiance vient de faits mesurés**, jamais du navigateur : `ambigu` quand une question de dates attend une réponse, `à vérifier` quand la colonne n'a pas d'intitulé, aucune valeur ou des valeurs fautives, `fiable` sinon. Le vocabulaire reste celui de la détection (décision 32).
- **Un intitulé ne s'invente pas.** Une colonne sans intitulé garde sa lettre comme nom et comme intitulé, avec l'alerte « colonne sans intitulé dans le fichier : nommée « A » ». L'utilisateur la renomme ; jusque-là, le contrat porte `A`, qui est une position, pas un nom inventé.
- **Renommer ne change pas l'origine.** Le contrat garde `nom` (l'intitulé du fichier) et reçoit l'intitulé choisi dans `intitule`. Deux colonnes au même intitulé affiché sont refusées par l'écran : deux libellés identiques rendraient toute requête ambiguë.
- **Un aperçu borné, avec la raison de chaque faute.** Vingt valeurs au plus par colonne, chacune avec le texte exact du fichier (`lecture.texte`) et la raison donnée par le profilage. `profiler_colonne` reçoit `limite` (fautes et absences écrites), et `dates.analyser_colonne` reçoit `numeros` : sans cela, la onzième valeur fautive perdait sa raison, et une ligne écartée au milieu décalait les numéros de ligne des exemples. L'accès à une cellule vient de `lecture.valeur`, une seule version pour les dates et pour l'écran.
- **La question des dates se pose ici**, une colonne à la fois, avec ses deux lectures (`03/04/2026` → `03/04/2026` en `jj/mm`, `04/03/2026` en `mm/jj`). La réponse part vers `POST /dates` (T1.7) et l'écran affiche les conversions et les valeurs laissées telles quelles.
- **Valider, c'est construire le contrat** avec `construire_contrat` (T1.3). Un refus n'est pas une panne : la route répond 200 avec `valide: false` et la liste complète des problèmes, que l'écran affiche. Aucun fichier n'est écrit.
- **La zone corrigée suit le parcours** : l'écran E2 passe ses cinq nombres à E3 par l'adresse (`entete_ligne`, `premiere_ligne`, `derniere_ligne`, `premiere_colonne`, `derniere_colonne`). Quatre nombres sur cinq sont refusés par le code `zone` : une plage à moitié décrite n'existe pas.

**Raisons** : la règle du projet est qu'aucun chiffre n'apparaît sans calcul et qu'aucun doute ne disparaît. Un profil calculé dans le navigateur serait une seconde vérité ; un type choisi sans trace serait une correction silencieuse, alors que le contrat garde le choix et l'alerte. Et le bouton *Valider* ne peut pas exister sans produire le contrat, qui est la source de vérité de la suite du parcours.

**Conséquences assumées**

- **La réponse aux dates n'est pas encore gardée** : elle s'applique à l'aperçu et rien n'est enregistré. Le badge reste `ambigu` après la réponse, et l'écran le dit. La persistance est la tâche T1.11.
- **Changer un type ne recalcule pas le profil** : la complétude, les fautes et les alertes restent celles du fichier. L'écran le dit ; le recalcul est la tâche T1.9.
- **Les lignes écartées ne sont pas réglables** : la liste est celle de la détection. Choisir soi-même les lignes est la tâche T1.12.
- **Un fichier à deux en-têtes identiques** était bloqué par le contrat : c'est tranché depuis, voir la décision 38. L'unicité porte maintenant sur l'intitulé affiché, donc renommer une colonne débloque la validation.
- **Un code numérique est proposé comme mesure** : `Catégorie` (1, 2, 3) de MASSE SALARIALE sort en `entier` / `mesure`. C'est une proposition, l'écran la change ; une règle des codes viendra si le corpus la demande.
- **Un en-tête à deux niveaux garde son niveau le plus bas** comme intitulé ; rien n'est concaténé. Aucun classeur réel du corpus n'a d'en-tête à deux niveaux.
- **Pas de test de la page** : le projet n'a aucun outil de test pour React. La page est vérifiée par `next build` (TypeScript) et par une lecture à l'écran.
- **`POST /colonnes` répond 200 sur un refus de contrat** : c'est un résultat attendu de la validation, pas une panne du serveur. Les vrais refus de fichier ou de zone restent en 400 avec leur code.

**Mesure sur les cinq classeurs réels** (12/12/2026, serveur local) : cinq tableaux lus, chacun validé sans changement.

| Classeur | Zone | Lignes | Colonnes | Alertes de colonne |
|---|---|---|---|---|
| PANNES | A1:H57 | 56 | 8 | `D COUT PIECES` : 38 valeurs manquantes, complétude 32 % |
| VentesAgence | A1:F48 | 47 | 6 | aucune |
| SALARIES POUR TCD- | A1:J29 | 28 | 10 | aucune |
| MASSE SALARIALE | A2:F17 | 15 | 6 | `A Nom` : 1 libellé en double après normalisation |
| MENAGER POUR TCD- | A1:F15 | 14 | 6 | aucune |

Sur le kit, la question des dates s'affiche comme prévu : `04-dates-ambigues.xlsx`, feuille `Relevés`, colonne `A` → 18 dates écrites, 15 ambiguës, deux boutons ; la réponse `mm/jj` donne 18 conversions (`03/04/2026` → `04/03/2026`). `03-dates-en-texte.xlsx` pose la question des numéros de série : 4 dates réelles, 17 écrites, 3 séries.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_validation.py" -v
cd frontend && NEXT_TELEMETRY_DISABLED=1 ./node_modules/.bin/next build

.venv/Scripts/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
curl -s "http://127.0.0.1:8000/colonnes?fichier=PANNES.xlsx&feuille=Pannes"
curl -s -X POST http://127.0.0.1:8000/colonnes -H "content-type: application/json" -d '{"fichier":"PANNES.xlsx","feuille":"Pannes"}'
```

Contrôlé à l'écran, sur `http://127.0.0.1:3000/colonnes?fichier=04-dates-ambigues.xlsx&feuille=Relevés` : le tableau des colonnes, le badge `ambigu`, les deux lectures et les conversions après la réponse `mm/jj`. Contrôlé sur `PANNES.xlsx` : huit colonnes `fiable`, l'alerte de `COUT PIECES`, et le contrat affiché après *Valider le tableau*.

**Limites** : 23 tests dans `test_validation.py` — colonnes et intitulés, types et rôles, complétude sur les lignes de données, lignes écartées, confiance, nombre écrit en texte, question jour/mois avec ses deux lectures, question des séries, colonne sans intitulé, aperçu borné avec sa raison au-delà de dix exemples, absence de faits de dates sur une colonne de nombres, contrat construit, changement de type et de rôle, lettre inconnue, lettre donnée deux fois, type inconnu, intitulé dupliqué, zone corrigée, zone incomplète, feuille vide. Ces tests ne prouvent pas l'affichage : c'est la lecture à l'écran qui le fait, et le navigateur de cet essai reste en arrière-plan, donc les clics réels n'arrivent pas — les boutons ont été actionnés par script.
## 38. L'unicité d'une colonne porte sur l'intitulé affiché, pas sur l'en-tête du fichier

L'écran E3 (tâche T1.8, décision 37) permet de renommer une colonne. Or un classeur peut porter deux fois le même en-tête : c'est un fait du fichier, pas une faute. Le contrat de la décision 32 refusait deux `nom` identiques, et renommer ne change que `intitule` : la validation restait bloquée, avec un bouton et un message qui ne pouvaient rien débloquer. Signalé par vous le 12/12/2026.

**Options**

| Option | Conséquence |
|---|---|
| Garder l'unicité sur `nom` | Un fichier légitime ne peut jamais être validé, et le renommage offert par l'écran ne sert à rien. |
| Renommer change aussi `nom` | Le contrat perdrait le texte réel de l'en-tête : `nom` ne dirait plus ce que contient le fichier, et un renommage deviendrait une correction silencieuse de la source. |
| L'unicité passe sur `intitule` | Le fait du fichier reste écrit, l'intitulé affiché devient unique, et le renommage est la correction attendue. |

**Décision** : troisième option, dans `contrat.valider_contrat`.

- `nom` garde le texte de l'en-tête, tel quel. Deux colonnes peuvent le partager : rien ne le renomme, et le contrat dit toujours ce que le fichier contient.
- `intitule` doit être unique après `normaliser` : casse, accents et espaces ne distinguent pas deux libellés. C'est le seul identifiant que l'utilisateur peut changer.
- Le refus nomme les deux colonnes par leur chemin : `contrat.colonnes[1].intitule : « Montant » répète l'intitulé de contrat.colonnes[0] (casse, accents et espaces ne distinguent pas deux libellés)`.
- **Une seule règle** : l'écran E3 n'a plus sa propre règle de doublon (celle de la décision 37 est retirée). Le contrat la porte seul, donc l'écran et le contrat ne peuvent pas diverger.
- **Le renommage débloque** : un fichier à deux en-têtes identiques se valide après avoir renommé l'une des deux colonnes, et seulement après. Sans renommage, l'écran affiche le refus du contrat.

**Raisons** : un renommage doit débloquer un fichier légitime, sinon l'écran propose une correction qui ne corrige rien. Et le contrat doit garder le texte du fichier : changer `nom` pour faire passer la validation effacerait la seule trace de ce que le classeur contient vraiment.

**Conséquences assumées**

- `nom` n'est plus unique dans le contrat : la suite du parcours (phase 2, requêtes) doit désigner une colonne par son `intitule`, jamais par son `nom`. Aucune requête n'existe encore ; la règle est écrite ici pour la phase 2.
- Le message nomme la colonne par son chemin (`contrat.colonnes[1]`), pas par sa lettre Excel : le contrat ne connaît pas la feuille. L'écran E3 montre les colonnes dans le même ordre.
- Une colonne sans intitulé reste nommée par sa lettre (décision 37) : deux lettres ne se répètent pas, donc aucun conflit.
- Le schéma ne change pas : mêmes clés, même `version` 1. Seule la règle d'unicité change, et un contrat déjà enregistré avec deux intitulés identiques serait refusé à la relecture. Aucun contrat n'est enregistré à ce jour.
- Un test ancien (`test_un_seul_vocabulaire_de_confiance`) donnait le même intitulé par défaut à ses trois colonnes : il reçoit maintenant un intitulé par niveau de confiance. Le comportement testé, le vocabulaire unique, n'a pas changé.
- Le corpus ne contient **aucun** classeur à deux en-têtes identiques dans une même zone : les 15 classeurs ont été balayés, aucune collision. La preuve de ce changement est donc un classeur fabriqué par les tests, pas un fichier réel.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_contrat.py" -v
.venv/Scripts/python -m unittest discover -s tests -p "test_validation.py" -v
.venv/Scripts/python -m unittest discover -s tests
```

`test_contrat.py` : 25 tests, dont `test_meme_nom_d_origine_accepte` (deux `nom` identiques, deux `intitule` différents → contrat valide) et `test_intitule_en_double` (`RÉGION` face à `Région` → refus). `test_validation.py` : 24 tests, dont `test_renommer_debloque_deux_en_tetes_identiques` : un classeur à deux colonnes `Montant` / `MONTANT` est refusé tel quel, puis validé après avoir renommé la colonne `B` en `Montant HT`, et le contrat garde `("Montant", "Montant")` et `("MONTANT", "Montant HT")`. Suite complète : 196 tests, code 0.

**Limites** : ces deux tests prouvent la règle et le renommage, pas l'affichage de l'écran E3. Aucun classeur réel à en-têtes identiques n'a été essayé, parce que le corpus n'en contient aucun.

## 39. Le profil d'une colonne se recalcule pour le type choisi (T1.9)

L'écran E3 (décision 37) laissait changer le type d'une colonne, mais le profil affiché restait celui du fichier : choisir « texte » sur une colonne de montants ne montrait aucune valeur fautive, et le contrat recevait les alertes du type d'origine. Le type choisi ne servait donc qu'à écrire un mot dans le contrat.

**Options**

| Option | Conséquence |
|---|---|
| Recalculer dans le navigateur | Les règles de faute existent déjà côté serveur (`profilage`) : une seconde version dans la page divergerait, comme les deux copies de lecture de la décision 31. |
| Ne recalculer qu'à la validation | L'écran afficherait un profil que le contrat contredit : la liste des valeurs fautives ne serait pas celle du type choisi. |
| Recalculer sur le serveur, à chaque changement | Une seule règle, celle du profilage ; l'écran affiche le profil du type choisi, et le contrat reçoit les mêmes alertes. |

**Décision** : troisième option.

- `profilage.profiler_colonne` reçoit `type_impose` : le type majoritaire est remplacé, et les fautes sont celles de ce type. Un type inconnu lève `ValueError` : c'est une erreur de programmation, pas une réponse à l'utilisateur.
- Le vocabulaire des types vit dans `profilage.TYPES` ; `contrat` l'importe au lieu de le recopier. Une seule liste pour le profilage, le contrat et l'écran.
- `validation.profil_type` rend une colonne de la même forme que `colonnes_fichier`, pour que l'écran remplace la ligne sans rien recomposer. `POST /colonne` la sert. Un type inconnu est refusé (code `type`, 400), une lettre hors zone aussi (code `colonne`, 400) : rien n'est deviné.
- `valider_fichier` recalcule les colonnes dont le type est imposé **avant** de construire le contrat : la confiance et les alertes du contrat décrivent le type retenu. Un type inconnu n'est pas imposé : le contrat le refuse avec son message (décision 32), pour ne pas changer ce message.
- **Un décimal ne passe pas un type entier** : `10.5` dans une colonne choisie « entier » est une faute (« décimal dans une colonne d'entiers »). Le type entier n'était proposé que si toutes les valeurs étaient entières, donc la règle ne changeait rien ; elle devient nécessaire dès que vous pouvez l'imposer.
- Une colonne sans aucune valeur reste « à vérifier », même avec un type imposé : `_confiance` regarde aussi `nb_remplies`.
- L'écran compare le type du profil reçu au choix courant : une réponse qui arrive après un autre changement est ignorée, jamais affichée à la place du bon profil.

**Raisons** : le type choisi doit changer ce que l'écran montre, sinon le choix est décoratif. Et le contrat doit porter les alertes du type qu'il enregistre, sinon l'écran et le contrat disent deux choses différentes du même tableau.

**Conséquences assumées**

- Chaque changement de type relit le classeur : un fichier local, une feuille, une colonne. La réponse a été obtenue à chaque essai ; la durée n'a pas été mesurée. Si un classeur devient lent, la lecture sera gardée en mémoire ; ce n'est pas fait.
- Rien n'est enregistré : le type choisi vit dans la page, et le contrat n'est pas encore sauvegardé (tâche T1.11).
- Le profil recalculé ne change ni la complétude ni les faits de dates : seuls le type, les fautes, la confiance et les alertes changent.
- La page n'a pas de test automatique (comme le reste de l'interface) : le recalcul a été vérifié à la main sur `PANNES.xlsx`, colonne A passée en « texte » (56 valeurs fautives, et le contrat porte la même alerte).

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_validation.py" -v
.venv/Scripts/python -m unittest discover -s tests -p "test_profilage.py" -v
.venv/Scripts/python -m unittest discover -s tests
```

`test_validation.py` : 32 tests, dont `test_type_impose_texte_liste_les_nombres` (colonne `C` en « texte » → 3 valeurs fautives, lignes 3, 4 et 6, raison « nombre dans une colonne de texte : à examiner »), `test_type_impose_entier_signale_les_decimaux` (`10.5` en « entier » → une faute ligne 2) `test_valider_recalcule_les_alertes_du_type_choisi` (le contrat porte « 3 valeur(s) fautive(s) », pas celle du fichier) et `test_type_impose_sur_colonne_sans_valeur_reste_a_verifier` (une colonne vide imposée en « texte » reste « à vérifier »). `test_profilage.py` : 3 tests de plus. Suite complète : 207 tests, code 0.

---

## 40. Les règles qui bloquent la validation, et leur message (T1.10)

La spécification demande deux choses que l'écran E3 ne faisait pas : le bouton de validation reste désactivé tant qu'un conflit bloquant existe (§6.1, écran E3), et le message dit précisément quoi corriger (critère A6). Avant cette tâche, tout arrivait après le clic, sous forme de phrases du contrat (`contrat.colonnes[2].type`), sans que l'écran sache ce qui était bloquant.

**Options**

| Option | Conséquence |
|---|---|
| Décider dans la page | Les règles vivraient dans deux langages, et le serveur accepterait un contrat que l'écran refuse : la divergence des deux lectures (décision 31). |
| Un serveur qui ne rend qu'un booléen | L'écran ne pourrait pas dire quoi corriger sans une seconde règle pour le texte. |
| Le serveur rend les conflits avec chaque colonne, messages compris | Une seule règle ; l'écran affiche et désactive, il ne décide pas. La validation les refuse aussi, même si la requête arrive sans écran. |

**Décision** : troisième option.

- `validation._bloquants` porte les trois règles. Un conflit est un choix que la colonne ne peut pas tenir :
  1. **type `date` sans aucune date lisible** — `dates_reelles + dates_texte == 0`, fait de `dates.py`, **pas** `fautives_total` : une date écrite en texte se lit comme une date, elle reste une faute de forme (décision 39) et ne bloque pas. Message : « le type « date » ne lit aucune date dans N valeur(s) remplie(s) : choisissez un autre type, ou corrigez la colonne ».
  2. **rôle `mesure` sur un type qui ne s'additionne pas** (tout sauf `entier` et `décimal`) : « une mesure doit être entier ou décimal, pas « texte » : choisissez un type numérique, ou le rôle dimension ».
  3. **rôle `date` sur un type autre que `date`** : « le rôle date demande le type « date », pas « texte » : choisissez ce type, ou un autre rôle ».
- Une colonne de rôle **`ignorée`** ne bloque rien : elle sort du dataset, son contenu ne sera ni agrégé ni dessiné. Le contrat la garde quand même (décision 32) : rien ne disparaît en silence.
- `profil_type` reçoit aussi le rôle (`POST /colonne`) : le type et le rôle partent ensemble, pour que les conflits affichés décrivent le choix visible. Un rôle inconnu est refusé (400, code `role`), comme un type (décision 39).
- `valider_fichier` refuse un conflit bloquant **avant** le contrat, avec les mêmes phrases préfixées par « colonne B : ». Un bouton grisé n'est pas une règle : le serveur ne dépend pas de l'écran.
- L'écran liste chaque conflit avec sa colonne et sa correction, désactive *Valider le tableau* et marque la ligne en rouge. Les alertes non bloquantes restent un bandeau jaune : elles n'empêchent pas la validation, et le contrat les garde.

**Raisons** : un bouton grisé sans phrase est une impasse ; la phrase doit dire quelle colonne et quel geste. Et une règle qui vit dans l'écran seul n'est pas une règle : la même requête envoyée sans l'écran doit être refusée de la même façon.

**Conséquences assumées**

- Le message compte les valeurs remplies et ne pose aucun seuil : cent dates illisibles sur mille ne bloquent pas, les alertes de la colonne le disent.
- Un classeur où toutes les colonnes sont ignorées se valide : le contrat décrit alors un dataset sans colonne. Rien n'est agrégé, rien n'est inventé ; l'écran de requête n'aura aucune colonne à offrir. À trancher si cela gêne.
- Le rôle `identifiant` de la spécification (§4) n'existe pas encore : `ROLES` reste `date`, `dimension`, `mesure`, `ignorée`. Ajouter un rôle demandera une décision et un test.
- La page n'a pas de test automatique (comme le reste de l'interface) : les conflits ont été vérifiés à la main sur `PANNES.xlsx` (voir `RESUME.md` §5 decies).

**Amendement (relecture du 12/12/2026)**

- Un **type ou un rôle inconnu** envoyé à `POST /colonnes` est refusé avec la lettre de la colonne : « colonne C : « pourcentage » n'est pas un type connu (…) ». Avant, la valeur inconnue était écartée sans un mot et la proposition du fichier servait à sa place : une correction silencieuse, contraire à la règle de fond. La phrase d'un type ou d'un rôle inconnu vit dans une seule fonction (`_erreur_type`, `_erreur_role`), partagée par `profil_type` et `valider_fichier`. Le contrat garde la même règle de son côté (`contrat.colonnes[2].type`) pour une requête qui arrive sans l'écran.
- L'écran calcule le **profil affiché une fois par colonne et par rendu**, au lieu de trois fois. Si le **recalcul échoue**, le choix d'avant revient : un choix que le serveur n'a pas calculé ne reste pas affiché avec le profil d'un autre type.
- Le serveur ne relit plus une cellule deux fois pour l'aperçu : les valeurs lues pour le profil servent l'aperçu, dans le même ordre.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_validation.py" -v
.venv/Scripts/python -m unittest discover -s tests
```

`test_validation.py` : 44 tests, dont `test_type_date_sans_aucune_date_bloque`, `test_date_ecrite_en_texte_ne_bloque_pas` (la colonne `A` du classeur de test garde 3 fautes de forme et aucun conflit), `test_nombres_qui_pourraient_etre_des_dates_bloquent` (numéros de série : la question n'a pas de réponse, le type date bloque), `test_colonne_vide_en_date_bloque`, `test_mesure_textuelle_bloque`, `test_mesure_numerique_ne_bloque_pas`, `test_role_date_sur_texte_bloque`, `test_role_ignore_ne_bloque_rien`, `test_role_inconnu_refuse` et `test_validation_refusee_par_un_conflit_bloquant` (le contrat n'est pas construit, le problème commence par « colonne B : »). Suite complète : 219 tests, code 0.

## 41. Dix classeurs fabriqués pour éprouver la détection

La décision 16 demande **quinze fichiers réels** avant de juger la détection, et le corpus réel s'arrête à cinq. Vous avez demandé les dix classeurs qui manquent. Or une règle de fond interdit d'inventer une donnée, et `etat_phase0.py` compte les classeurs du dossier `fichiers-utilisateur/` comme **fichiers réels** : dix fichiers fabriqués posés là feraient passer le compte à 15/15 et le seuil de la phase 1 serait atteint par des données inventées. Ce serait une mesure fausse, pas un progrès.

**Options**

| Option | Conséquence |
|---|---|
| Dix fichiers fabriqués dans `fichiers-utilisateur/` | Le compte affiche 15/15. Mais le seuil de la décision 16 mesure la variété du monde réel ; dix fichiers inventés la remplacent par ma propre imagination. Le contrôle dirait « seuil atteint » sans qu'aucun classeur de vous n'ait été ajouté. |
| Refuser et attendre dix fichiers réels | Honnête, mais la détection reste sans pièges connus à éprouver, alors que les écrans existent et que le kit ne couvre que dix cas. |
| Dix fichiers fabriqués dans un dossier à part, nommés comme tels | La détection s'éprouve sur des pièges précis, le compte des fichiers réels ne bouge pas, et chaque fichier porte sa provenance dans ses propriétés. |

**Décision** : troisième option. `scripts/generer_classeurs.py` fabrique dix classeurs dans `corpus/phase-0/classeurs-fabriques/`, avec une graine fixe (deux exécutions donnent les mêmes valeurs). Chaque classeur porte dans ses propriétés la phrase « données inventées, aucune donnée réelle ». Le dossier a sa notice (`LISEZ-MOI.md`, versionnée) ; les `.xlsx` sont ignorés par Git, comme `rapports/`, puisqu'ils se régénèrent.

Les pièges couverts : titre fusionné et dates écrites en texte, en-tête sur deux niveaux, famille fusionnée avec ligne vide entre blocs, dates ambiguës et montants tantôt texte tantôt nombre, moyennes au milieu du tableau, classeur à trois feuilles dont une vide, doublons avec casse, accent et espace, colonne vide au milieu et au bord, totaux en formules sans valeur calculée, sous-total au milieu et TOTAL en formule.

**Raisons** : un piège connu vaut mieux qu'un fichier de plus ; et le compte des fichiers réels doit rester vrai, sinon la décision 16 ne veut plus rien dire.

**Conséquences assumées**

- `etat_phase0.py` continue d'afficher « 5/15 fichier(s) réel(s) » : le seuil de la phase 1 reste **non atteint**, et c'est exact.
- Ces dix classeurs ne prouvent rien sur la variété réelle : ils prouvent que le détecteur et les écrans tiennent sur des pièges choisis par moi. La phrase du journal doit le dire à chaque fois.
- Mesurés sans gabarit de vérité terrain, ils sortent en code 2 (« incomplet, aucun écart »). Un gabarit par fichier (`tests/verite-terrain/`) reste nécessaire pour dire si le détecteur a raison.
- Un classeur fabriqué peut ressembler à un vrai : le nom commence par un numéro (11 à 20), le dossier est distinct, et la provenance est dans les propriétés du fichier. Si un doute subsiste, ouvrir `Fichier → Informations` dans Excel.

**Vérifier**

```
.venv/Scripts/python scripts/generer_classeurs.py; echo "CODE=$?"
.venv/Scripts/python scripts/mesurer_detection.py --dossier corpus/phase-0/classeurs-fabriques; echo "CODE=$?"
.venv/Scripts/python scripts/etat_phase0.py; echo "CODE=$?"
```

## 42. Dix gabarits de vérité terrain, écrits d'après la construction

La décision 41 a laissé les dix classeurs fabriqués sans gabarit : la mesure sortait en code 2, elle décrivait sans juger. Vous avez demandé un gabarit par classeur, « à partir de leur construction dans le script et non de la sortie du détecteur ».

**Décision** : `tests/verite-terrain/11-…json` à `tests/verite-terrain/20-…json`, un par classeur. Chaque valeur (feuille, ligne d'en-tête, première et dernière ligne de données, colonnes, lignes écartées) se lit dans la fonction de `scripts/generer_classeurs.py` qui écrit le fichier ; le champ `_source` nomme cette fonction. La sortie du détecteur n'a pas servi à les remplir : `scripts/mesurer_detection.py` n'a été lancé qu'après l'écriture des dix fichiers.

**Conventions, et pourquoi**

- `redige_par` ne dit pas « yy » : ces gabarits ne sont pas votre lecture, ils disent ce que le script a écrit (`scripts/generer_classeurs.py — construction du classeur`). Le classeur étant inventé, aucune lecture humaine n'ajoute d'information ; la limite est écrite dans `_limite`.
- `derniere_ligne_donnees` est la dernière ligne qui porte une valeur, même un total : c'est la convention des gabarits `01` et `06`, et c'est ce que `detection.analyser_donnees` appelle `derniere_ligne`. La ligne de total est en plus dans `lignes_a_exclure`.
- Pour l'en-tête sur deux niveaux (`12`), `ligne_entete` vaut 1, la première ligne d'intitulés ; la seconde est décrite dans `commentaires`, et `premiere_ligne_donnees` vaut 3.
- Pour le classeur à trois feuilles (`16`), le gabarit nomme « Commandes », seule feuille qui porte un tableau.
- Le fichier `18` s'appelle « colonnes creuses » mais la construction ne met qu'une colonne vide, C, au milieu : le gabarit dit cela, pas le nom du fichier.

**Résultat mesuré**

```
.venv/Scripts/python scripts/mesurer_detection.py --dossier corpus/phase-0/classeurs-fabriques; echo "CODE=$?"
```

83 concordances, 0 écart, 0 non mesurable, **code 0**. Un `?` reste affiché sur `13` : le gabarit écarte trois lignes vides (6, 11, 16), or la comparaison ne sait confronter que des lignes de total ; le détecteur, lui, voit ces trois lignes et le dit (« 3 ligne(s) vide(s) dans la zone : 6, 11, 16 »). Ce n'est ni un écart ni une non-mesure, et le bilan ne le compte pas.

**Conséquences assumées**

- Le code 0 ne dit pas que la détection est bonne sur de vrais fichiers : il dit qu'elle est d'accord avec la construction de dix fichiers que j'ai écrits. La décision 16 reste non atteinte (5/15 fichiers réels) et les quatre gabarits réels restent vides.
- Un gabarit écrit d'après un script ne peut pas révéler un piège que le script n'a pas voulu : il vérifie que le détecteur lit ce qui a été écrit, il ne remplace pas votre lecture d'un classeur réel.
- Si un classeur fabriqué change, son gabarit doit changer dans le même geste : `_source` dit où regarder, et la mesure signalera l'écart.

## 43. Le contrat s'enregistre en versions numérotées, dans un dossier par dataset

La décision 32 a posé la sauvegarde d'un contrat : un fichier JSON, jamais écrasé, nommé d'après le contrat. La spécification (§6.1, F4) demande plus : « à la validation, le contrat de dataset est figé et versionné », et le critère A7 veut qu'une validation réussie **enregistre** le contrat. Jusqu'ici, `POST /colonnes` construisait le contrat et ne l'écrivait pas.

**Options**

| Option | Conséquence |
|---|---|
| Garder un seul fichier par contrat, horodaté (décision 32) | Rien à changer, mais deux validations du même dataset donnent deux fichiers sans ordre lisible, et aucune version ne se compare à une autre. |
| Un dossier par dataset, un fichier `v1.json`, `v2.json`… | L'ordre est le nom, aucune version n'est réécrite, l'historique se lit sans index à tenir à jour. |
| Une base SQLite | Des requêtes, mais une dépendance de plus et un fichier opaque là où un JSON se relit à la main. |

**Décision** : un dossier par dataset, une version numérotée par contrat.

- Le dossier est `contrats/<fichier>-<feuille>/`, par exemple `contrats/pannes-pannes/`. Le nom de la feuille est nécessaire : deux feuilles du même classeur sont deux datasets, et sans elle leurs contrats se mélangeraient.
- Chaque contrat est écrit dans `vN.json`, N à partir de 1. La version suivante est `max(N) + 1` : un numéro n'est jamais réutilisé, une version n'est jamais réécrite.
- **Un contrat identique au dernier n'ouvre pas de version.** La comparaison ignore `cree_le` : deux validations des mêmes choix ne diffèrent que par l'heure. La réponse porte alors `nouvelle: false` et la version existante. Sans cette règle, chaque clic sur *Valider le tableau* remplirait l'historique d'une copie.
- Le schéma du contrat ne change pas : `version` reste 1. Ajouter une clé pour l'historique aurait obligé à refuser tous les contrats déjà écrits, pour une information qui vit dans le nom du fichier.
- `POST /colonnes` enregistre le contrat quand il est valide, et rend `enregistrement: {version, nouvelle, fichier}` puis `versions`, l'historique du dataset : numéro, `cree_le`, nombre de colonnes, nombre de lignes exclues. L'écran n'a donc pas à redemander l'historique, et aucun chemin de la machine ne sort (décision 21).
- Un refus n'écrit rien. Une panne d'écriture rend 500, code `enregistrement`, avec une phrase en français ; un dossier déjà occupé par un autre dataset rend 409, même code.
- Une version illisible est **listée avec son problème** (`probleme`), jamais sautée : un historique incomplet doit se voir. Si c'est la dernière, elle n'empêche pas d'écrire la suivante : elle n'est pas réécrite, et la comparaison est simplement sautée.
- `charger_version(fichier, feuille, version=None)` relit une version, la dernière par défaut, et vérifie que le contrat décrit bien le dataset demandé : un nom de dossier qui se ressemble ne prouve rien. `enregistrer_version` refuse d'écrire dans un dossier qui porte déjà un autre dataset (409) : deux historiques ne se mélangent pas en silence.
- Une version déjà présente n'est jamais réécrite : avant d'écrire, le numéro avance tant que le fichier existe.
- L'écran E3 affiche le numéro enregistré, dit quand la version existait déjà, et liste l'historique du dataset.
- `enregistrer_contrat` (décision 32) reste : il sert à écrire un contrat seul, à un chemin choisi. L'historique est un second usage, pas un remplacement.

**Conséquences assumées**

- **La réponse aux dates n'est toujours pas gardée.** Elle vit dans la page et s'applique à l'aperçu. La mettre dans le contrat demande une clé de plus, donc une version 2 du schéma et le refus des contrats version 1 : c'est une décision à prendre, pas un ajout silencieux. Le reste de T1.11 est fait ; ce point reste ouvert et l'écran le dit.
- Aucune route de retour arrière : `charger_version` sait relire une version, mais l'écran ne propose pas encore de la reprendre. Le versionnement existe, la reprise viendra avec un besoin réel.
- Le dossier `contrats/` reste ignoré par Git : un contrat décrit un fichier local et une validation locale.
- Deux datasets dont les noms se normalisent pareil (`a-b` + `c` et `a` + `b-c`) viseraient le même dossier : le second enregistrement est refusé (409) avec une phrase qui demande de renommer le fichier ou la feuille. Aucun cas réel ne s'est présenté.

**Vérifier**

```
.venv/Scripts/python -m unittest discover -s tests -p "test_contrat.py" -v
.venv/Scripts/python -m unittest discover -s tests -p "test_validation.py" -v
```

Sur le vrai classeur `PANNES.xlsx`, feuille `Pannes`, avec l'API relancée : première validation → `{"version": 1, "nouvelle": true, "fichier": "v1.json"}` ; seconde validation des mêmes choix → `{"version": 1, "nouvelle": false}` ; `versions` → une version, `cree_le` 2026-12-13T21:04:15Z, 8 colonnes, 0 ligne exclue. Le fichier écrit est `contrats/pannes-pannes/v1.json`.

**Limites** : 12 tests dans `test_contrat.py` couvrent la première version, le contrat identique, la version suivante, la liste, une version illisible, une dernière version illisible qui n'empêche pas d'écrire, une version absente, l'absence d'historique, le nom de dossier par feuille, le refus de deux datasets au même dossier et le contrat invalide qui n'écrit rien ; 3 tests dans `test_validation.py` couvrent la route qui enregistre, la double validation et le refus qui n'écrit rien. L'écran n'a pas de test automatique : il n'a pas été revu à l'écran après ce changement.

## 44. La réponse aux dates entre dans le contrat, avec la version 2 du schéma

La décision 43 a laissé un point ouvert : la réponse aux dates (jour/mois, numéros de série) vit dans la page et s'applique à l'aperçu, mais elle n'est pas gardée. Or cette réponse change les valeurs lues : `03/04/2026` devient le 3 avril ou le 4 mars selon elle. Un contrat qui ne la porte pas décrit un dataset dont les dates dépendent d'une réponse perdue.

**Options**

| Option | Conséquence |
|---|---|
| Ne rien garder, reposer la question à chaque session | Le même fichier peut donner des dates différentes sans cause visible, et un contrat enregistré ne se rejoue pas à l'identique (critère E1). |
| Garder la réponse dans un fichier à côté du contrat | Deux sources de vérité pour un même dataset, et le contrat affirmerait décrire le fichier en taisant la règle qui change ses valeurs. |
| La garder dans le contrat, avec une version 2 du schéma | Une seule source de vérité, un contrat rejouable. Coût : le schéma change, et les contrats déjà écrits doivent rester lisibles. |

**Décision** : la réponse aux dates entre dans le contrat, par colonne, et le schéma passe en version 2.

```json
"colonnes": [
  {
    "nom": "DATE", "intitule": "DATE", "type": "date", "role": "date",
    "confiance": "fiable", "alertes": [],
    "regle_dates": { "jour_mois": "jj/mm", "series": true }
  }
]
```

- `regle_dates` est **facultative** : une colonne sans question n'en porte pas. Quand elle est là, elle porte au moins une des deux clés, et seulement celles que vous avez répondues.
- `jour_mois` vaut `jj/mm` ou `mm/jj` ; `series` vaut `true` ou `false`. Le vocabulaire est celui de `profilage.ORDRES` et de `dates.appliquer`, importé et non recopié : une réponse que la lecture refuse ne peut pas entrer dans le contrat.
- `regle_dates` n'a de sens que sur une colonne de **type `date`**. Sur un autre type, le contrat la refuse avec son chemin (`colonnes[2].regle_dates`) : une règle de lecture de dates sur une colonne de texte ne s'applique à rien, et la garder promettrait un effet qu'elle n'a pas.
- `VERSION` passe à **2**. `construire_contrat` écrit toujours la version courante.
- `valider_contrat` accepte la version **1 et la version 2**. La version 1 a un sens connu et complet : « aucune réponse aux dates n'a été enregistrée ». Ce n'est pas une version inconnue, donc la règle de la décision 32 (« une version différente de 1 est refusée ») devient : une version **connue** est relue, une version inconnue (3 et au-delà) est refusée. Refuser la version 1 rendrait illisible le contrat déjà écrit aujourd'hui, sans rien protéger.
- L'écran envoie ses réponses avec la validation (`POST /colonnes` reçoit `dates`), et les affiche dans le contrat. `POST /dates` reste : il sert à l'aperçu, avant la validation.
- Rejouer un contrat sur un fichier de même structure (critère E1) est la tâche T1.13 : le contrat porte désormais la règle, la lecture l'appliquera.

**Conséquences assumées**

- L'historique mélange des contrats version 1 et version 2. C'est visible : chaque fichier porte sa version, et `lister_versions` les rend telles quelles.
- Une réponse donnée puis abandonnée (le type de la colonne change ensuite) ne peut pas être enregistrée en silence : le contrat refuse une `regle_dates` sur une colonne qui n'est plus `date`. L'écran doit donc retirer la réponse quand le type change, et le dire. Ce point est du codage, pas de la décision.
- La réponse est liée au dataset, pas au fichier : deux feuilles du même classeur peuvent répondre différemment, et chacune a son contrat.
- Un contrat version 1 relu ne dit pas « pas de réponse » : il ne dit rien des dates. La différence entre « aucune question posée » et « question posée sans réponse » n'est pas dans le contrat, et n'a pas besoin d'y être : sans réponse, aucune conversion n'a eu lieu.

**Résultat mesuré**

```
.venv/Scripts/python -m unittest discover -s tests; echo "CODE=$?"
```

243 tests OK, `next build` OK, `etat_phase0.py` code 0. Sur le vrai kit, `04-dates-ambigues.xlsx` feuille `Relevés`, avec l'API relancée et un dossier de contrats temporaire : `POST /colonnes` avec `dates: {"A": {"jour_mois": "mm/jj"}}` rend `valide: true`, un contrat **version 2** dont la colonne `A` porte `regle_dates: {"jour_mois": "mm/jj"}`, et l'écrit en `v1.json`. La même route avec une réponse sur la colonne `B` (texte) refuse : « colonne B : la réponse aux dates ne s'applique qu'à une colonne de type date, pas « texte » ». L'ancien contrat `contrats/pannes-pannes/v1.json`, version 1, se relit sans erreur : version 1, feuille `Pannes`, 8 colonnes.

**Limites** : 5 tests dans `test_contrat.py` (version 1 relue, règle absente, règle acceptée et relue, règle sur une colonne non date, règle inconnue) et 5 dans `test_validation.py` (réponse enregistrée, colonne non date, colonne absente, réponse vide, route qui transmet). L'écran n'a pas de test automatique : il compile, il n'a pas été revu à l'écran après ce changement.

## 45. Une réponse aux dates reprofile la colonne : l'ambiguïté s'efface, les fautes restent

La décision 44 a mis la réponse aux dates dans le contrat. Mais la confiance et les alertes de la colonne étaient encore celles du fichier brut : sur `04-dates-ambigues.xlsx`, le contrat portait `"confiance": "ambigu"` et l'alerte « dates ambiguës jour/mois : 15 — jour et mois tous deux ≤ 12, indiscernables », juste à côté de `"regle_dates": {"jour_mois": "mm/jj"}` qui lève cette ambiguïté. Deux phrases qui se contredisent, signalées par vous.

**Options**

| Option | Conséquence |
|---|---|
| Laisser tel quel | Le contrat dit à la fois « je ne sais pas lire ces dates » et « voici comment je les lis ». |
| Reprofiler la colonne avec la règle | La confiance et les alertes décrivent ce que l'application sait vraiment. Les dates écrites restent des fautes de forme (décision 39). |
| Convertir les valeurs et profiler le résultat | La colonne deviendrait `fiable` et les fautes de forme disparaîtraient : le contrat cacherait que le fichier écrit ses dates en texte. |

**Décision** : la colonne est reprofilée avec sa règle, dès que la règle existe.

- `dates.analyser_colonne` reçoit `reponses` : une date ambiguë avec une réponse jour/mois ne compte plus comme ambiguë, et la question correspondante n'est plus posée ; une réponse sur les numéros de série retire sa question.
- `profilage.profiler_colonne` reçoit `ordre` : quand l'ordre de lecture est connu, l'alerte « dates ambiguës jour/mois » disparaît. Les fautes, elles, ne bougent pas : une date écrite en texte reste une faute de forme (décision 39), la règle dit comment la lire, pas qu'elle est native.
- `validation._colonne` reçoit `reponses` et calcule la confiance et les alertes sur ce profil : `ambigu` tombe, `à vérifier` reste quand il y a des fautes.
- `valider_fichier` reprofile la colonne avec sa règle **avant** les conflits bloquants et le contrat : `regle_dates`, la confiance et les alertes décrivent le même état. Une réponse « oui » sur les numéros de série compte comme des dates lisibles pour le conflit « le type date ne lit aucune date ».
- `POST /colonne` reçoit `dates`, typé `ReponseDate` comme dans `POST /colonnes` : les deux routes refusent la même chose (clé inconnue refusée par `extra="forbid"`, `jour_mois` texte, `series` booléen). L'écran E3 redemande le profil de la colonne dès que vous répondez, donc la ligne du tableau change tout de suite, pas seulement au contrat.

**Résultat mesuré**

Sur `04-dates-ambigues.xlsx`, feuille `Relevés`, API relancée :

| Moment | Confiance | Alertes |
|---|---|---|
| Avant la réponse | `ambigu` | « dates ambiguës jour/mois : 15 — … indiscernables », « 18 valeur(s) fautive(s) : … » |
| Après la réponse `mm/jj` | `à vérifier` | « 18 valeur(s) fautive(s) : ligne 2 « 03/04/2026 », … » |

Le contrat enregistré est en version 2, colonne `A` avec `"confiance": "à vérifier"`, `"regle_dates": {"jour_mois": "mm/jj"}`, et l'historique du dataset passe de la version 1 à la version 2.

Suite complète : 250 tests OK, `next build` OK, `etat_phase0.py` code 0. À l'écran, la ligne de la colonne `A` affiche « à vérifier » et « 1 » alerte dès la réponse, et le contrat montre la règle et la confiance recalculée.

**Conséquences assumées**

- `à vérifier` après la réponse n'est pas un défaut : 18 dates sont écrites en texte. La règle les rend lisibles, pas natives.
- Une réponse « oui » sur les numéros de série ne bloque plus une colonne de type date, mais le profil compte encore ces nombres comme fautes (« valeur non date dans une colonne de dates »), par la même règle de forme. Aucun classeur d'essai n'en contient : c'est une règle écrite, pas un cas mesuré.
- La conversion effective des valeurs reste à faire (T1.13) : le contrat porte la règle, le profil dit ce qu'elle permet, mais aucune ligne n'est encore convertie pour un dashboard.
- Le profil de la ligne est redemandé à chaque réponse : une lecture de plus, non mesurée en durée.

**Correction du 13/12/2026 — une réponse inconnue est refusée par les deux routes.** `POST /colonne` recevait `dates` sans vérifier la valeur : `jour_mois: "aa/bb"` se lisait comme `jj/mm` en silence, alors que `POST /colonnes` la refusait par le contrat. La vérification vit maintenant dans `dates.verifier_reponses`, appelée par `dates.appliquer`, `validation.profil_type` et `validation._regles_dates` : `POST /dates`, `POST /colonne` et `POST /colonnes` rendent 400, code `reponse`, « « aa/bb » n'est pas un ordre de lecture : jj/mm ou mm/jj ». Un test compare les trois messages, caractère pour caractère.

**Limites** : 3 tests dans `test_dates.py` (sans réponse, réponse jour/mois, réponse séries), 1 dans `test_profilage.py` (l'alerte d'ambiguïté s'efface, les fautes restent), 3 dans `test_validation.py` (confiance et alertes du contrat après la réponse ; les deux routes refusent une clé inconnue dans la réponse ; les deux routes refusent un ordre inconnu avec la phrase de `dates.appliquer`). L'écran n'a pas de test automatique : il a été vu à l'écran après ce changement, pas couvert par un test.

## 46. Une ligne s'écarte par vous, et la détection garde les siennes

**La question.** La détection écarte les lignes vides et les lignes de total, et l'écran E3 les liste sans les montrer réglables : la décision 37 l'avait renvoyé à T1.12. La spécification (§6.3) demande « la possibilité d'exclure des lignes (filtre d'exclusion simple) ». Faut-il envoyer à la validation la liste complète des lignes écartées, ou seulement les lignes que vous ajoutez ?

**Les options.**

| Option | Effet | Verdict |
|---|---|---|
| La liste complète vient de l'écran | Un écran qui oublie une ligne la réintègre dans le profil sans que personne l'ait décidé | Refusée : le contrat dépendrait d'une liste que l'écran recopie |
| L'écran envoie ses propres lignes, la détection garde les siennes | Une seule source par décision : la détection propose, vous ajoutez | **Retenue** |
| L'écran retire aussi les lignes de la détection | Une ligne de total redeviendrait une donnée sans qu'elle soit nommée nulle part | Refusée pour cette tâche ; demanderait une raison écrite |

**La décision.** Les trois routes (`GET /colonnes`, `POST /colonne`, `POST /colonnes`) reçoivent `exclues` : la liste des numéros de ligne que vous écartez. La détection garde ses propres lignes, et les deux listes se réunissent :

- `validation._lignes_demandees` vérifie chaque numéro : entier, dans la zone de données, pas déjà écarté par la détection, pas demandé deux fois. Un refus porte le code `ligne` et sa phrase : « la ligne 8 sort de la zone de données (3 à 7) », « la ligne 5 est déjà écartée (ligne vide) », « la ligne 4 est exclue deux fois ».
- Les lignes demandées entrent dans `lignes_exclues` avec la raison `exclue par vous`, triées avec celles de la détection.
- `_lecture` recalcule les numéros de données sans elles : tout le profil (complétude, cardinalité, fautes, confiance) décrit le tableau sans ces lignes.
- Le contrat reçoit la réunion des deux listes ; `POST /colonnes` n'accepte plus une liste de lignes venue de l'écran, il la construit lui-même, pour qu'une ligne de la détection ne puisse pas disparaître d'un contrat.
- L'écran E3 ajoute « Numéro de ligne à écarter » avec un bouton, liste les lignes avec leur raison, et offre « Remettre cette ligne » sur les vôtres seulement. Après un changement, il relit le tableau avec vos exclusions et redemande le profil des colonnes dont le type ou le rôle a été changé : aucun profil affiché ne décrit un autre tableau.

**Résultat mesuré**

Sur `04-dates-ambigues.xlsx`, feuille `Relevés`, API relancée :

| Appel | Lignes de données | `lignes_exclues` |
|---|---|---|
| `GET /colonnes` | 18 | `[]` |
| `GET /colonnes?exclues=4` | 17 | `[{"ligne": 4, "raison": "exclue par vous"}]` |
| `POST /colonnes` avec `exclues: [4]` | — | contrat valide, `"lignes_exclues": [4]`, version 2 du schéma, enregistré |

Sur `01-titre-et-commentaire.xlsx`, deux refus : `exclues=19` donne 400 « la ligne 19 est déjà écartée (ligne vide) », `exclues=99` donne 400 « la ligne 99 sort de la zone de données (7 à 20) ».

À l'écran, sur `04-dates-ambigues.xlsx` : « Lignes de données 18 » devient « 17 », la liste affiche « ligne 4 — exclue par vous » avec son bouton, les colonnes passent à 17/17, et « Remettre cette ligne » ramène à 18. Une ligne 1 demandée affiche « Ce n'est pas passé — la ligne 1 sort de la zone de données (2 à 19) ».

Suite complète : 257 tests OK, `next build` OK, `etat_phase0.py` code 0.

**Conséquences assumées**

- Écarter une ligne change les profils de toutes les colonnes : la complétude et les fautes décrivent le tableau que vous avez décidé, pas celui du fichier. Le fichier n'est pas modifié.
- Une ligne de la détection ne se remet pas depuis l'écran. C'est un choix de cette tâche, pas une impossibilité : la remettre demanderait une décision de plus, avec sa raison.
- Le contrat garde les numéros de ligne ; il ne garde pas la raison de chaque exclusion. L'historique dit combien de lignes sont exclues, pas lesquelles.

**Limites**

- La page n'a pas de test automatique : elle a été vue à l'écran, avec un clic par script, pas couverte par un test.
- Défaut antérieur, atteignable par cette tâche : une colonne entièrement vide dans la zone (colonne `A` de `01-titre-et-commentaire.xlsx`) fait refuser le contrat par le schéma — « contrat.colonnes[0].type : 'vide' n'est pas un type connu » — message technique, et aucun choix de l'écran ne le lève. Exclure la seule ligne remplie d'une colonne rend ce défaut plus facile à atteindre. À trancher : accepter une colonne vide dans le contrat, ou la laisser hors du contrat en le disant.
- 7 tests dans `test_validation.py` : profil sans la ligne, recalcul d'une colonne sans elle, contrat qui la garde, ligne hors zone, ligne déjà écartée, ligne demandée deux fois, toutes les lignes écartées.

**Relecture du 14/12/2026.** Rien de vérifié ne change ; ce qui suit retire des répétitions et deux fragilités :

- `_lecture` : la variable locale qui réutilisait le nom du paramètre `exclues` s'appelle maintenant `hors`, et les appels passent `exclues=` par mot-clé. Un nom réutilisé aurait laissé croire que le paramètre était encore là.
- `valider_fichier` : les cinq réponses de refus passent par `_refus`, qui nomme toujours les colonnes vides. Une seule forme de refus, donc une seule à tenir à jour.
- `_choix` : sa docstring dit « sa lettre » et non « son numéro ».
- Page : une seule demande de profil (`demanderProfil`) sert les trois changements — type et rôle, réponse aux dates, lignes écartées — au lieu de trois corps JSON recopiés. `recharger` fait sa relecture et ses recalculs dans un seul appel, rend `false` quand le serveur refuse, et la saisie n'est vidée qu'en cas de succès : un numéro refusé reste à l'écran.
- Page : un numéro non entier est refusé par l'écran avec sa phrase (« le numéro de ligne doit être un entier ») au lieu de partir au serveur et de revenir en 422 technique. La raison « exclue par vous » est une constante nommée, avec le renvoi à `validation.RAISON_VOUS`.

Vérifié après la relecture : 262 tests OK, `next build` OK, et à l'écran sur `04-dates-ambigues.xlsx` : écarter la ligne 4 (18 → 17 lignes), passer la colonne `C` en « texte » (profil recalculé sur 17 lignes, 1 conflit), revenir à « décimal », valider (contrat valide, `lignes_exclues: [4]`), remettre la ligne (retour à 18), et un numéro `1.5` refusé par l'écran.

## 47. Une colonne sans valeur sort du contrat, et la validation la nomme

**La question.** Une colonne de la zone qui ne porte aucune valeur reçoit le type mesuré `vide` et le rôle `ignorée`. Le schéma du contrat ne connaît pas `vide` : la validation rendait donc `valide: false` avec « contrat.colonnes[0].type : 'vide' n'est pas un type connu (…) », un message de schéma qui ne nomme aucune action. Aucun choix de l'écran ne levait ce refus. La tâche T1.12 rend le cas plus facile à atteindre : écarter la seule ligne remplie d'une colonne la vide.

**Les options.**

| Option | Effet | Verdict |
|---|---|---|
| Ajouter `vide` aux types du contrat (schéma version 3) | Le contrat décrit toutes les colonnes de la zone, mais un type qui ne décrit aucune donnée entre dans le vocabulaire du produit et dans celui du dashboard | Refusée : un contrat décrit des colonnes de données |
| Laisser la colonne hors du contrat, et la nommer dans la réponse | Le contrat ne décrit que des colonnes qui portent des valeurs ; rien ne disparaît en silence | **Retenue** |
| Refuser avec une phrase claire, sans issue | L'utilisateur reste bloqué sans action possible | Refusée |

**La décision.** Une colonne dont le type retenu est `vide` n'entre pas dans le contrat :

- `validation._choix` l'écarte et rend ses lettres à part ; `valider_fichier` les rend dans `colonnes_vides`, sur chaque réponse, valide ou refusée.
- Le type `vide` renvoyé par l'écran n'est pas un choix : c'est la proposition recopiée. Il est ignoré au lieu d'être refusé comme un type inconnu.
- Un type choisi par vous sur une colonne vide la fait entrer dans le contrat : c'est votre décision, et le profil dit qu'elle n'a aucune valeur.
- L'écran affiche « vide (aucune valeur) » dans le menu du type, et, après validation, « Colonne(s) laissée(s) hors du contrat, car sans aucune valeur : A. Choisissez-leur un type pour les y faire entrer. »
- Le schéma ne change pas : il reste en version 2, et un contrat qui porterait `vide` est toujours refusé.

**Résultat mesuré**

Sur `01-titre-et-commentaire.xlsx`, feuille `Ventes`, API relancée :

| Demande | Valide | Colonnes du contrat | `colonnes_vides` |
|---|---|---|---|
| Aucun choix | oui | Date, Client, Produit, Quantité, Montant HT, G | `["A"]` |
| `colonnes: [{"lettre": "A", "type": "vide"}]` | oui | les six mêmes | `["A"]` |
| `colonnes: [{"lettre": "A", "type": "texte"}]` | oui | A, Date, Client, Produit, Quantité, Montant HT, G | `[]` |

À l'écran, sur le même classeur : le menu du type de la colonne `A` affiche « vide (aucune valeur) », *Valider le tableau* donne « Contrat prêt — enregistré en version 3 », puis « Colonne(s) laissée(s) hors du contrat, car sans aucune valeur : A. », et le contrat affiché porte six colonnes.

Suite complète : 262 tests OK, `next build` OK, `etat_phase0.py` code 0.

**Conséquences assumées**

- Le contrat ne décrit pas toutes les colonnes de la zone : il décrit celles qui portent des données. La réponse le dit, et l'écran le répète.
- Un fichier de même structure dont cette colonne serait remplie la verra signalée comme nouvelle colonne (spécification, critère E1) : c'est le comportement voulu, pas un oubli.
- Le refus de schéma reste possible pour un contrat écrit à la main avec `vide` : le schéma n'est pas élargi.

**Limites**

- 5 tests dans `test_validation.py` : colonne vide hors du contrat et nommée, type `vide` renvoyé par l'écran accepté, type choisi qui la garde, exclusion de la seule ligne remplie qui vide la colonne, schéma qui refuse toujours `vide`.
- La page n'a pas de test automatique : elle a été vue à l'écran, avec un clic par script.

## 48. Un contrat se relit sur un fichier de même structure : la zone vient du contrat, l'en-tête se retrouve par les intitulés

**La question.** La tâche T1.13 doit rejouer un contrat sur un fichier de même structure (critère E1). Le contrat porte la feuille, la zone, les colonnes, leur type, leur rôle et leur règle de dates. Il ne porte **ni le numéro de la ligne d'en-tête ni la lettre de chaque colonne** : la zone commence à la première valeur du fichier, qui peut être un titre plusieurs lignes au-dessus de l'en-tête (`01-titre-et-commentaire.xlsx` : zone `A1:G20`, en-tête ligne 6). Comment relire le fichier sans redétecter la zone ?

**Les options.**

| Option | Effet | Verdict |
|---|---|---|
| Ajouter la ligne d'en-tête et la lettre de chaque colonne au contrat (schéma version 3) | Lecture exacte, mais le schéma change pour une seule tâche, et les contrats déjà écrits en version 1 et 2 ne se rejouent plus | Refusée pour cette tâche |
| Retrouver l'en-tête par les intitulés du contrat, à l'intérieur de la zone du contrat | Aucune version de plus ; un fichier qui a changé de structure est refusé, jamais lu de travers | **Retenue** |
| Redétecter la ligne d'en-tête à chaque lecture | Une structure différente passerait pour la même, et le contrat ne servirait plus à rien | Refusée |

**La décision.** `backend/app/donnees.py` lit un classeur avec son contrat :

- le contrat est validé avant toute lecture ; un contrat incomplet ne décrit aucun dataset ;
- la feuille et la zone viennent du contrat, telles quelles ; la détection ne sert qu'à lire la grille et le point de départ des dates ;
- la ligne d'en-tête est la seule ligne de la zone où **tous** les `nom` du contrat se retrouvent. Un en-tête sur deux lignes est accepté (un intitulé absent de la ligne est cherché sur la suivante) ; entre plusieurs lignes possibles, celle qui porte le plus d'intitulés elle-même gagne ; deux lignes à égalité sont un refus qui les nomme ;
- une colonne sans intitulé est nommée par sa lettre dans le contrat ; elle se retrouve par cette lettre, et seulement sur une cellule d'en-tête vide ;
- une ligne écartée du contrat n'est pas lue ; une ligne écartée hors des données est refusée (code `ligne`) ;
- une colonne qui porte `regle_dates` est convertie par `dates.convertir`, une seule règle partagée avec `dates.appliquer` : une date ambiguë répondue devient une date, une valeur non convertible reste telle quelle avec sa raison ;
- une colonne du fichier qui porte des valeurs et n'est pas dans le contrat n'est pas lue, et elle est nommée (`colonnes_hors_contrat`).

**Correction trouvée par T1.13.** Un en-tête sur deux lignes comptait sa seconde ligne comme une donnée : `validation._lignes` et `dates._colonne` calculaient la première ligne de données par `entete["ligne"] + 1` au lieu de lire la première ligne de la détection, qui connaît le dernier niveau de l'en-tête. Sur `02-cellules-fusionnees.xlsx`, le profil comptait 13 lignes au lieu de 12, et la ligne 2 (« Commandes », « CA ») passait pour une donnée. Les deux fonctions lisent maintenant `donnees["premiere_ligne"]`. Le contrat de ce classeur ne change pas ; son profil perd une ligne qui était un intitulé.

**Résultat mesuré**

```
.venv/Scripts/python scripts/bout_en_bout.py; echo "CODE=$?"
.venv/Scripts/python scripts/bout_en_bout.py --ordre jj/mm; echo "CODE=$?"
```

| Mesure | Sans réponse | Avec `--ordre jj/mm` |
|---|---|---|
| classeurs trouvés | 25 | 25 |
| chaîne complète | 25 | 25 |
| contrats valides | 24 (96 %) | 24 (96 %) |
| contrats refusés | 1 | 1 |
| erreurs non gérées | 0 | 0 |
| dates converties | 0 | 91 |
| valeurs laissées telles quelles | 0 | 0 |
| questions de dates en attente | 5 | 1 |

Le contrat refusé est `12-effectifs-deux-niveaux.xlsx` : son en-tête à deux niveaux donne deux fois « Entrées » et deux fois « Sorties », et le schéma refuse deux intitulés identiques (décision 38). L'écran E3 permet de renommer ; le script ne renomme rien, donc il refuse. C'est le **taux de validation sans correction manuelle** de la phase 1 : 24 classeurs sur 25.

Avec `--ordre jj/mm`, les conversions sont 24 sur `03-dates-en-texte.xlsx`, 18 sur `04-dates-ambigues.xlsx`, 19 sur `08-doublons-et-casse.xlsx` et 30 sur `14-clients-dates-ambigues.xlsx`, soit 91. La question restante est celle des numéros de série, à laquelle l'option ne répond pas.

Sur les 24 contrats valides, le nombre de lignes lu par `lire_contrat` est égal au nombre de lignes profilées par `colonnes_fichier` : aucun fichier ne perd ni ne gagne une ligne entre le profil et la lecture.

**Conséquences assumées**

- Le contrat ne dit pas la ligne d'en-tête : la retrouver coûte une lecture de la zone, et un fichier dont les intitulés changent est refusé au lieu d'être lu de travers.
- Un tableau sans aucun intitulé (toutes les colonnes nommées par leur lettre) ne se relit pas : aucune ligne ne porte d'intitulé, et le refus le dit. Aucun classeur du corpus n'est dans ce cas.
- `--ordre` est une option de mesure : elle répond à la place de l'utilisateur pour compter les conversions. Le produit, lui, ne répond jamais sans vous.
- Le script lit chaque classeur plusieurs fois (import, détection, profilage, validation, lecture) : la durée n'est pas mesurée.

**Limites**

- 12 tests dans `test_donnees.py` : feuille et zone du contrat, ligne de total non lue, dates sans règle, conversion par la règle, valeur non convertie avec sa raison, en-tête sur deux lignes, colonne sans intitulé retrouvée par sa lettre, lettre qui désigne une autre colonne que le texte, intitulé absent, ligne écartée hors données, contrat invalide, colonne hors contrat nommée. Deux tests de plus dans `test_validation.py` : une feuille sans en-tête reconnu profile toute la zone, et une feuille dont la seule ligne sous l'en-tête est un total est refusée.
- Le script n'a pas de test automatique : il se lit à l'écran. Le refus d'un tableau sans intitulé est écrit, pas mesuré.

**Relecture du 14/12/2026.** Rien de vérifié ne change ; ce qui suit retire du code inutile et deux fragilités :

- `_bornes` lit la zone avec une seule expression régulière, au lieu de deux et d'un `split` : `valider_contrat` a déjà vérifié la forme, et la garde reste pour un appel direct.
- `_chercher` refuse une lettre qui désigne une autre colonne que le texte du même nom. Avant, le texte l'emportait en silence : une colonne sans intitulé pouvait être confondue avec une colonne dont l'intitulé est cette lettre.
- `_correspondance` ne fabrique plus de phrases « la ligne N ne porte pas « X » » : le refus final nomme les intitulés du contrat, et garde la raison quand elle est réelle (deux colonnes pour un même texte).
- `_hors_contrat` ne reçoit plus la ligne d'en-tête, qu'elle n'utilisait pas ; `_numeros` n'a plus de valeur par défaut pour `deux_niveaux` ; `_colonne_lue` a une seule condition d'exclusion au lieu de deux.
- `bout_en_bout.py` : `questions` et `reponses` ne font plus deux fois le même parcours (une seule fonction rend les réponses et le compte des questions en attente) ; les gardes `lecture is not None` du bilan étaient mortes, un contrat valide est toujours lu ou devient un refus.
- `test_donnees.py` : le contrat invalide est attendu par `ContratInvalide`, plus par `Exception`.
- **Régression corrigée** : `validation._lignes` rendait la zone entière quand la feuille n'avait aucune ligne de données, donc l'en-tête était profilé comme une donnée. La règle est maintenant explicite : sans en-tête reconnu, toute la zone est donnée (comme avant) ; avec un en-tête reconnu et aucune ligne de données, la zone est vide et la validation refuse (« aucune ligne de données à valider »). Deux tests le vérifient : une feuille sans en-tête reconnu profile ses trois lignes, et une feuille dont la seule ligne sous l'en-tête est un total est refusée.

Vérifié après la relecture : 276 tests OK, `etat_phase0.py` code 0, et la mesure du script est identique (24 contrats valides sur 25, 91 dates converties avec `--ordre jj/mm`, 1 question en attente).

## 49. A3 : « n/a » est une absence écrite, pas une faute (option A retenue le 14/12/2026)

**La question.** Le critère A3 de la phase 1 (spécification, §9) demande : une colonne de 96 nombres et 4 valeurs « n/a » est typée `décimal`, avec le badge *à vérifier*, et les 4 valeurs fautives sont listées. La décision 30 dit autre chose sur le dernier point : une absence écrite (`-`, `n/a`, `n/d`, `non renseigné`, `inconnu`) n'est ni vide ni fautive ; elle est nommée à part. Mesuré le 14/12/2026 : type `décimal`, confiance **fiable**, **0** valeur fautive, **4** absences écrites nommées. Les deux textes ne peuvent pas être vrais ensemble. La spécification ne se modifie pas : il faut choisir la règle que le produit suit, et dire ce que devient A3.

**Les deux options.**

| Option | Effet | Verdict |
|---|---|---|
| A. Garder la décision 30 : « n/a » est une absence écrite, pas une faute | Le profil ne change pas : `décimal`, `fiable`, 4 absences nommées à part. A3 reste un écart assumé, écrit dans `RESUME.md`, comme l'écart de la décision 6 (la spécification autorise l'IA, le produit non) | **Retenue le 14/12/2026** |
| B. Changer la décision 30 : « n/a » est une faute dans une colonne numérique | Le profil range les 4 absences dans les valeurs fautives ; `fautives_total` vaut 4, donc la confiance passe à *à vérifier* : A3 passe à la lettre, sans toucher à la spécification | Refusée : coûteuse et contradictoire avec le reste |

**Option A — garder la décision 30.**

- **Raison principale** : « n/a » ne dit pas une valeur fausse, il dit « pas de valeur ». L'appeler faute salit le compte des fautes, et l'écran afficherait en rouge une cellule qui veut dire « non renseigné ». Le profil distingue déjà trois états : cellule vide (complétude), absence écrite (nommée à part), valeur fautive (liste avec raison). C'est la règle « aucune correction silencieuse » : rien n'est caché.
- **Le reste du projet parle déjà ce langage** : `scripts/inventaire.py` a sa liste `VALEURS_ABSENTES` (la même), et la fiche du kit `05-nombres-en-texte.md` appelle « n/a, NC, n/d, -, vide » des valeurs sentinelles. Si le profil appelait « n/a » une faute, la même cellule serait absence à l'inventaire et faute au profil.
- **La distinction est visible partout** : le profil porte `absences_ecrites` et une alerte nomme les lignes ; l'aperçu de l'écran E3 donne la raison « absence écrite » (`validation.py`). L'utilisateur voit donc les 4 cellules.
- **Une faute dépend du type** : dans une colonne `texte`, « n/a » est un texte comme un autre ; dans une colonne `décimal`, ce serait une faute. Avec l'option B, la même cellule serait faute ou non selon le type retenu, et un changement de type changerait la nature d'une cellule qui n'a pas changé.
- **Conséquence écrite dans `RESUME.md`** : A3 n'est pas satisfait à la lettre. La ligne A3 dit : « écart assumé — badge `fiable` et 4 absences écrites nommées à part ; le critère A3 se lit avec la décision 30 ». Le texte de la spécification reste intact, comme pour l'écart de la décision 6.
- **Coût** : aucun code ni test à changer. Question séparée, non tranchée ici : le badge `fiable` est-il juste quand une colonne porte des absences écrites ? Aujourd'hui `validation._confiance` ne regarde que les valeurs fautives ; il pourrait aussi regarder `absences_ecrites` et rendre *à vérifier*, sans changer la décision 30.

**Option B — changer la décision 30.**

- **Raisons pour** : A3 passe à la lettre sans toucher à la spécification, par la règle déjà écrite (`_confiance` rend *à vérifier* dès qu'il y a une valeur fautive) ; et l'utilisateur voit 4 cellules à confirmer dans une colonne de nombres, ce qui est prudent.
- **Ce qu'il faudrait changer** : `profilage.py` (`ABSENCES_ECRITES` ne sortirait plus les valeurs des fautes ; `absences_ecrites` deviendrait redondant avec `valeurs_fautives`, ou il faudrait deux listes pour les mêmes cellules) ; la raison « absence écrite » de l'aperçu devrait rester, sinon on perdrait l'information utile ; les tests qui tiennent la règle actuelle changent (`test_profilage.py` : `test_absence_ecrite_n_est_pas_une_faute` et les deux tests qui profilent « n/a » ; `test_validation.py` : `TestAbsences`, qui attend la raison « absence écrite »). Les contrats déjà enregistrés gardent leurs alertes ; ils ne sont pas réécrits.
- **Contradictions à trancher avec** : (1) la complétude — « n/a » compte aujourd'hui comme rempli ; une colonne complète à 100 % afficherait 4 fautives, ou il faudrait décider que l'absence écrite devient manquante ; (2) le périmètre — la liste entière (`-`, `n/a`, `n/d`, `non renseigné`, `inconnu`) devient-elle faute, et seulement dans une colonne numérique ? Sinon un tiret ou « inconnu » dans une colonne `texte` deviendrait une faute ; (3) l'inventaire et la fiche du kit `05` continueraient d'appeler ces valeurs des absences.

**Décision (14/12/2026).** Option A retenue par vous : la décision 30 est gardée, et l'écart A3 est écrit dans `RESUME.md` (§5 sexdecies, §6 et §8). Elle garde une distinction vraie (absence n'est pas faute), cohérente avec l'inventaire et le kit, déjà visible à l'écran, et ne demande aucun changement de code. L'option B aurait demandé de changer la décision 30, de trancher les trois points ci-dessus et de mettre les tests à jour.

**État** : tranché le 14/12/2026. Aucun code et aucun test changés ; la spécification reste intacte. La question séparée du badge `fiable` quand une colonne porte des absences écrites a été tranchée le 15/12/2026 par la décision 50 (option A : le badge reste `fiable`).

## 50. Le badge reste `fiable` sur une colonne qui porte des absences écrites (option A retenue le 15/12/2026)

**La question.** La décision 49 garde la décision 30 (« n/a » est une absence écrite, pas une faute) et laisse ouverte une question séparée : le badge `fiable` est-il juste quand une colonne porte des absences écrites ? Aujourd'hui `validation._confiance` ne regarde que trois faits : une question de dates en attente (`ambigu`), un intitulé vide ou aucune valeur (`à vérifier`), des valeurs fautives (`à vérifier`). Une colonne de 96 nombres et 4 « n/a » sort donc avec le type `décimal`, une complétude de 100 % (l'absence écrite compte comme remplie, décision 30), **`fiable`**, 0 valeur fautive et 4 absences écrites nommées dans `absences_ecrites`, une alerte et l'aperçu de l'écran E3 (raison « absence écrite »).

**Ce qui ne change dans aucune option.**

- La décision 30 reste entière : une absence écrite n'est jamais une valeur fautive.
- La spécification ne se modifie pas : le critère A3 demande aussi les 4 valeurs dans les fautives, ce qu'aucune option ci-dessous ne donne. A3 reste donc un écart assumé dans `RESUME.md`, avec un écart plus ou moins large sur le badge.
- Le vocabulaire de confiance reste les trois mots de la décision 32 (`fiable`, `à vérifier`, `ambigu`), écrits dans le contrat et l'écran. Un quatrième mot ou un badge composé (« fiable, 4 absences ») demanderait une décision et un changement de schéma : écarté d'avance, l'information est déjà dans les alertes.
- Les contrats déjà enregistrés ne sont pas réécrits : ils gardent le badge et les alertes de leur validation.

**Les options.**

| Option | Effet sur le badge | Avantage principal | Réserve principale | Verdict |
|---|---|---|---|---|
| A. Garder `fiable` (statu quo) | Le badge ne bouge pas ; l'absence est dite par l'alerte, l'aperçu et `absences_ecrites` | Cohérent avec les cellules vides et la complétude ; aucun code à changer | Deux signaux verts (complétude 100 %, `fiable`) alors que 4 cellules ne portent aucune donnée | **Retenue le 15/12/2026** |
| B. `à vérifier` dès qu'une colonne porte au moins une absence écrite, tous types | La colonne à 4 « n/a » passe à `à vérifier` ; les 4 valeurs restent des absences, pas des fautes | Le badge dit « à regarder », comme le demande A3 pour le badge ; une seule règle pour tous les types | Touche aussi les colonnes de texte (un « - » ou « inconnu » dans un libellé) ; demande un fait non borné (`absences_total`) et la mise à jour de `_confiance` et de textes | Refusée |
| C. Comme B, mais seulement pour les colonnes numériques (`entier`, `décimal`) | Une colonne de nombres à « n/a » passe à `à vérifier` ; une colonne de texte garde `fiable` | Limite le bruit sur les colonnes de texte | La même cellule ferait ou non baisser le badge selon le type choisi : changer de type changerait le badge d'une cellule qui n'a pas changé | Refusée |

**Option A — garder `fiable` (statu quo).**

- **Raisons pour** : le badge dit si les valeurs qui existent se lisent comme le type retenu, pas si la colonne est complète. Une absence écrite est reconnue et nommée ; elle n'est pas une valeur illisible. C'est déjà ce que fait le produit pour une cellule **vide** : une colonne de 96 nombres et 4 cellules vides garde `fiable`, et la complétude (96 %) le dit. Faire baisser le badge pour « n/a » alors qu'une cellule vide ne le fait pas créerait deux poids pour deux façons de dire « pas de valeur ».
- **Rien n'est caché** : l'alerte du profil dit « 4 absence(s) écrite(s) (ligne …, « n/a ») : la cellule n'est pas vide, elle ne porte pas de donnée » ; l'aperçu E3 donne la raison « absence écrite » pour chaque cellule ; le contrat porte l'alerte et `absences_ecrites` n'est pas dans le contrat mais l'alerte, elle, y est. Le badge n'est pas le seul signal.
- **Raisons contre** : sur l'écran E3, le badge `fiable` est affiché en vert ; un lecteur peut le lire seul et conclure que rien n'est à regarder. Et la complétude affiche 100 % pour une colonne à 4 « n/a », donc deux indicateurs verts alors que 4 cellules ne portent aucune donnée. Avec A, l'écart A3 reste sur deux points (badge et valeurs fautives).
- **Coût** : aucun code, aucun test. La phrase de la décision 49 « question séparée » reste vraie, et la proposition est refermée.

**Option B — `à vérifier` dès qu'une absence écrite est présente.**

- **Raisons pour** : « à vérifier » ne dit pas « faute » : la décision 30 est gardée, les 4 valeurs restent des absences hors `fautives_total`. Le badge dit alors « cette colonne ne se valide pas sans un coup d'œil », ce qui est prudent pour une colonne de nombres qui porte des cellules sans donnée. Le badge rejoint la lettre du critère A3, sans toucher à la spécification.
- **Raisons contre** : la règle touche tous les types, car `_absence_ecrite` s'applique déjà à tous les types. Une colonne `Libellé` qui porte un tiret « - » passerait de `fiable` à `à vérifier` comme une colonne de montants. C'est défendable (l'absence est une absence quel que soit le type), mais cela fait baisser le badge de colonnes que personne n'aurait eu l'idée de vérifier.
- **Ce qu'il faudrait changer** : `profilage.profiler_colonne` doit rendre un compte total des absences, par exemple `absences_total`, comme `fautives_total` : la liste `absences_ecrites` est bornée par `limite` (10 par défaut, `len(valeurs)` pour l'écran E3), et `_confiance` ne doit pas dépendre d'une liste tronquée. `validation._confiance` regarde ensuite `absences_total`. La docstring de `_confiance`, la phrase de la décision 37 (« `à vérifier` quand la colonne n'a pas d'intitulé, aucune valeur ou des valeurs fautives ») et la phrase de la décision 49 sont amendées. Le schéma du contrat ne change pas.
- **Tests** : `test_confiance_des_colonnes` (colonnes sans absence), `test_absence_ecrite_n_est_pas_une_faute` (profil, pas confiance) et `TestAbsences` (qui ne regarde que les raisons de l'aperçu) restent vrais ; il faut un test de plus dans `test_validation.py` : une colonne avec une absence écrite passe à `à vérifier`, ses valeurs fautives restent à 0, et une colonne de texte avec un « - » aussi (si B est retenu pour tous les types).
- **Effet visible** : sur le même fichier, un contrat enregistré avant garde `fiable`, un contrat enregistré après dirait `à vérifier` : deux versions peuvent différer sans que les données aient changé. Les tests de bout en bout ne comptent que les niveaux de confiance, donc la mesure de T1.13 n'est pas contredite.
- **A3** : le badge passe à *à vérifier*, mais les 4 valeurs restent des absences, pas des fautives : A3 reste un écart, réduit à ce point.

**Option C — comme B, seulement pour les colonnes numériques.**

- **Raisons pour** : elle vise le cas qui gêne (une colonne de nombres avec « n/a ») sans faire baisser le badge des colonnes de texte, où une absence écrite est souvent une saisie normale.
- **Raisons contre** : la confiance dépendrait du type retenu. Une colonne `Mixte` ou `Texte` ne verrait pas ses « n/a », une colonne `Décimal` les verrait : la même cellule changerait le badge selon un choix de type, alors que la cellule n'a pas changé. C'est le reproche fait à l'option B de la décision 49. Et le profilage, lui, traite déjà l'absence de la même façon pour tous les types : il y aurait deux règles au lieu d'une. Coût de code supérieur à B pour une règle moins simple.

**Décision (15/12/2026).** Option A retenue par vous : le badge reste `fiable` sur une colonne qui porte des absences écrites, et la question ouverte par la décision 49 est close. La raison : la confiance du produit répond à « les valeurs lues sont-elles régulières pour ce type ? » ; la complétude et les alertes répondent à « manque-t-il des données ? ». Une absence écrite est un manque, dit par l'alerte du profil, par `absences_ecrites` et par la raison « absence écrite » de chaque cellule dans l'aperçu E3 ; ce n'est pas une irrégularité. Faire baisser le badge pour « n/a » mais pas pour une cellule vide laisserait une incohérence, et la supprimer demanderait de rouvrir la décision 30.

- **Options B et C refusées** : B ferait baisser le badge des colonnes de texte qui portent un « - » ou « inconnu », et demanderait un fait non borné (`absences_total`) pour une condition de plus dans `_confiance` ; C ferait dépendre le badge du type choisi.
- **Conséquences assumées** : l'écart A3 reste écrit dans `RESUME.md`, sur deux points (badge `fiable` au lieu de *à vérifier*, et 4 absences écrites au lieu de 4 valeurs fautives). Un lecteur du seul badge vert voit une colonne qui se lit correctement ; les 4 cellules sans donnée sont nommées par l'alerte et l'aperçu. La complétude affichée à 100 % avec 4 « n/a » vient de la décision 30 (l'absence écrite compte comme remplie), pas de cette décision.

**État** : tranché le 15/12/2026, option A retenue. Aucun code, aucun test, aucun contrat et aucune spécification ne changent ; la décision 30 et le schéma restent intacts. La question séparée de la décision 49 est close.

## 51. A8 : le vrai classeur chiffré par Excel est refusé avec le code `format`, pas `protege` (option B retenue le 15/12/2026)

**La question.** Le critère A8 de la phase 1 (spécification, §9) demande : **étant donné** un fichier protégé par mot de passe, **quand** je l'importe, **alors** un message explicite s'affiche et l'application ne se bloque pas. La mesure A1 à A9 du 14/12/2026 (décision 48, `RESUME.md` §5 sexdecies) le marque « manque sur le corpus » : aucun des 25 classeurs présents n'est protégé. Le refus `protege` existe pourtant depuis T1.4 (décision 33) : `importation.lister_feuilles` lit les 16 premiers Ko (`TAILLE_ENTETE`), reconnaît la signature OLE2 et la présence de `EncryptionInfo` ou `EncryptedPackage` (`MARQUES_CHIFFREMENT`), et lève `FichierRefuse("protege", …)` sans jamais ouvrir le fichier. Le seul contrôle est un test qui écrit un en-tête OLE2 factice avec ces deux marques (`tests/test_importation.py`, `test_protege_par_mot_de_passe`) ; l'écart écrit dans la décision 33 est explicite : il vérifie la reconnaissance des marques, pas un vrai classeur chiffré.

**Ce que A8 demande, et ce que le produit fait.**

- Un classeur « chiffré avec un mot de passe » (dans Excel : Fichier → Informations → Protéger le classeur → Chiffrer avec un mot de passe) n'est plus un zip : c'est un conteneur OLE2 qui porte les flux `EncryptionInfo` et `EncryptedPackage`. Le produit ne le déchiffre jamais : il le refuse à partir des octets de son en-tête. Ce que le test automatique vérifie est donc toute la règle de refus, sauf la question de savoir si un vrai fichier chiffré porte bien ces marques dans ses 16 premiers Ko.
- Un classeur « protégé » au sens d'une protection de feuille ou de structure (sans mot de passe à l'ouverture) n'entre pas dans A8 : il s'ouvre, et le refus n'est pas attendu.
- Il n'existe pas d'écran E1 de dépôt : le refus sort de l'API par un code HTTP 400, `{"code": "protege", "message": "« secret.xlsx » : classeur protégé par mot de passe ; il ne peut pas être lu sans ce mot de passe"}` (`main._reponse_refus`). « Un message explicite s'affiche » se constate donc aujourd'hui par cette réponse, comme pour les refus `corrompu` et `taille`.

**Les options.**

| Option | Effet | Avantage | Réserve | Verdict |
|---|---|---|---|---|
| A. Garder le test à en-tête factice et déclarer A8 satisfait par équivalence | A8 passe au vu de la règle d'octets et du test ; l'écart de la décision 33 reste écrit | Aucun travail, aucune dépendance, rien à ajouter au corpus | On n'a toujours pas vu un vrai classeur chiffré passer par le refus ; si ses marques tombaient au-delà des 16 premiers Ko, il recevrait le refus `format` (« format Excel 97-2003… enregistrez une copie en .xlsx ») au lieu de `protege` | Refusée : la mesure ci-dessous montre que l'équivalence est fausse |
| B. Fabriquer un vrai classeur chiffré une fois, à la main dans Excel, le garder local (jamais poussé), mesurer le refus et l'inscrire dans `DECISIONS.md` et `RESUME.md` | A8 est mesuré sur un vrai fichier ; le test automatique reste l'en-tête factice | Lève la seule inconnue réelle (les marques dans les 16 Ko) ; aucun code, aucune dépendance ; Excel est installé sur cette machine (`Office16/EXCEL.EXE`) | Demande un geste à vous (enregistrer un petit classeur avec mot de passe) ; la mesure est manuelle, pas rejouée par la CI ; le fichier ne doit pas entrer dans `corpus/phase-0/fichiers-utilisateur/` (il changerait le compte des 5 fichiers réels de `etat_phase0.py` et l'inventaire) | **Retenue le 15/12/2026** |
| C. Mettre un vrai classeur chiffré dans les tests versionnés | Le test lit un vrai fichier à chaque tour | Preuve automatique | Décision 15 : aucun fichier réel dans le dépôt ; et le produit ne déchiffre rien, donc le test referait la même vérification d'octets qu'aujourd'hui, avec un binaire en plus | Refusée |
| D. Générer le fichier chiffré par un script (dépendance de chiffrement ou pilotage d'Excel) | Un test rejouable sur un vrai fichier chiffré | Automatique | Dépendance nouvelle interdite sans accord, ou test fragile lié à l'installation d'Excel ; et le déchiffrement n'est toujours pas exercé | Refusée |

**Option A — déclarer A8 satisfait par équivalence.**

- **Raisons pour** : le produit ne lit jamais un classeur chiffré ; toute la décision se joue sur les octets du début du fichier, et le test factice porte exactement ces octets (`SIGNATURE_OLE2`, `EncryptionInfo`, `EncryptedPackage`). Un vrai fichier ne ferait pas passer le code par un autre chemin. C'est la même logique que la décision 30 : on ne prétend pas mesurer ce que le code ne fait pas.
- **Raisons contre** : l'équivalence repose sur une hypothèse non vérifiée, la place des marques dans les 16 premiers Ko. En pratique, les flux d'un conteneur OLE2 créé par Excel sont dans ses premiers secteurs, donc l'hypothèse est solide ; mais elle n'a pas été observée. Si elle était fausse, l'application ne se bloquerait pas et afficherait un message explicite, mais un message **faux** (format 97-2003 au lieu de protégé).
- **Coût** : aucun. À écrire dans `RESUME.md` §5 sexdecies : A8 passe par équivalence, avec l'écart écrit.

**Option B — fabriquer un vrai classeur chiffré une fois, localement.**

- **Raisons pour** : c'est la seule option qui lève l'inconnue sans code, sans dépendance et sans binaire versionné. Excel est installé sur cette machine. Le geste est court : ouvrir un petit classeur (une feuille, deux colonnes), Fichier → Informations → Protéger le classeur → Chiffrer avec un mot de passe, enregistrer sous `secret.xlsx` dans un dossier local hors corpus (par exemple un dossier temporaire), puis lancer `.venv/Scripts/python` et appeler `lister_feuilles` sur ce fichier : on lit le code et la phrase. Résultat attendu : code `protege`, phrase « classeur protégé par mot de passe ; il ne peut pas être lu sans ce mot de passe ». Le résultat mesuré le 15/12/2026 est ci-dessous.
- **Raisons contre** : la mesure n'est pas rejouable par la CI ; elle vaut pour ce fichier-là. C'est acceptable : aucun test automatique ne peut porter un vrai fichier chiffré sans dépendance ni binaire (option C ou D).
- **Si la mesure montrait un refus `format` au lieu de `protege`** : A8 resterait ouvert, et une décision séparée dirait quoi changer (par exemple lire plus loin que 16 Ko, ou reconnaître un OLE2 sous extension `.xlsx` comme protégé). Ce n'est pas l'objet de cette proposition.
- **Coût** : un classeur fait à la main, une commande, deux paragraphes dans `DECISIONS.md` et `RESUME.md`. Aucun code, aucun test.

**Option C — un vrai classeur chiffré dans les tests versionnés.** Refusée : la décision 15 dit qu'aucun fichier réel n'est poussé, et le produit ne déchiffrant rien, le test ne ferait que relire les mêmes octets. Un binaire versionné ne prouverait rien de plus que l'en-tête factice.

**Option D — générer le fichier chiffré par script.** Refusée : une dépendance de chiffrement demanderait votre accord et n'existe pas dans le projet ; piloter Excel demanderait une installation d'Excel sur chaque poste, et la CI n'en a pas. Et le déchiffrement n'étant pas exercé, le gain reste la reconnaissance des marques.

**Décision (15/12/2026).** Option B retenue par vous : fabriquer un vrai classeur chiffré dans Excel, mesurer le refus et l'inscrire, sans changer le code. La mesure a été faite le 15/12/2026.

**Résultat mesuré.** Un classeur `secret-a8.xlsx` a été créé dans Excel (feuille `Ventes`, deux colonnes `Date` et `Montant`, deux lignes), puis enregistré avec un mot de passe à l'ouverture (`SaveAs` format 51, mot de passe `motdepasse-A8`) dans le dossier temporaire de la machine, hors dépôt et hors corpus. Il est supprimé après la mesure (décision 15 : aucun fichier réel dans le dépôt).

| Contrôle | Résultat |
|---|---|
| Taille | 15 360 octets |
| 8 premiers octets | `d0 cf 11 e0 a1 b1 1a e1` : signature OLE2 |
| Marque zip `PK` | absente : ce n'est pas un zip |
| `EncryptionInfo` en ASCII | absent |
| `EncryptionInfo` en UTF-16LE | présent à l'octet 3 328 (dans les 16 Ko) |
| `EncryptedPackage` en ASCII | absent |
| `EncryptedPackage` en UTF-16LE | présent à l'octet 1 152 (dans les 16 Ko) |
| `lister_feuilles(secret-a8.xlsx)` | `FichierRefuse`, code **`format`** |
| Phrase rendue | « `secret-a8.xlsx` » : contenu au format Excel 97-2003 malgré une extension récente ; enregistrez une copie en .xlsx |

**Ce que la mesure montre.** Le refus `protege` ne se déclenche pas sur un vrai classeur chiffré par Excel. La cause : `MARQUES_CHIFFREMENT` cherche les noms de flux en **ASCII** (`b"EncryptionInfo"`, `b"EncryptedPackage"`) dans les 16 premiers Ko, alors qu'un conteneur OLE2 écrit les noms de ses flux en **UTF-16LE** : les octets recherchés ne sont présents nulle part dans le fichier. Le test factice de `tests/test_importation.py` écrit ces deux marques en ASCII ; il valide donc une forme qui n'existe pas dans un vrai conteneur OLE2. Les marques sont bien dans les 16 premiers Ko, mais dans une autre écriture.

**Conséquences assumées.**

- **A8 n'est pas satisfait** : le message est explicite et l'application ne se bloque pas (l'exception est rattrapée par les routes, qui rendent un 400 JSON), mais la cause affichée est fausse. L'utilisateur lit « format Excel 97-2003… enregistrez une copie en .xlsx » au lieu de « classeur protégé par mot de passe » ; il ne peut pas l'enregistrer sans son mot de passe, et le refus l'envoie réparer un fichier qui n'a rien. L'option A est donc réfutée par la mesure.
- La correction demande une décision séparée et un changement de code, qui n'est pas fait ici : lire les marques en UTF-16LE (ou reconnaître un conteneur OLE2 porté par une extension `.xlsx`/`.xlsm` comme protégé) et écrire les noms de flux du test factice en UTF-16LE, comme un vrai conteneur. Le vrai fichier mesuré est supprimé ; la mesure est donc manuelle et non rejouée par la CI.
- Aucun changement du corpus réel : `etat_phase0.py` reste à 5 fichiers réels sur 15, et le code n'est pas changé.

**État** : tranché le 15/12/2026, option B retenue ; sa mesure a réfuté l'option A et révélé un défaut du code. Aucun code, aucun test ni la spécification ne changent. A8 reste ouvert ; la correction est tranchée par la décision 52.

## 52. Corriger le refus `protege` : lire les noms de flux OLE2 en UTF-16LE (option A retenue le 15/12/2026)

**La question.** La mesure de la décision 51 a montré que le refus `protege` ne se déclenche pas sur un vrai classeur chiffré par Excel. `importation.lister_feuilles` reconnaît un conteneur OLE2 par sa signature (`SIGNATURE_OLE2`), puis cherche dans les 16 premiers Ko les marques `b"EncryptionInfo"` et `b"EncryptedPackage"` en **ASCII** (`MARQUES_CHIFFREMENT`). Or un conteneur OLE2 écrit les noms de ses flux en **UTF-16LE** : dans le fichier mesuré, `EncryptedPackage` commence à l'octet 1 152 et `EncryptionInfo` à l'octet 3 328, en UTF-16LE, et aucun des deux n'existe en ASCII. Le fichier tombe donc dans le refus `format` (« contenu au format Excel 97-2003 malgré une extension récente ; enregistrez une copie en .xlsx »), explicite mais faux. Le test factice de `tests/test_importation.py` écrit ces marques en ASCII et ne voit pas le défaut. Comment corriger cela sans changer la règle du produit (un classeur chiffré n'est jamais ouvert) ?

**Ce que la correction doit garder.**

- Distinguer un classeur **chiffré** (conteneur OLE2 qui porte les flux `EncryptionInfo` et `EncryptedPackage`) d'un **ancien `.xls` renommé** en `.xlsx` (conteneur OLE2 sans ces flux) : le premier doit donner `protege`, le second `format`. C'est la règle de la décision 33.
- Ne jamais déchiffrer ni ouvrir un fichier chiffré : le refus se lit dans les octets.
- Aucune dépendance nouvelle sans accord (`olefile` ou équivalent n'est pas dans le projet).
- Un test qui ressemble à un vrai conteneur : les noms de flux en UTF-16LE, comme dans le fichier mesuré.

**Les options.**

| Option | Effet | Avantage | Réserve | Verdict |
|---|---|---|---|---|
| A. Chercher les deux marques **en UTF-16LE** dans les 16 premiers Ko | Une seule constante change de forme (`MARQUES_CHIFFREMENT` encodées en UTF-16LE) ; le reste de la règle ne bouge pas | Correction minimale, sans dépendance ; c'est exactement ce que le fichier mesuré contient (marques à 1 152 et 3 328 octets, dans la fenêtre) ; garde la distinction avec un `.xls` renommé | Suppose que les noms de flux tombent toujours dans les 16 premiers Ko ; vrai sur le fichier mesuré par Excel, non garanti pour tout conteneur | **Retenue le 15/12/2026** : la mesure de confirmation rend `protege` |
| B. Comme A, mais chercher en UTF-16LE dans une fenêtre plus grande (par exemple 64 Ko) ou dans tout le fichier | Plus de fichiers couverts | Lève en pratique la réserve d'A | Lire tout un fichier jusqu'à 50 Mo pour le refuser coûte du temps ; une fenêtre plus grande reste une convention non prouvée ; le gain sur A n'est pas mesuré | Refusée : aucune mesure ne montre le besoin ; à reprendre si un vrai fichier échoue malgré A |
| C. Refuser en `protege` tout conteneur OLE2 porté par une extension `.xlsx`/`.xlsm`, sans chercher de marque | Règle plus simple : OLE2 sous extension moderne = protégé | Aucune marque à chercher, donc plus de dépendance à leur place | Un ancien `.xls` renommé en `.xlsx` recevrait `protege` au lieu de `format` : le motif serait faux pour lui. Pour rester honnête, la phrase devrait nommer les deux causes (« protégé par mot de passe, ou ancien .xls renommé »), donc on perd le motif précis de la décision 33 | Refusée : elle casse la distinction avec un `.xls` renommé (décision 33) |
| D. Lire le répertoire du conteneur OLE2 (en-tête CFB, secteur du répertoire, entrées de 64 octets, noms en UTF-16LE) et y chercher les deux flux | Décide sur la structure réelle du conteneur, pas sur une fenêtre d'octets | Exacte pour toute taille et toute disposition ; ne dépend d'aucune fenêtre | Demande d'écrire un petit lecteur de conteneur OLE2 (en-têtes, secteurs, chaîne FAT), du code et des tests en plus pour une décision qui n'ouvre jamais le fichier ; risque de bogues sur un conteneur exotique | Refusée : code neuf disproportionné pour deux noms de flux |

**Option A — marques en UTF-16LE dans les 16 Ko.**

- **Raisons pour** : c'est la cause mesurée, ni plus ni moins. Le fichier créé par Excel porte les deux noms dans les 16 premiers Ko (`EncryptedPackage` à 1 152, `EncryptionInfo` à 3 328) ; il n'y a pas d'autre écart entre le test et le réel. La règle de la décision 33 reste entière : un `.xls` renommé n'a pas ces flux et reste `format`. Le coût est une constante et un test à mettre à jour.
- **Raisons contre** : `TAILLE_ENTETE` (16 Ko) reste une convention. Sur un conteneur où le répertoire serait plus loin, le refus retomberait sur `format`. La mesure ne porte que sur un fichier (petit, 15 360 octets).
- **Ce qui change** : dans `importation.py`, `MARQUES_CHIFFREMENT` est dérivée des deux noms encodés en UTF-16LE (`"EncryptionInfo".encode("utf-16-le")` et `"EncryptedPackage".encode("utf-16-le")`) ; la comparaison `marque in entete` reste la même. Dans `tests/test_importation.py`, `ENTETE_CHIFFRE` porte `"EncryptionInfo".encode("utf-16-le")` et `"EncryptedPackage".encode("utf-16-le")` à la place des chaînes ASCII (la forme ASCII a disparu du test factice, puisqu'elle n'existe pas dans un vrai conteneur) ; les tests `test_protege_par_mot_de_passe` et `test_contenu_ancien_sous_extension_recente` restent les gardes de la règle. Mesure de confirmation après correction : recréer un classeur chiffré dans Excel (dossier temporaire, supprimé après) et vérifier que `lister_feuilles` rend bien `protege`.

**Option B — fenêtre plus grande ou fichier entier.**

- **Raisons pour** : couvre un conteneur dont le répertoire serait loin du début, sans changer la règle.
- **Raisons contre** : aucune mesure ne montre le besoin ; élargir la fenêtre ou lire tout le fichier coûte du temps sur les fichiers proches de la limite de 50 Mo, et la justification de la nouvelle valeur resterait arbitraire. À garder si un jour un vrai fichier échoue malgré A.

**Option C — tout OLE2 sous extension moderne = protégé.**

- **Raisons pour** : la plus simple ; aucune trace de marque à chercher ; un vrai classeur chiffré par Excel donne toujours `protege`.
- **Raisons contre** : un ancien `.xls` renommé en `.xlsx` recevrait `protege` à tort, et une phrase qui nomme deux causes est moins utile qu'un motif précis. Le cas « `.xls` renommé » a déjà un test (`test_contenu_ancien_sous_extension_recente`) et une phrase d'action (« enregistrez une copie en .xlsx ») : C les casserait.

**Option D — lire le répertoire OLE2.**

- **Raisons pour** : la seule qui ne dépend pas d'une fenêtre ; exacte par construction.
- **Raisons contre** : c'est du code neuf pour reconnaître deux noms de flux, sans déchiffrement derrière ; un lecteur CFB minimal a ses propres cas limites (tailles de secteur, chaîne FAT, mini-répertoire) et demanderait ses propres tests. Proportionné seulement si un vrai fichier montre que l'en-tête de 16 Ko ne suffit pas.

**Décision (15/12/2026).** Option A retenue par vous : chercher `EncryptionInfo` et `EncryptedPackage` en UTF-16LE dans les 16 premiers Ko, et mettre le test factice au même format que le réel. C'est la cause mesurée dans la décision 51, le changement est le plus petit possible, la règle de la décision 33 ne bouge pas et aucune dépendance n'est ajoutée.

**Résultat mesuré après correction.** Un vrai classeur `secret-a8.xlsx` a été créé dans Excel (feuille `Ventes`, deux colonnes `Date` et `Montant`, une ligne de données), enregistré avec un mot de passe à l'ouverture (`SaveAs` format 51, mot de passe `motdepasse-A8`) dans le dossier temporaire de la machine, hors dépôt et hors corpus, puis supprimé après la mesure.

| Contrôle | Résultat |
|---|---|
| Taille | 15 360 octets |
| 8 premiers octets | `d0 cf 11 e0 a1 b1 1a e1` : signature OLE2 |
| Marque zip `PK` | absente : ce n'est pas un zip |
| `EncryptedPackage` en UTF-16LE | présent à l'octet 1 152 (dans les 16 Ko) |
| `EncryptionInfo` en UTF-16LE | présent à l'octet 3 328 (dans les 16 Ko) |
| Les deux noms en ASCII | absents (`-1`) |
| `lister_feuilles(secret-a8.xlsx)` | `FichierRefuse`, code **`protege`** |
| Phrase rendue | « `secret-a8.xlsx` » : classeur protégé par mot de passe ; il ne peut pas être lu sans ce mot de passe |
| Tests de `tests/test_importation.py` | 17 tests OK, dont `test_protege_par_mot_de_passe` et `test_contenu_ancien_sous_extension_recente` |

**Conséquences.**

- A8 est satisfait par la mesure du 15/12/2026 : un vrai classeur chiffré par Excel reçoit le code `protege` et une phrase explicite, sans être ouvert ni déchiffré.
- La règle de la décision 33 reste entière : un ancien `.xls` renommé en `.xlsx` n'a pas ces flux et reste refusé avec le code `format` (test inchangé).
- Aucune dépendance ajoutée, le schéma, les contrats et la spécification ne changent pas. La mesure sur un vrai fichier reste manuelle : le fichier est supprimé après la mesure et la CI ne rejoue que le test factice en UTF-16LE.
- `TAILLE_ENTETE` (16 Ko) reste une convention : sur un conteneur dont le répertoire serait plus loin, le refus retomberait sur `format`. Un seul fichier a été mesuré ; l'option D serait la suite logique si un vrai fichier échouait malgré A.

**État** : tranché le 15/12/2026, option A retenue et appliquée. `backend/app/importation.py` et `tests/test_importation.py` sont corrigés ; 17 tests d'import OK et mesure sur un vrai classeur chiffré en code `protege`.
