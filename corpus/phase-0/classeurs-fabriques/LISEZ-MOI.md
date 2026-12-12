# Dix classeurs d'épreuve, fabriqués

Ces classeurs sont **inventés**. Ils ne viennent pas de vous et ne comptent pas
comme les fichiers réels de la décision 16 (`etat_phase0.py` compte toujours
5 fichiers réels sur 15).

Ils vivent dans ce dossier, séparé du kit et du dossier surveillé, parce que
la détection a besoin de pièges connus pour être éprouvée. Chaque fichier porte
dans ses propriétés la phrase qui dit d'où il vient.

Régénérer les dix fichiers, depuis la racine du dépôt :

```
.venv/Scripts/python scripts/generer_classeurs.py
```

La graine est fixe : deux exécutions donnent les mêmes valeurs. Les fichiers
sont ignorés par Git ; seule cette notice est versionnée.

| Fichier | Piège visé |
|---|---|
| `11-ventes-titre-et-date-texte.xlsx` | titre fusionné, dates en texte, ligne TOTAL |
| `12-effectifs-deux-niveaux.xlsx` | en-tête sur deux niveaux, fusions |
| `13-stock-fusions-et-lignes-vides.xlsx` | famille fusionnée, ligne vide entre blocs |
| `14-clients-dates-ambigues.xlsx` | dates ambiguës, montants texte et nombres mêlés |
| `15-notes-sous-totaux-au-milieu.xlsx` | moyennes au milieu du tableau, en-tête décalé |
| `16-commandes-plusieurs-feuilles.xlsx` | trois feuilles dont une vide et une synthèse |
| `17-salaries-doublons-et-casse.xlsx` | doublons avec casse, accent et espace |
| `18-budget-colonnes-creuses.xlsx` | colonne vide au milieu, sans intitulé |
| `19-mesures-formules-sans-valeur.xlsx` | totaux en formules sans valeur calculée |
| `20-interventions-sous-total.xlsx` | sous-total au milieu, TOTAL en formule, durées en texte |

Mesurer la détection sur ce dossier :

```
.venv/Scripts/python scripts/mesurer_detection.py --dossier corpus/phase-0/classeurs-fabriques
.venv/Scripts/python scripts/inventaire.py --dossier corpus/phase-0/classeurs-fabriques --sortie rapports/inventaire-fabriques.md
```

Chaque fichier a son gabarit de vérité terrain dans `tests/verite-terrain/`
(`11-…json` à `20-…json`), rempli d'après ce script et non d'après la sortie du
détecteur : la mesure sort en code 0 et compare le détecteur à ce que le script
a écrit.
