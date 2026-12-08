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

## 10. Formats non lus

`openpyxl` ne lit ni `.xls` (format 97-2003) ni `.csv`, alors que la spécification (§3.1) les met dans le périmètre. L'inventaire les signale comme « non lus » au lieu de planter.

**Décision** : le support de ces formats sera tranché en phase 1, avec votre accord, car il demande une dépendance supplémentaire. Phase 0 : `.xlsx` et `.xlsm` uniquement.

## 11. Gabarit de vérité terrain (T0.2)

Le JSON n'accepte pas de commentaires. Le gabarit utilisera une clé `_note` pour les explications, et un fichier `LISEZ-MOI.md` à côté pour l'exemple commenté.
