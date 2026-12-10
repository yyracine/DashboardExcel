# AGENT.md — mode d'emploi pour toute session de travail

Ce fichier s'adresse à l'agent (ou à la personne) qui reprend ce projet. Il dit dans quel ordre lire, ce qui ne se touche jamais, et comment vérifier avant d'affirmer. Il ne remplace ni `specification-dashboard-excel.md`, ni `plan-de-developpement.md`, ni `DECISIONS.md`.

## 1. Ordre de lecture au début d'une session

1. `AGENT.md` — ce fichier : les règles.
2. `RESUME.md` — l'état du projet à la fin de la session précédente.
3. `DECISIONS.md` — les 28 arbitrages déjà tranchés, avec leurs raisons. Ne pas rouvrir un point déjà tranché sans fait nouveau.
4. La spécification et le plan, seulement pour la partie en cours.

À la fin de la session : **mettre `RESUME.md` à jour** (section 6 de ce fichier).

## 2. Règles non négociables

- **L'application n'invente rien.** Aucun chiffre sans calcul, aucune valeur de démonstration, aucune correction silencieuse, aucun état vide rempli d'exemples.
- **Le doute se voit.** Un point non mesurable est annoncé « non mesurable », pas estimé. Une erreur est affichée avec sa cause, jamais masquée.
- **Aucune IA dans le chemin des données** (décision 17), y compris en phase 3. Les phrases sont des gabarits déterministes construits sur des nombres calculés.
- **100 % local** : aucun compte, aucun service externe, aucune télémétrie, aucune clé d'API. La logique métier reste côté serveur.
- **Aucune dépendance sans accord explicite de l'utilisateur.** Actuelles : `fastapi`, `uvicorn`, `openpyxl` (`requirements.txt`). Les tests n'utilisent que la bibliothèque standard (`unittest`, `tempfile`, `subprocess`) plus `openpyxl`.

## 3. Fichiers intouchables

| Chemin | Règle |
|---|---|
| `specification-dashboard-excel.md` | Ne jamais modifier. Un désaccord se consigne dans `DECISIONS.md`. |
| `plan-de-developpement.md` | Idem. |
| `corpus/phase-0/kit-de-depart/` | Stable, byte pour byte. Jamais édité, jamais régénéré, jamais supprimé. Empreintes SHA-256 vérifiées par les tests. |
| `corpus/phase-0/fichiers-utilisateur/*.xlsx`, `*.xls` | Données de l'utilisateur : lecture seule, jamais renommées, jamais modifiées, jamais versionnées (`.gitignore`). |
| `tests/verite-terrain/01-…json`, `05-…json`, `06-…json` | Gabarits remplis **par l'utilisateur**. Ne pas les éditer ni les committer sans demande explicite. |

Règle de lecture : **aucun code du produit** (`backend/`, `frontend/app/`, `scripts/`) ne lit `manifeste.json`, `fiches/` ni le `README.md` du kit. Un test a le droit de le faire (décision 13).

