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

**Décision pour la phase 0** : aucune IA, aucun service externe, aucune clé d'API. Le conflit n'a pas d'effet avant la phase 3, mais il devra être tranché avant T3.1 : soit les commentaires sont écrits par des gabarits déterministes, soit la spécification est rouverte. Signalé, non tranché.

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
