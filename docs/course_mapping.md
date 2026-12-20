# Correspondance avec le périmètre M354 fourni

## Règle d’attribution

La demande fournit une liste de concepts M354, mais pas le support de cours complet. **A** signifie « explicitement cité dans le périmètre fourni », et non « vérifié sur un syllabus externe ». **B** désigne une convention d’implémentation, une mesure d’évaluation ou une extension d’ingénierie CITYMIND. Les formulations exactes des modèles peuvent différer d’un support pédagogique qui n’a pas été joint.

Tous les chemins sont relatifs à la racine du projet. Les tests se lancent avec `pytest -q`. Les formules utilisent Ω pour les observations, C pour les dimensions communes et `s` pour une similarité.

## A — Concepts cités dans le périmètre du cours

| Concept théorique | Formule / méthode | Implémentation Python et fichier | Page de démonstration | Test associé |
|---|---|---|---|---|
| Matrice utilisateur–item | R_ui = note si (u,i)∈Ω, absence sinon | `interaction_matrix`, `src/recommender/base.py` : pivot avec NaN | Laboratoire → Matrice et voisinage | `test_collaborative.py::test_user_formula_and_missing`, `test_data.py::test_demo_reproducible_and_sparse` |
| Similarité cosinus | Σ_C a_j b_j / (||a_C|| ||b_C||) | `similarity`, `src/recommender/similarity.py` | Laboratoire → Matrice et voisinage | `test_collaborative.py::test_similarities` |
| Corrélation de Pearson | Cosinus des notes centrées par les moyennes observées des utilisateurs | `similarity(metric='pearson')`, même fichier | Recommandations → Collaboratif utilisateurs | `test_collaborative.py::test_similarities` |
| Distance euclidienne | d₂ = sqrt(Σ_C (a_j−b_j)²), s = 1/(1+d₂) | `similarity(metric='euclidean')`, même fichier | Recommandations et validation K | `test_collaborative.py::test_similarities` |
| Distance Manhattan | d₁ = Σ_C abs(a_j−b_j), s = 1/(1+d₁) | `similarity(metric='manhattan')`, même fichier | Recommandations et validation K | `test_collaborative.py::test_similarities` |
| Jaccard, option implicite | card(A∩B) / card(A∪B) pour lieux notés ≥4 | `jaccard`, même fichier | Laboratoire → Matrice et voisinage | `test_collaborative.py::test_similarities` |
| K plus proches voisins | Top K des similarités positives ≥ seuil | `select_neighbors`, `src/recommender/knn.py` | Recommandations et Laboratoire | `test_collaborative.py::test_similarities`, `test_evaluation.py::test_split_no_leakage_and_validation` |
| Filtrage collaboratif utilisateurs | r̂_ui = Σ_v s_uv r_vi / Σ_v s_uv | `UserBasedCF.predict_details`, `src/recommender/user_based.py` | Recommandations → Collaboratif utilisateurs | `test_collaborative.py::test_user_formula_and_missing` |
| Filtrage collaboratif items | r̂_ui = Σ_j s_ij r_uj / Σ_j s_ij | `ItemBasedCF.predict_details`, `src/recommender/item_based.py` | Recommandations → Collaboratif lieux ; matrice item–item | `test_collaborative.py::test_item_formula` |
| Facteurs latents, FunkSVD | r̂_ui = p_uᵀq_i ; SGD sur Σ_Ω e_ui² avec régularisation | `FunkSVD.fit/predict`, `src/recommender/funk_svd.py` | Recommandations → FunkSVD ; Laboratoire → Facteurs latents | `test_factorization.py::test_training_reproducibility_and_cold_start`, `test_factorization.py::test_missing_cells_not_optimized_as_zero` |
| Factorisation non négative | R≈PQ, P,Q≥0 ; optimisation masquée | `MaskedNMF.fit/predict`, `src/recommender/nmf.py` | Recommandations → NMF ; Laboratoire → Facteurs latents | Mêmes tests de factorisation, avec assertions de non-négativité et de masque |
| TF-IDF | tf(t,d) × idf(t), normalisation L2 | `ContentBased.__init__`, `src/recommender/content_based.py`, `TfidfVectorizer` | Laboratoire → Représentation du contenu | `test_content_hybrid.py::test_content_cold_start_and_vectors` |
| Cosinus / Euclide pour le contenu | cos(p,x), alternative 1−||p_normalisé−x_normalisé||₂/2 | `ContentBased.content_similarity`, même fichier | Recommandations → Contenu TF-IDF | `test_content_hybrid.py::test_content_cold_start_and_vectors` |
| Apprentissage supervisé | Ridge : min_w norme(y−Xw−b)² + α norme(w)² | `SupervisedContent`, `src/recommender/supervised.py` | Recommandations → Régression Ridge ; Évaluation | `test_content_hybrid.py::test_supervised_oof_and_leave_one_out`, `test_evaluation.py::test_full_experiment_never_fits_test_interactions` |
| Hybride pondéré | S = α S_CF + (1−α) S_CB | `HybridRecommender.score`, `src/recommender/hybrid.py` | Recommandations ; Laboratoire → Sept hybrides | `test_content_hybrid.py::test_weighted_and_switching`, `test_edge_cases.py::test_new_catalog_item_and_unreliable_neighbors` |
| Hybride à commutation | CF si historique et voisins exploitables ; CB sinon | `HybridRecommender.score(strategy='switching')`, même fichier | Recommandations ; Itinéraire de groupe | `test_content_hybrid.py::test_weighted_and_switching`, `test_edge_cases.py::test_empty_history_all_models_finite` |
| Hybride en cascade | Top candidats CF → tri CB sur ces candidats | `HybridRecommender.rank(strategy='cascade')`, même fichier | Recommandations → Cascade, candidats intermédiaires | `test_content_hybrid.py::test_all_hybrids_work[cascade]` |
| Hybride mixte | Alternance dédupliquée des listes CF et CB | `HybridRecommender.rank(strategy='mixed')`, même fichier | Recommandations → Mélange, colonne Origine | `test_content_hybrid.py::test_all_hybrids_work[mixed]` |
| Combinaison de caractéristiques | Ridge([contenu ; statistiques collaboratives]) | `SupervisedContent(mode='combination')`, `src/recommender/supervised.py` | Recommandations / Laboratoire → Sept hybrides | `test_content_hybrid.py::test_all_hybrids_work[combination]`, `test_content_hybrid.py::test_supervised_oof_and_leave_one_out` |
| Augmentation de caractéristiques | Ridge([contenu ; r̂_CF hors pli]) | `SupervisedContent(mode='augmentation')`, même fichier | Laboratoire → Sept hybrides, prédictions hors pli | `test_content_hybrid.py::test_all_hybrids_work[augmentation]`, `test_edge_cases.py::test_oof_prediction_independent_of_own_label` |
| Méta-niveau | Modèle de contenu → vecteur utilisateur → voisins dans cet espace → agrégation de notes | `HybridRecommender.meta_neighbors/score(strategy='meta')`, `src/recommender/hybrid.py` | Laboratoire → Sept hybrides, voisins de profils | `test_content_hybrid.py::test_all_hybrids_work[meta]` |

