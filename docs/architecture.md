# Architecture et circulation des données

## Application locale

`app.py` configure Streamlit et propose deux niveaux de navigation : un parcours grand public par défaut et un espace académique optionnel conservant les sept pages détaillées. `home.py`, `explore.py`, `people.py` et `outing.py` gèrent le parcours courant. `design.py` et `assets/` centralisent les styles, illustrations vectorielles locales et composants. Tous les textes de données insérés en HTML sont échappés.

`outing.py` transforme les choix de rythme, durée et esprit de groupe en un `RouteConfig` du moteur existant, sans dupliquer les algorithmes. Les étapes du formulaire, la dernière recherche et les lieux gardés dans « Mes envies » sont en état de session. Seuls les profils, groupes, lieux et avis sont persistés en base. Les paramètres techniques restent dans les pages académiques.

`route_visual.py` dessine l’aperçu du parcours sans fond de carte ni requête réseau. Une projection plane locale, corrigée par le cosinus de la latitude de référence, conserve les proportions de la petite zone urbaine. Les points suivent l’ordre de visite ; le point 0 représente un départ explicite. Cet aperçu ne remplace pas le calcul Haversine utilisé par l’optimiseur. La carte distante est créée seulement lorsque l’utilisateur choisit « Carte en ligne », évitant un écran vide par défaut si le fond distant ne charge pas.

Les calculs métier ne dépendent pas de Streamlit : les tests et le script expérimental les exécutent directement. Pandas et NumPy portent les tableaux ; scikit-learn fournit TF-IDF et Ridge. Les factorisations sont implémentées explicitement, sans bibliothèque de recommandation opaque.

```mermaid
flowchart TD
    A[CSV synthétiques ou imports] --> B[Validation des schémas et références]
    B --> C[(SQLite locale)]
    C --> D[Préférences et notes autorisées]
    D --> E[CF utilisateurs / lieux]
    D --> F[TF-IDF et profils]
    D --> G[FunkSVD / NMF]
    E --> H[Sept hybrides]
    F --> H
    H --> I[Matrice membre × lieu]
    I --> J[Pool de candidats et recherche exhaustive]
    J --> K[Trois itinéraires et explications]
    D --> L[Partitions entraînement / validation / test]
    L --> M[Métriques et sélection des paramètres]
```

Les factorisations sont des modèles individuels comparables au socle hybride ; elles ne sont pas injectées implicitement dans la pondération principale. Le CF principal de cette pondération est le modèle utilisateurs.

## Stockage

SQLite contient `users`, `places`, `ratings`, `groups`. Des clés SQL structurées indexent les identifiants ; les autres attributs sont stockés dans un JSON validé, afin de conserver un schéma académique lisible sans multiplier les migrations. La paire `(user_id, place_id)` est unique. Les notes ont des références étrangères vers utilisateurs et lieux. Un groupe stocke une liste d’identifiants validés.

`Database.replace` valide les trois tables avant la transaction. Les notes sont retirées avant les lieux/profils, puis les tables sont réinsérées dans l’ordre des dépendances. Toutes ces opérations sont atomiques. Les groupes sont conservés et leurs membres devenus inconnus retirés. Une note saisie dans l’interface remplace la note antérieure de la même paire ; ce n’est pas un journal multi-évaluations.

Le chemin par défaut est `data/citymind.sqlite`. `CITYMIND_DB` peut sélectionner une autre base, notamment pour les tests isolés. Au premier accès d’une base vide, le générateur initialise les trois tables et le groupe de démonstration. Les CSV restent des artefacts reproductibles et ne sont pas réimportés à chaque clic.

## Modèles et caches

`RatingModel` centralise le pivot NaN, les moyennes de repli et les listes individuelles. Les modèles collaboratifs exposent leurs termes de prédiction. Les modèles de factorisation exposent P, Q et l’historique de MSE. `ContentBased` expose la matrice TF-IDF, les profils signés et les similarités entre lieux. `HybridRecommender` compose ces interfaces.

Les modèles coûteux sont mis en cache par Streamlit avec les tableaux et paramètres comme arguments. Une modification des données produit une nouvelle clé. Le nombre d’entrées est borné. L’application n’est pas conçue comme un service concurrent public ; les objets de modèles sont partagés par le cache local et certains diagnostics, comme la dernière liste de candidats, sont mutables.

Les itinéraires sont stockés dans l’état de session avec une copie des données et paramètres utilisés. Ils sont affichés comme la dernière recherche, même si le formulaire ou la base change ensuite. Les explications se basent sur la même photographie de données, évitant de commenter un ancien résultat avec un nouveau modèle.

## Expériences et séparation des usages

Les pages de démonstration apprennent sur toutes les notes actuelles, car elles servent à recommander ou inspecter les données disponibles. La page Évaluation et `scripts.evaluate` créent des partitions et ne mélangent pas ces modèles avec les modèles de démonstration.

Le script travaille toujours sur le générateur original, indépendamment des modifications SQLite. Ses fichiers `reports/*.csv` et `settings.json` sont des résultats de référence identifiables. Une expérience lancée dans l’interface reste dans la session et peut être exportée. Après un import, les valeurs initiales K/alpha restent celles de la démo tant que l’utilisateur n’a pas choisi de nouveaux paramètres ; la légende l’indique.

## Coût et bornes

Les similarités sont quadratiques dans le nombre de profils ou de lieux ; elles conviennent au jeu académique. FunkSVD coûte O(époques × notes × facteurs). NMF utilise des matrices denses masquées ; le nombre d’opérations dépend de toute la matrice, même si l’objectif ignore les absences. La recherche coûte O(C(pool, étapes) × étapes!) avec étapes ≤ 4 et pool ≤ 18. Les permutations sont vectorisées, sans appel à un service de routage.

Le plafond de 18 empêche une exploration accidentellement énorme. Il n’existe pas de limite de taille d’import dédiée : de très gros CSV doivent être préparés hors interface. Une évolution à grande échelle nécessiterait des structures creuses et une recherche de voisinage plus efficace.

## Vérification et réseau

Pytest vérifie les calculs et `Streamlit AppTest` les parcours interactifs. Les tests créent leurs propres bases temporaires. Le serveur peut être lié à `127.0.0.1` pour une démonstration locale. Les tuiles cartographiques sont le seul besoin réseau à l’usage ; le schéma XY et tous les résultats restent disponibles sans tuiles. Ni les profils ni les notes ne sont envoyés à un service d’IA.
