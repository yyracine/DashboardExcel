
# Plan de développement — Générateur de Dashboard Excel

*Extrait de la spécification (section 8). Chaque phase se lit ainsi : « Commencer par » donne les trois premières tâches dans un ordre imposé, la liste cochable donne le reste, et « La phase est validée quand » donne les conditions de sortie. Les identifiants `T…` servent de référence dans les échanges avec un développeur.*

---

## Ordre de développement

Chaque phase est une liste de tâches concrètes, cochables et estimées. Trois règles d'exécution s'appliquent à toutes les phases :

- **Ordre imposé au démarrage.** La sous-section « Commencer par » donne les trois premières tâches, dans cet ordre. Ne pas les inverser : elles sont choisies pour débloquer le reste ou pour tester tôt le risque le plus fort.
- **Une phase n'est validée que sur le corpus entier**, jamais sur un seul fichier bien propre.
- **Si une tâche dépasse le double de son estimation**, on la découpe plutôt que de la continuer.

Les identifiants de tâches (`T0.1`, `T1.4`…) servent de référence dans les échanges avec un développeur.

### Phase 0 — Socle et corpus de test (1 semaine)

**Commencer par :**

1. **T0.1** — Rassembler 15 à 20 fichiers Excel réels et difficiles (les siens, ceux de proches, des exports d'outils). Sans ce corpus, tout le reste est une démonstration, pas un produit.
2. **T0.2** — Écrire à la main la « vérité terrain » de 3 fichiers : quelle ligne est l'en-tête, quels types pour chaque colonne, quelles lignes doivent être exclues.
3. **T0.3** — Monter le squelette technique (backend, frontend, stockage local) et le script qui passe le corpus en revue.

**Tâches :**

- [ ] **T0.1** Rassembler les fichiers, les anonymiser si nécessaire, vérifier qu'on a le droit de les utiliser.
- [ ] **T0.2** Rédiger une fiche par fichier : le piège qu'il contient, ce que l'application devrait répondre.
- [ ] **T0.3** Écrire la vérité terrain de 3 fichiers (en-tête attendu, types attendus, lignes à exclure).
- [ ] **T0.4** Créer le backend minimal et un point de contrôle `/health`.
- [ ] **T0.5** Créer le frontend minimal avec une page qui appelle `/health`.
- [ ] **T0.6** Écrire le script d'inventaire du corpus : pour chaque fichier, afficher feuilles, dimensions, suspicions (lignes vides, en-têtes décalés).
- [ ] **T0.7** Mettre le dépôt en place avec un test automatisé minimal qui tourne à chaque envoi de code.

**La phase est validée quand :**

- Le corpus compte au moins 15 fichiers, chacun avec sa fiche.
- 3 fichiers ont une vérité terrain écrite à la main.
- Le script d'inventaire s'exécute sur les 15 fichiers sans plantage et produit un rapport lisible.
- L'application démarre et affiche une page qui répond.

### Phase 1 — Import, détection et validation des colonnes (3 à 4 semaines)

**Commencer par :**

1. **T1.1** — L'algorithme de détection de zone et de ligne d'en-tête, mesuré immédiatement contre la vérité terrain des 3 fichiers. C'est le cœur du produit.
2. **T1.2** — Le profilage d'une seule colonne (type, complétude, cardinalité, valeurs fautives), couvert par des tests unitaires.
3. **T1.3** — Le schéma du contrat de dataset et sa sauvegarde : tout le reste du parcours en dépend.

**Tâches :**

- [ ] **T1.4** Import du fichier et liste des feuilles, avec gestion des erreurs : fichier protégé, corrompu, trop volumineux (E1).
- [ ] **T1.5** Détection et signalement des lignes vides, des lignes de totaux et des colonnes vides.
- [ ] **T1.6** Écran de choix de feuille et de correction manuelle de la zone (E2), avec encadré de confiance.
- [ ] **T1.7** Gestion des dates : numéros de série Excel, et question explicite à l'utilisateur en cas d'ambiguïté jour/mois.
- [ ] **T1.8** Écran de validation des colonnes (E3) : intitulé, type, rôle, badge de confiance, alertes.
- [ ] **T1.9** Recalcul immédiat du profil au changement de type, avec la liste des valeurs qui ne passent pas.
- [ ] **T1.10** Règles bloquantes et messages qui expliquent quoi corriger, plutôt qu'un simple bouton grisé.
- [ ] **T1.11** Persistance et versionnement du contrat de dataset.
- [ ] **T1.12** Exclusion de lignes par l'utilisateur.
- [ ] **T1.13** Script de test de bout en bout : import → détection → profilage → contrat, sur tout le corpus.

**La phase est validée quand :**

- Les critères **A1 à A9** du §9 passent sur le corpus.
- Aucun fichier du corpus ne provoque d'erreur non gérée.
- On mesure et note le **taux de validation sans correction manuelle** : c'est l'indicateur de qualité du profilage, il doit être suivi dès cette phase.

### Phase 2 — Requêtes et visualisations (3 semaines)

**Commencer par :**

1. **T2.1** — Charger le dataset validé dans DuckDB et vérifier une somme et une moyenne contre un calcul manuel. Sans ce contrôle, tous les graphiques suivants sont invérifiables.
2. **T2.2** — La traduction d'une requête JSON en SQL paramétré, avec des tests sur des noms de colonnes piégés (apostrophes, guillemets, `--`).
3. **T2.3** — L'écran de requête en version minimale : une dimension, une mesure, un aperçu. Les filtres viennent ensuite.

**Tâches :**

- [ ] **T2.4** Filtres : opérateurs de comparaison, « contient », « entre », dates entre deux bornes (E4).
- [ ] **T2.5** Deuxième dimension, axe temporel et granularité (jour, mois, trimestre).
- [ ] **T2.6** Aperçu du résultat (20 lignes + nombre de lignes) et message « Aucun résultat avec ces critères ».
- [ ] **T2.7** Les quatre rendus : chiffre clé, barres, courbe, tableau (E5).
- [ ] **T2.8** Règles de suggestion de rendu (table du §F7) et possibilité de changer.
- [ ] **T2.9** Top N + « Autres » au-delà de 15 catégories.
- [ ] **T2.10** Persistance des requêtes et du rendu choisi.
- [ ] **T2.11** Performance : aperçu rafraîchi en moins de 2 secondes sur 50 000 lignes.

**La phase est validée quand :**

- Les critères **B1 à B7** du §9 passent.
- Les résultats de 3 requêtes de contrôle correspondent à un calcul manuel sur 3 fichiers du corpus.
- Aucune requête de l'interface ne peut être détournée par un nom de colonne piégé.

### Phase 3 — Texte d'analyse, assemblage et PDF (3 semaines)

**Commencer par :**

1. **T3.1** — Le dictionnaire de faits : sa structure et son calcul, figés avant toute rédaction. C'est la pièce qui rend les textes vérifiables.
2. **T3.2** — La page d'impression d'un seul bloc et son export PDF. On teste tôt le risque le plus ingrat, plutôt que de le découvrir à la fin.
3. **T3.3** — Le garde-fou de rédaction : toute phrase contenant un nombre absent du dictionnaire de faits est rejetée automatiquement.

**Tâches :**

- [ ] **T3.4** Rédaction des 2 à 5 phrases par bloc, exclusivement à partir du dictionnaire de faits.
- [ ] **T3.5** Écran d'assemblage (E7) : glisser-déposer, titre, sous-titre, taille des blocs.
- [ ] **T3.6** Masquer ou réécrire un commentaire.
- [ ] **T3.7** Écran d'export (E8) en PDF : options, génération, historique, gestion de l'échec.
- [ ] **T3.8** En-tête de l'export : titre, date de génération, fichier source, période couverte.
- [ ] **T3.9** Sauts de page maîtrisés et graphiques nets (vectoriel ou double résolution).
- [ ] **T3.10** Traçabilité : cliquer sur un chiffre du dashboard affiche la requête et les faits dont il provient.

**La phase est validée quand :**

- Les critères **C1 à C5** du §9 passent.
- Un contrôle automatisé confirme qu'aucun nombre d'un export n'est absent du dictionnaire de faits de son bloc.
- Un dashboard de 8 blocs s'exporte en PDF sans bloc coupé, relu à l'œil sur au moins 3 fichiers.

### Phase 4 — Word et suggestions de requêtes (2 à 3 semaines)

**Commencer par :**

1. **T4.1** — L'export Word d'un seul bloc (un vrai tableau et une image) : on valide la faisabilité avant d'y consacrer la phase.
2. **T4.2** — Les cinq règles de suggestion déterministes du §F6, avec un test sur le corpus.
3. **T4.3** — L'écran de suggestions (E6) : accepter, ignorer, prévisualiser.

**Tâches :**

- [ ] **T4.4** Export Word multi-blocs : ordre, titres, commentaires, pagination.
- [ ] **T4.5** Comparaison PDF / Word : mêmes chiffres, mêmes textes, même ordre.
- [ ] **T4.6** Mémorisation des suggestions ignorées, qui ne sont plus re-proposées.
- [ ] **T4.7** Parcours complet de bout en bout sur 3 fichiers du corpus, chronométré.

**La phase est validée quand :**

- Les critères **D1 à D4** du §9 passent.
- Le parcours complet décrit au §1 est réalisé sans aide, en moins de 15 minutes, sur un fichier que l'utilisateur ne connaît pas.

### Phase 5 — Réutilisation et durcissement (2 semaines)

**Commencer par :**

1. **T5.1** — Le test de charge sur 100 000 lignes, qui révèle les vrais goulots d'étranglement.
2. **T5.2** — La réutilisation d'un contrat de dataset sur un fichier de même structure.
3. **T5.3** — La revue systématique de tous les messages d'erreur, pour qu'aucune trace technique n'atteigne l'utilisateur.

**Tâches :**

- [ ] **T5.4** Accessibilité de base : contraste, navigation au clavier, libellés des champs.
- [ ] **T5.5** Suppression par l'utilisateur du fichier source et des exports.
- [ ] **T5.6** Recette complète des 28 critères du §9, avec le résultat noté pour chacun.
- [ ] **T5.7** Passe de relecture des textes de l'interface en français.

**La phase est validée quand :**

- Les critères **E1 à E3** du §9 passent.
- Les 28 critères d'acceptation sont repassés au vert sur le corpus, sans exception connue.
- Un fichier de 100 000 lignes traverse le parcours complet sans écran inutilisable ni attente de plus de 15 secondes à l'analyse initiale.

**Durée totale réaliste : 3 à 4 mois** pour une personne, davantage si l'équipe est junior ou si le périmètre de la phase 1 s'élargit. La phase 1 est celle qui doit être la plus soignée : c'est elle qui détermine la qualité perçue de tout le produit.