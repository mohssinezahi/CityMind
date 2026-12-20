# Rapports expérimentaux de référence

Ces fichiers proviennent de l’exécution réelle de `python -m scripts.evaluate` sur les données synthétiques déterministes d’origine, graine 354. Ils ne suivent pas automatiquement les modifications de la base interactive.

| Fichier | Contenu |
|---|---|
| `knn.csv` | 20 combinaisons K/mesure, évaluées uniquement sur validation |
| `alpha.csv` | Cinq poids hybrides, évalués uniquement sur validation |
| `comparison.csv` | 14 variantes sur test, erreurs de notes et métriques de classement |
| `groups.csv` | Diagnostics de satisfaction prédite pour les trois archétypes, λ = 0 / 0,5 / 1 |
| `settings.json` | Graine, effectifs des partitions, paramètres sélectionnés et paramètres fixes |

Les cellules MAE/RMSE vides pour cascade et mélange sont intentionnelles : ces stratégies définissent des listes et ne fournissent pas une prédiction de note calibrée propre à leur ordre. Elles sont évaluées en classement.

Le fichier de groupe utilise le modèle final entraîné sur 420 notes, trois étapes, 12 candidats au maximum, 8 km de distance totale, 4 km par tronçon et 360 minutes. Les poids sont satisfaction 1, diversité 0,25, distance 0,2 ; la vitesse est 4,5 km/h ; aucun départ n’est imposé. Ces chiffres sont des préférences prédites, pas des avis de participants après une sortie.

Versions exactes vérifiées : `../requirements-lock.txt`. Méthodologie et limites : `../README.md`, `../docs/algorithms.md`, `../docs/model_limitations.md`.