Nommer le dossier `corpus/phase-0/kit-de-depart` reste permis dans `scripts/` (c'est le corpus à analyser) et interdit dans `backend/` et `frontend/app/`.

## 4. Comment travailler

- **Tout arbitrage va dans `DECISIONS.md`**, en section numérotée à la suite, au même format : le conflit, les options en tableau, la décision, les raisons, les conséquences assumées. Mettre aussi la ligne d'index à jour.
- **Une phrase, une idée.** Français simple, phrases courtes, voix active. Pas de jargon sans définition.
- **Ne jamais affirmer que ça marche sans montrer la sortie.** Donner la commande exacte et son code de sortie.
- **Le plus petit contrôle qui couvre le changement** : une suite ciblée, puis la suite complète seulement si la logique touchée le demande.
- **Éditer l'existant avant de créer un fichier.** Suivre les conventions en place : noms de fonctions et messages en français, code commenté en français.
- **Ne pas ajouter ce qui n'a pas été demandé** (page, base, authentification, analytics, README, déploiement).

## 5. Commandes de référence

Depuis la racine du dépôt, dans Git Bash sous Windows :

```
# suite de tests complète (135 tests au 2026-12-10)
.venv/Scripts/python -m unittest discover -s tests -v

# un seul fichier de tests
.venv/Scripts/python -m unittest discover -s tests -p "test_comparer_verite_terrain.py" -v

# état de la phase 0 : code 0 = close, 1 = point bloquant
.venv/Scripts/python scripts/etat_phase0.py; echo "CODE=$?"

# mesure de la détection T1.1 : 0 accord, 1 écart, 2 incomplet
.venv/Scripts/python scripts/mesurer_detection.py; echo "CODE=$?"
.venv/Scripts/python scripts/mesurer_detection.py --kit; echo "CODE=$?"

# preuve des formules sans valeur (décision 19) : 0 preuve tenue, 1 régression
.venv/Scripts/python scripts/prouver_formules.py; echo "CODE=$?"

# inventaire d'un dossier de classeurs (écrit un rapport Markdown)
.venv/Scripts/python scripts/inventaire.py --dossier corpus/phase-0/fichiers-utilisateur --sortie rapports/inventaire.md

# mesure des gabarits contre un rapport d'inventaire
.venv/Scripts/python scripts/comparer_verite_terrain.py --rapport rapports/inventaire-kit.md

# serveur local (point de contrôle /health)
.venv/Scripts/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

# page Next (appelle le serveur via DASHBOARD_API_URL, défaut http://127.0.0.1:8000)
cd frontend && npm run dev
```

Variables d'environnement : `DASHBOARD_FICHIERS_DIR`, `DASHBOARD_RAPPORTS_DIR`, `DASHBOARD_CONTRATS_DIR`, `DASHBOARD_API_URL`, `DASHBOARD_TAILLE_MAX_MO` (limite d'import, 50 par défaut). Aucun chemin absolu dans le code.

## 6. Git

- Committer **uniquement les fichiers que l'utilisateur nomme**. Toujours vérifier `git diff --cached --name-only` avant le commit, et `git diff --name-only` pour voir ce qui reste hors index.
- Ne jamais pousser sans demande explicite. Identité : `yyracine <yyracine@users.noreply.github.com>`.
- Message court, en français, qui dit **pourquoi**, avec le pied de page :
  `🤖 Generated with Codebuff` / `Co-Authored-By: Codebuff <noreply@codebuff.com>`
- Après un push : lire le résultat CI (`https://api.github.com/repos/yyracine/DashboardExcel/actions/runs?per_page=1`, pas de `gh` sur cette machine).
- L'avertissement « LF will be replaced by CRLF » est bénin sous Windows.

## 7. Pièges de cette machine

- Windows + Git Bash : syntaxe POSIX (`ls`, `rm`, `cp`), chemins en `/`. Un argument commençant par `/` est converti en chemin Windows : préfixer par `MSYS2_ARG_CONV_EXCL='*'` si besoin.
- `.venv/Scripts/python`, pas `python` du système.
- `| tail` masque le code de sortie : mettre `set -o pipefail` avant de filtrer une commande testée.
- Pas de `lsof` ni `pkill` : port occupé → `netstat -ano` puis `taskkill //F //PID <pid>`.
- Un classeur ouvert dans Excel crée `~$nom.xlsx` : verrou ignoré par le code (décision 25), mais fermer Excel évite toute confusion.

## 8. Fin de session : mettre `RESUME.md` à jour

`RESUME.md` est le seul document que l'on réécrit à chaque session. À la fin, y reporter :

- la date du jour et le dernier commit poussé, **sans hash fixe** : écrire `git log -1 --oneline` (voir la règle ci-dessous) ;
- le résultat réel de la suite de tests et de `scripts/etat_phase0.py`, avec les codes de sortie ;
- ce qui a été fait, ce qui reste bloqué, et la prochaine action ;
- ce qui est modifié mais non commité (surtout les fichiers appartenant à l'utilisateur) ;
- une ligne dans le journal des sessions.

- **Ne jamais citer un hash de commit fixe.** Un hash écrit dans `RESUME.md` devient faux dès le commit suivant. On écrit `git log -1 --oneline` (et « voir la page Actions du dépôt » pour la CI). Les hashes du journal des sessions restent permis : ils racontent un événement passé, qui ne change plus.

Ne jamais y écrire un état supposé : recopier les sorties observées.
