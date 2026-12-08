# MENAGER POUR TCD-.xlsx

Faits mesurés le 08/12/2026 par `scripts/inventaire.py` et par lecture directe du classeur.
Aucune valeur n'est déduite : ce qui n'a pas été mesuré est écrit comme incertain.

- **Feuille à importer :** saisie (seule feuille)
- **Ligne d'en-tête :** 1
- **Lignes de données attendues :** 14 (lignes 2 à 15)
- **Feuilles du classeur :** saisie (zone A1:F15)

## Le piège

C'est le piège inverse des autres fichiers : rien n'est cassé. Le nom du fichier annonce une
source de tableau croisé dynamique (« POUR TCD »), mais la feuille ne contient **aucun TCD,
aucun sous-total, aucune ligne de total** : 14 lignes de données pleines, 0 alerte à l'inventaire.
Chercher une synthèse à exclure ferait perdre du temps ; il n'y en a pas.

Le vrai piège est la colonne **Marge** : elle est calculée par formule, `=+D2-E2` puis la même
sur les 14 lignes, et chaque formule porte une valeur enregistrée par Excel. Ces valeurs sont
cohérentes sur les 14 lignes : Marge = CA − Charges partout, mesuré, aucune exception.

Recalculer Marge donnerait exactement le même résultat ici — et c'est ce qui rend l'erreur
invisible : le jour où une formule n'a pas de valeur enregistrée, un recalcul silencieux
donnerait un chiffre que le fichier ne contient pas. L'inventaire ne signale ici aucune formule
sans valeur ; il ne peut donc pas prouver que l'application se comporte bien sur ce cas.

## Ce que l'application doit répondre

- Lire l'en-tête en ligne 1, retenir **14 lignes**, n'en exclure aucune.
- Utiliser la **valeur enregistrée** de Marge, et **dire que la colonne est calculée** par
  formule : un chiffre calculé par Excel n'est pas un chiffre saisi.
- **Ne pas recalculer** Marge, même quand le résultat serait identique.
- Ne rien chercher de type tableau croisé : il n'y en a pas.
- Donner les 4 secteurs et 3 sections tels quels, sans les regrouper.

## Anomalies mesurées dans le fichier

- aucune anomalie structurelle : 0 alerte à l'inventaire, aucune cellule vide, aucun doublon
- 14 formules en colonne F (`=+D2-E2` … `=+D15-E15`), toutes avec une valeur enregistrée
- Marge = CA − Charges vérifié sur les 14 lignes, sans exception
- types mesurés : Vendeurs, Secteur, Section = texte ; CA, Charges, Marge = entier
- 14 vendeurs distincts, 4 secteurs, 3 sections

## Ce qui compte pour la validation

- **14 lignes retenues**, en-tête en ligne 1, aucune exclusion.
- Marge affichée comme **colonne calculée**, avec la valeur du fichier, pas un recalcul.
- Aucune synthèse inventée, aucun regroupement de secteurs ou de sections.
