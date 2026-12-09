# RESUME.md — état du projet

*Lu au début de chaque session, réécrit à la fin de chaque session. Voir `AGENT.md` §8. Toute valeur ci-dessous a été observée, pas supposée.*

**Dernière mise à jour : 9 décembre 2026.** Dernier commit poussé : voir `git log -1 --oneline` (aucun hash n'est écrit ici : il deviendrait faux dès le commit suivant). État de la CI : voir la page Actions du dépôt.

---

## 1. Le but

Une application **locale** qui prend un classeur Excel importé et produit un dashboard (PDF et Word) avec ses graphiques et ses textes. Le classeur est la seule source : aucune donnée de démonstration, aucun accès réseau, aucune IA dans le chemin des données.

La règle de fond, dite « l'application n'invente rien » :

- aucun chiffre sans calcul ;
- aucune correction silencieuse — un doute, une anomalie ou un écart s'affiche ;
- une erreur se voit, avec sa cause ;
- 100 % local, sans compte, sans service externe.

Le projet est découpé en phases. **Nous sommes en phase 0** : le socle technique et le corpus de test, pas encore de lecture de données.

## 2. Ce qui existe aujourd'hui

| Élément | État |
|---|---|
| Backend `backend/app/` (FastAPI) | Point de contrôle `GET /health` → `{statut, service, version}`, sans aucun chemin de la machine. Décision 12 pour l'appel côté serveur. |
| Frontend `frontend/` (Next 16, React 19, TypeScript) | Une page qui appelle le serveur, affiche l'échec s'il échoue, et n'affiche jamais « ok » par défaut. Adresse via `DASHBOARD_API_URL`. |
| `scripts/inventaire.py` | Décrit un dossier de classeurs dans un rapport Markdown : feuilles, zone, ligne d'en-tête, types, complétude, alertes. Lecture seule, ne corrige rien, ne convertit rien (décision 9). |
| `scripts/etat_phase0.py` | Dit en une page ce qui manque pour clore la phase 0. Code 0 = close, 1 = point bloquant (décision 14). |
| `scripts/comparer_verite_terrain.py` | Compare un gabarit rempli à la main avec un rapport d'inventaire. Cinq niveaux (`=`, `·`, `≠`, `?`, `…`), aucun verdict global, codes 0/1/2 (décision 28). |
| `tests/` | 47 tests `unittest`, dont 7 pour le script de comparaison. |
| `.github/workflows/tests.yml` | Suite complète à chaque push, `ubuntu-latest` + Python 3.13, `timeout-minutes: 10` (décision 23). |
| `DECISIONS.md` | 28 arbitrages, chacun avec les options, la décision, les raisons, les conséquences. |
| `corpus/phase-0/kit-de-depart/` | 10 classeurs fictifs avec 5 pièges, stables byte pour byte (SHA-256 `d4684841…92b4cc`). |

## 3. Le corpus

- **Kit de départ : 10 classeurs sur 10**, intouchables, vérifiés par empreinte.
- **Fichiers réels : 4 lisibles sur 5 demandés.** Déposés dans `corpus/phase-0/fichiers-utilisateur/` : `MASSE SALARIALE.xlsx`, `MENAGER POUR TCD-.xlsx`, `PANNES.xlsx`, `VentesAgence.xlsx` — chacun avec sa fiche `.md` (le piège du fichier et ce que l'application devrait répondre).
- **`SALARIES POUR TCD-.xls` : déposé, non lu.** Vrai format 97-2003 (signature OLE2), que `openpyxl` ne lit pas. Il est nommé dans le contrôle d'état, jamais compté (décision 26). La procédure de conversion est dans `corpus/phase-0/fichiers-utilisateur/LISEZ-MOI.md`.
- Les classeurs réels ne sont **jamais versionnés** : `.gitignore` n'autorise que les `.md` dans ce dossier (décision 15).

Pièges mesurés sur les fichiers réels : MASSE SALARIALE 15 lignes avec en-tête ligne 2 ; MENAGER 14 lignes ; PANNES 5 feuilles dont 2 vides et une colonne ` COUT PIECES` à espace initial ; VentesAgence 47 lignes (2–48), zone A1:G51, colonne G vide.

## 4. La vérité terrain

Dossier `tests/verite-terrain/`, avec son `LISEZ-MOI.md`. Un gabarit se remplit **à la main, classeur ouvert, avant de lire la fiche du piège** : sinon la mesure est circulaire (décision 28).

| Gabarit | État |
|---|---|
| `_exemple.json` | Rempli, sur un classeur **imaginaire** (ne souffle aucune réponse). |
| `VentesAgence.json` | Rempli, commité. Colonnes lues A→F, écart tranché le 08/12/2026 (décision 27). |
| `01-titre-et-commentaire.json` | Rempli par l'utilisateur — **modifié, non commité**. |
| `05-nombres-en-texte.json` | Rempli par l'utilisateur — **modifié, non commité**. |
| `06-sous-totaux-au-milieu.json` | Rempli par l'utilisateur — **modifié, non commité**. |
| `MASSE SALARIALE.json` | Vide : `redige_par`, `redige_le`, `feuille`, `ligne_entete`, `colonnes`. |
| `MENAGER POUR TCD-.json` | Vide : mêmes champs. |
| `PANNES.json` | Vide : mêmes champs sauf `feuille` (5 feuilles dans le classeur). |

## 5. Où en est la phase 0

Dernière exécution de `.venv/Scripts/python scripts/etat_phase0.py` (08/12/2026) → **code de sortie 1** :

```
[OK  ] Kit de départ : 10 classeur(s) sur 10
[MANQUE] Fichiers réels : 4 déposé(s) (minimum 5) ; total 14 (minimum 15)
        ! SALARIES POUR TCD-.xls : openpyxl ne lit pas le format 97-2003 — déposé mais non compté
[OK  ] Fiches des fichiers réels : 4 fiche(s) pour 4 classeur(s)
[OK  ] Vérité terrain : 4 gabarit(s) rempli(s) sur 3 demandés, dont 1 sur un fichier réel
Phase 0 non close : 1 point(s) bloquant(s).
  - Il manque 1 fichier(s) réel(s) pour atteindre le minimum de 5.
```

Suite de tests, relancée le 09/12/2026 : `.venv/Scripts/python -m unittest discover -s tests -v` → `Ran 47 tests in 32.734s / OK`.

**Blocage unique** : le cinquième classeur réel lisible. Tant qu'il manque, la phase 1 reste gelée (décision 24) : aucun code de détection avant la clôture.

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
- `AGENT.md` §8 : `RESUME.md` ne cite **aucun hash de commit fixe** ; on écrit `git log -1 --oneline`, et « voir la page Actions » pour la CI. Seul le journal des sessions cite des hashes, car ils racontent un événement passé.

## 7. Historique des sessions

| Date | Ce qui a été fait |
|---|---|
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

## 8. Prochaine action

1. **Convertir `SALARIES POUR TCD-.xls` en `.xlsx` depuis Excel** — étapes exactes dans `corpus/phase-0/fichiers-utilisateur/LISEZ-MOI.md`, section « Convertir un classeur 97-2003 ». Même dossier, même nom, seule l'extension change ; fermer Excel ensuite.
2. **Écrire sa fiche** `corpus/phase-0/fichiers-utilisateur/SALARIES POUR TCD-.md` (le piège, ce que l'application devrait répondre) : sans elle, le contrôle passe en `[MANQUE]` sur les fiches et sort encore en 1.
3. Remplir les trois gabarits réels encore vides, à la main et classeur ouvert, **avant** de relancer l'inventaire.
4. Vérifier : `.venv/Scripts/python scripts/etat_phase0.py; echo "CODE=$?"` doit sortir en **0**.
5. Alors seulement, ouvrir la phase 1 par **T1.1** (détection de zone et de ligne d'en-tête), mesurée contre la vérité terrain.

Rappel du seuil de mesure : 5 fichiers réels suffisent à clore la phase 0, mais 15 sont demandés avant de déclarer la détection de phase 1 bonne (décision 16).

## 9. Ce qui est modifié et non commité (au 09/12/2026)

```
 M tests/verite-terrain/01-titre-et-commentaire.json   (rempli par l'utilisateur)
 M tests/verite-terrain/05-nombres-en-texte.json      (rempli par l'utilisateur)
 M tests/verite-terrain/06-sous-totaux-au-milieu.json (rempli par l'utilisateur)
```

Ces trois fichiers appartiennent à l'utilisateur : ne pas les committer sans demande explicite (`AGENT.md` §3).

## 10. Vérifier soi-même, sans me croire

```
.venv/Scripts/python -m unittest discover -s tests -v
.venv/Scripts/python scripts/etat_phase0.py; echo "CODE=$?"
.venv/Scripts/python scripts/inventaire.py --dossier corpus/phase-0/fichiers-utilisateur --sortie rapports/inventaire.md
.venv/Scripts/python scripts/comparer_verite_terrain.py --rapport rapports/inventaire-kit.md
```

Chaque commande dit ce qu'elle a trouvé et sort avec un code : `0` accord ou phase close, `1` écart ou point bloquant, `2` incomplet. Ces rapports vont dans `rapports/`, qui n'est pas versionné.