Les définitions mathématiques détaillées et les conventions numériques figurent dans [algorithms.md](algorithms.md).

## B — Extensions et conventions CITYMIND

| Extension | Formule / choix | Fichier / point d’entrée | Démonstration | Vérification |
|---|---|---|---|---|
| Gestion explicite des absences et du froid | Ω observé ; min 2 co-notes ; replis hiérarchiques | `base.py`, `similarity.py`, `content_based.py`, `hybrid.py` | Recommandations avec un nouveau profil | `test_edge_cases.py::test_empty_history_all_models_finite`, `test_edge_cases.py::test_new_catalog_item_and_unreliable_neighbors` |
| Profil signé avec aversions | Profil explicite + moyenne((r−3)/2 × vecteur lieu) | `content_based.py::ContentBased.fit` | Profils ; représentation du contenu | `test_content_hybrid.py::test_content_cold_start_and_vectors` |
| Calibration conventionnelle des scores | CF : (r̂−1)/4 ; contenu : 0,65 similarité + 0,35 catégorie | `content_based.py`, `hybrid.py` | Décomposition des recommandations | `test_content_hybrid.py::test_weighted_and_switching` |
| Validation et absence de fuite | Train/val/test par utilisateur, OOF internes, statistiques sans cible | `evaluation/validation.py`, `recommender/supervised.py` | Évaluation | `test_evaluation.py::test_full_experiment_never_fits_test_interactions`, `test_edge_cases.py::test_oof_prediction_independent_of_own_label` |
| Choix de K, mesure et alpha | Argmin RMSE validation sur grilles explicites | `evaluation/comparison.py::tune_knn/tune_alpha` | Évaluation → validation | `test_evaluation.py::test_split_no_leakage_and_validation` |
| Satisfaction de parcours | S_m = moyenne_i∈T préférence(m,i) | `group/group_satisfaction.py` | Itinéraire de groupe | `test_group_routes.py::test_fairness` |
| Compromis équitable | (1−λ) moyenne(S_m) + λ min(S_m) | Même fichier | Itinéraire → réglage λ | `test_group_routes.py::test_fairness` |
| Indicateurs de dispersion / Jain | std population, max−min, (Σs)²/(nΣs²) | `group_satisfaction.py`, `fairness.py` | Graphiques individuels et évaluation groupe | `test_group_routes.py::test_fairness` |
| Diversité du parcours | 0,5 couverture catégories + 0,5 dissimilarité TF-IDF | `group/diversity.py::diversity` | Alternatives d’itinéraire | `test_group_routes.py::test_routes_feasible_unique_and_reproducible` |
| Distance Haversine | 2R asin(sqrt(sin²(Δφ/2)+cosφ₁cosφ₂sin²(Δλ/2))) | `group/route_optimizer.py::haversine` | Carte et distances des tronçons | `test_group_routes.py::test_haversine` |
| Optimisation combinatoire | Max w_sat S_group + w_div D − w_dist distance/limite | `route_optimizer.py::_search/optimize_routes` | Trois itinéraires et explications | `test_edge_cases.py::test_route_matches_independent_permutation_oracle` |
| Contraintes et alternatives séparées | 3/4 lieux uniques, limites distance/temps, assouplissement explicite | `route_optimizer.py::RouteConfig/optimize_routes` | Diagnostic d’infaisabilité | `test_group_routes.py::test_routes_feasible_unique_and_reproducible`, test oracle ci-dessus |
| MAE et RMSE | mean(abs(e)), sqrt(mean(e²)) | `evaluation/metrics.py::rating_metrics` | Évaluation | `test_evaluation.py::test_metrics_known_answers` |
| Précision, rappel, F1 @K | hits/K, hits/relevants, moyenne harmonique par utilisateur | `evaluation/metrics.py::ranking_metrics` | Évaluation | `test_evaluation.py::test_metrics_known_answers` |
| Couverture et diversité intra-liste | Union recommandations / catalogue ; mean(1−cos) | `evaluation/comparison.py`, `metrics.py` | Évaluation | `test_evaluation.py::test_full_experiment_never_fits_test_interactions` |
| Données synthétiques reproductibles | 30 profils, 35 lieux, 480 notes, graine 354 | `data/demo.py` | Accueil / catalogue | `test_data.py::test_demo_reproducible_and_sparse` |
| Imports validés et persistance | Schémas, références, transaction SQLite | `data/validation.py`, `loader.py`, `database.py` | Profils / catalogue | `test_data.py::test_validation_and_atomic_storage`, `test_edge_cases.py::test_bundle_csv_loads` |
| Interface française et explications | Widgets, tableaux de contributions, matrices et graphiques | `src/ui/*.py`, `app.py` | Sept pages | `test_ui.py::test_all_pages_launch`, `test_ui.py::test_route_and_recommendation_algorithms`, `test_ui.py::test_algorithm_tabs`, `test_ui.py::test_group_profile_and_rating_persist` |

## Questions de soutenance

**Pourquoi ne pas mettre zéro dans les cases vides ?** Parce qu’une absence d’information n’est pas une note négative. Les similarités filtrent les co-observations, SGD ne parcourt que Ω et NMF masque le résidu.

**Pourquoi Ridge ne reçoit-elle pas le profil historique complet en entraînement ?** Parce que ce profil pourrait contenir la note même que l’on cherche à prédire. Les caractéristiques de base sont explicites ; les caractéristiques dépendantes des cibles sont calculées sans la ligne cible ou hors pli.

**En quoi méta-niveau et augmentation diffèrent-ils ?** L’augmentation transmet une prédiction scalaire à une seconde régression. Le méta-niveau transmet une représentation utilisateur apprise et construit un voisinage dans cet espace.

**Où réside l’innovation de CITYMIND ?** Dans l’optimisation d’une combinaison de lieux avec satisfaction minimale, diversité et déplacement, ainsi que dans l’explication du compromis de groupe. Ces éléments sont des extensions, pas des concepts attribués sans preuve au cours.

**L’itinéraire est-il globalement optimal ?** L’énumération est exacte sur le pool choisi ; la sélection de ce pool est heuristique. Les distances ne sont pas routières et les satisfactions sont des prédictions. Ces limites doivent accompagner toute démonstration.
