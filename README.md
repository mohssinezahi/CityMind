# CITYMIND — The Group Experience Recommender

**Un moteur local de recommandation d’expériences de groupe · Projet académique M354**

CITYMIND associe un **compte personnel**, un **fil de lieux à découvrir** et des **sorties de groupe sur invitation**. Chaque personne renseigne ses goûts, note seulement les lieux qu’elle déclare avoir visités et garde des envies pour plus tard. Les amis se retrouvent par @identifiant, acceptent les invitations et préparent des programmes de trois ou quatre lieux. L’application et la documentation sont en français. Aucun service d’IA, compte externe ou clé API n’est nécessaire.

> **Deux espaces isolés.** Les comptes personnels commencent sans avis dans `data/community.sqlite`. Aucun profil ou avis simulé ne participe à leurs recommandations. La démonstration accessible depuis l’accueil conserve ses **30 profils et 480 avis simulés** dans `data/citymind.sqlite`. Les deux espaces disposent des 35 lieux réels de Fès et de leurs photos locales. Budgets et durées restent indicatifs. [Sources des lieux](data/fes/README.md) · [Architecture des comptes et parcours de soutenance](docs/personal_accounts.md).
>
> Le jeu entièrement synthétique de `data/demo` reste inchangé pour reproduire les rapports académiques fournis. Ces rapports ne mesurent pas les performances du nouveau catalogue de Fès. Une ancienne base de démonstration est migrée automatiquement, avec sauvegarde `data/citymind.before-fes.sqlite` ; les lieux personnalisés et ceux associés à des avis réels sont préservés.

## 1. Problématique et objectifs

Camille aime les cafés, les librairies et le calme ; Samir préfère la gastronomie, les musées et la culture ; Noa recherche des expériences originales. Une liste de lieux populaires ne suffit pas à organiser leur après-midi.

Le projet prédit les préférences individuelles, construit plusieurs compromis et recherche un ordre de visite court. Les membres peuvent s’apprécier mutuellement des lieux différents : l’équité est mesurée **sur le parcours complet**, et non seulement sur chaque étape.

Les objectifs académiques sont de rendre les algorithmes inspectables, de traiter correctement les notes manquantes, d’éviter les fuites de cible et de produire des résultats reproductibles. La grille fournie dans la demande tient lieu de périmètre M354 ; aucun support de cours complet n’a été fourni. [La correspondance pédagogique](docs/course_mapping.md) distingue les concepts cités des extensions du projet.

## 2. Installation Windows

Prérequis : Python **3.11 ou supérieur**, avec un interpréteur fonctionnel dans le PATH. L’environnement de vérification utilisé pour cette livraison est **Python 3.13 sous Windows**.

Depuis PowerShell dans le dossier du projet :

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Puis ouvrir l’adresse indiquée, généralement `http://localhost:8501`. Une connexion est nécessaire pour installer les dépendances ; les calculs fonctionnent ensuite localement. Les fonds de carte nécessitent un accès Internet. Un schéma de coordonnées sans fond de carte reste disponible.

Si PowerShell bloque l’activation, aucune modification globale de politique n’est nécessaire :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

Un lanceur est également fourni :

```powershell
.\start.ps1
# Autre port si nécessaire :
.\start.ps1 -Port 8502
```

Sur une autre machine, créer un environnement virtuel neuf avec son propre Python : `.venv` n’est pas portable.

Pour reproduire exactement les dépendances utilisées lors des vérifications :

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
```

`requirements.txt` décrit les plages compatibles ; `requirements-lock.txt` contient les versions exactes de l’environnement vérifié, y compris les dépendances transitives.

## 3. Exécution, tests et expériences

Avec le venv activé :

```powershell
streamlit run app.py
pytest -q
python -m scripts.evaluate
```

Sans activation :

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.evaluate
```

`scripts.evaluate` régénère les CSV de démo et les rapports expérimentaux, sans modifier les bases SQLite. La graine est 354. Les paramètres de `reports/settings.json` sont réservés à la démonstration académique. Le moteur personnel utilise un mélange prudent dépendant de l'historique réel, décrit dans [personal_accounts.md](docs/personal_accounts.md), sans prétendre que ces paramètres ont été validés sur des visiteurs réels.

Les expériences de l'espace académique utilisent sa base de démonstration, restent dans la session et sont exportables. Elles ne lisent ni les mots de passe, ni les avis des comptes personnels.

## 4. Fonctionnalités et parcours de démonstration

### Une interface pensée pour organiser une sortie

L’application s’ouvre sur une connexion ou inscription. La prise en main propose les goûts puis six lieux représentatifs : « Déjà visité », « Jamais visité » ou « Je préfère passer ». Aucune note n’est obligatoire. Le fil personnel, les envies sauvegardées, les amis, les groupes, les sorties partagées et le compte sont ensuite accessibles. Les invitations d'amitié et de groupe sont indépendantes et doivent être acceptées. Chacun peut noter uniquement pour son propre compte.

Le **parcours de démonstration séparé** conserve les écrans suivants pour les expériences pédagogiques. Aucun paramètre d’algorithme n’est demandé dans le parcours personnel.

| Espace principal | Usage |
|---|---|
| Découvrir | Accueil illustré, accès direct à la préparation d’une sortie et au groupe |
| Explorer les lieux | Cartes, recherche, filtres de budget et catégorie, suggestions personnelles et sélection « Mes envies » |
| Mon groupe | Participants, préférences et aversions en langage courant, ajout de personnes et avis |
| Ma sortie | Trois étapes guidées : choisir le groupe, définir le rythme, comparer les programmes |

Dans **Mon groupe → Le groupe**, le champ **Qui vient ?** permet de choisir un profil existant ou de saisir un nouveau prénom puis **Entrée**. Les nouveaux profils sont créés avec le groupe au clic sur **Enregistrer mon groupe**, sans notes ni goûts inventés. Préciser ensuite leurs préférences dans **Les envies de chacun**. Un nouveau groupe commence sans membres présélectionnés.

Les choix « Petite balade », « Faire plaisir à chacun » et « Varier les plaisirs » règlent le moteur existant. La durée, la distance et les affinités individuelles restent visibles. Les sorties non conformes aux contraintes sont toujours signalées explicitement. Le programme est téléchargeable en texte. Par défaut, un aperçu local montre les étapes numérotées, leurs noms au survol et le sens de visite, sans dépendre d’un service de cartographie. La carte en ligne est disponible en option.

Les envies enregistrées avec le cœur sont conservées **dans la session du navigateur**, sans être assimilées à des notes ni imposées aux itinéraires. Les groupes, profils et avis sont persistés dans SQLite. Les 35 photos sont stockées localement et accompagnées de crédits discrets. Les lieux importés sans photo gardent une illustration décorative. Les animations respectent la préférence système de réduction des mouvements.

### Espace académique

Activer **Espace académique** dans le menu pour retrouver les sept pages détaillées ci-dessous. Les algorithmes, paramètres, imports, matrices, explications mathématiques et évaluations restent intégralement accessibles, sans encombrer le parcours principal.

| Page | Fonction |
|---|---|
| Accueil | Problème, démarche, volume de données, contexte de démonstration |
| Créer un groupe | Groupes persistants, nouveaux profils, poids de catégories, aversions, mots-clés, notes |
| Catalogue des lieux | Filtres, descriptions, prix, notes moyennes, coordonnées, imports CSV |
| Recommandations | 13 choix : six modèles individuels et sept hybrides, paramètres et explications |
| Itinéraire de groupe | Trois ou quatre étapes, contraintes dures, trois alternatives, carte, équité et explications |
| Laboratoire des algorithmes | Matrices, voisins, TF-IDF, Jaccard, facteurs, reconstructions et étapes hybrides |
| Évaluation des modèles | Comparaison de 14 variantes, validation K/alpha, métriques et exports |

Pour une présentation académique de 10 minutes, activer d’abord cet espace :

1. Présenter les trois archétypes du groupe « Les explorateurs · démo ».
2. Afficher la matrice des notes et expliquer les cellules manquantes.
3. Montrer les voisins et un calcul collaboratif pondéré.
4. Inspecter TF-IDF, les courbes FunkSVD/NMF et la cascade hybride.
5. Générer un itinéraire, comparer les trois alternatives et examiner la satisfaction minimale.
6. Faire varier λ, puis imposer un budget de 15 minutes pour montrer le diagnostic d’infaisabilité.
7. Terminer par les métriques effectivement mesurées et les limites des données synthétiques.


Pour refaire ce contrôle visuel facultatif, installer `playwright` dans le venv, démarrer le serveur sur le port 8501 puis exécuter `python -m scripts.check_ui`. Le script utilise Chrome ou Edge installé sous Windows et ne modifie pas les données persistantes. Playwright n’est pas requis pour lancer CITYMIND ni pour ses tests Pytest. Les captures des laboratoires peuvent aussi être faites avec `Win + Maj + S`.

## 5. Architecture

```text
app.py                       Point d’entrée Streamlit
start.ps1                    Lanceur Windows
requirements*.txt            Dépendances et versions exactes vérifiées
.streamlit/config.toml       Thème et configuration locale
data/
  demo/{users,places,ratings}.csv
  citymind.sqlite            Créée à la première ouverture, non versionnée
src/
  data/                      Génération, validation, CSV, SQLite
  recommender/               Similarités, KNN, CF, facteurs, contenu, Ridge, hybrides
  group/                     Satisfaction, équité, diversité, optimisation de trajet
  evaluation/                Partitions, métriques, sélection et comparaisons
  ui/                        Parcours grand public, sept pages académiques, styles et illustrations
scripts/evaluate.py          Expérience reproductible indépendante de l’interface
tests/                       Tests numériques, limites, absence de fuite et interface
reports/                     Résultats CSV et paramètres JSON réellement calculés
docs/
  course_mapping.md          Concepts, formules, fichiers, démonstrations et tests
  algorithms.md              Détails mathématiques et conventions
  architecture.md            Flux, stockage et décisions techniques
  model_limitations.md       Limites scientifiques et opérationnelles
```

L’interface appelle directement les modules Python. SQLite persiste les profils, lieux, notes et groupes. Il n’y a ni backend séparé ni microservice. Voir [l’architecture détaillée](docs/architecture.md).

## 6. Données et imports

Le générateur `src/data/demo.py` produit 30 utilisateurs, sept catégories et cinq lieux par catégorie, soit 35 lieux. Chaque utilisateur note 16 lieux distincts : **480 notes**, densité **45,71 %**, soit **570 absences** dans une matrice 30 × 35. Cette démo est moins creuse qu’un grand système réel ; cette limite est assumée.

Catégories : café, restaurant, librairie, musée, culture, insolite, parc. Les notes dépendent des affinités de catégories de l’archétype avec bruit déterministe, puis sont arrondies et bornées à [1,5]. Les coordonnées sont générées dans une zone compacte ; ce sont des coordonnées de démonstration, sans validation de lieux réels. Les horodatages sont eux aussi synthétiques ; le protocole ne simule pas une chronologie réelle.

| CSV | Champs obligatoires |
|---|---|
| `users.csv` | `user_id`, `name`, `category_weights`, `preferred_tags`, `disliked_categories`, `demo_data` |
| `places.csv` | `place_id`, `name`, `category`, `description`, `tags`, `price_level`, `average_duration`, `latitude`, `longitude`, `demo_data` |
| `ratings.csv` | `user_id`, `place_id`, `rating`, `timestamp`, `demo_data` |

`experience_type` est un champ facultatif des lieux, utilisé dans le contenu. `category_weights` est un objet JSON, par exemple `{"Café": 1.0, "Musée": 0.3}`. Les catégories évitées sont séparées par `|`. Les modèles gèrent les identifiants textuels ; le fichier doit être UTF-8, à virgules et avec en-têtes. Utiliser les exports du catalogue comme modèles de format et de quoting CSV.

La validation contrôle les champs obligatoires, doublons, références, dates, bornes des notes, poids de préférence, prix, durées et coordonnées. Deux coordonnées absentes sont autorisées ; une seule est refusée. Ces lieux restent recommandables individuellement, mais sont exclus des trajets.

Importer des données réelles exige `demo_data=false` pour les lignes réelles. L’origine n’est pas déduite automatiquement. Plusieurs fichiers peuvent être importés ensemble ; la validation des références porte sur le résultat fusionné. Les lignes remplacent les identifiants existants, les autres restent présentes. L’écriture est atomique : aucune importation partielle en cas d’erreur.

## 7. Fondements mathématiques et modèles individuels

La matrice R contient les notes observées. **Les absences restent NaN** ; elles ne représentent jamais un avis nul.

- **Collaboratif utilisateurs** : cosinus, Pearson centré sur la moyenne observée de chaque utilisateur, ou `1 / (1 + distance)` pour Euclide et Manhattan. Au moins deux lieux communs. Les K voisins positifs ayant noté le lieu cible sont sélectionnés ; les similarités négatives sont exclues de la moyenne.
- **Collaboratif lieux** : cosinus entre colonnes sur utilisateurs communs ; K lieux déjà évalués par le participant, similaires au lieu cible.
- **Prédiction de voisinage** : `r̂ = Σ(similarité × note) / Σ(similarité)`. Sans voisin, repli explicite sur la moyenne du lieu, du participant, puis globale (3 sans notes).
- **FunkSVD** : `r̂_ui = p_uᵀ q_i`, initialisation aléatoire reproductible, SGD sur les notes observées, taux d’apprentissage et régularisation configurables. Pas de biais caché dans la formule.
- **NMF masquée** : `R ≈ P Q` avec `P,Q ≥ 0`. Mises à jour multiplicatives utilisant un masque d’observation, jamais une préférence zéro pour une absence. Prédictions bornées à [1,5].
- **Contenu** : TF-IDF, cosinus et alternative euclidienne ; profil issu des préférences explicites, des lieux appréciés et dépréciés. Le score final combine 65 % de proximité textuelle et 35 % d’affinité de catégorie, choix d’ingénierie documenté, non présenté comme une formule imposée par le cours.
- **Ridge** : régression sur préférences explicites, caractéristiques du lieu et produits croisés de leurs vecteurs. Le profil historique contenant la note cible n’est pas utilisé comme caractéristique de sa propre ligne d’apprentissage.

Le catalogue est connu à l’avance : le vocabulaire TF-IDF est construit sur les métadonnées de tous les lieux, sans utiliser leurs notes de test. C’est une hypothèse de catalogue connu, non une expérience de généralisation à des textes totalement inconnus. Les nouveaux lieux importés sont inclus lors du recalcul.

Les formules complètes, conventions de centrage et pertes figurent dans [algorithms.md](docs/algorithms.md).

## 8. Les sept hybrides

| Stratégie | Implémentation effective |
|---|---|
| Pondération | Normalisation CF `(r̂−1)/4`, combinaison `α CF + (1−α) CB` ; repli contenu en cas de froid/voisinage inexploitable |
| Commutation | CF avec au moins trois notes et un voisin exploitable pour la cible, sinon contenu |
| Cascade | Candidats CF, puis classement CB ; candidats intermédiaires affichés |
| Mélange | Alternance de deux listes indépendantes, déduplication, origine conservée |
| Combinaison de caractéristiques | Ridge sur contenu et statistiques collaboratives ; statistiques d’entraînement calculées sans la note cible |
| Augmentation de caractéristiques | Prédiction CF hors pli ajoutée aux caractéristiques de contenu, puis seconde Ridge |
| Méta-niveau | Vecteur utilisateur appris par le contenu, voisinage dans cet espace, agrégation des notes des voisins |

La cascade et le mélange sont des **stratégies de liste**. Le mélange affiche un diagnostic de score, mais son ordre suit l’alternance. Il n’est pas légitime de leur attribuer une RMSE à partir d’une conversion arbitraire de leur ordre ; seules leurs métriques de classement sont rapportées.

## 9. Satisfaction, équité et diversité

Toutes les préférences individuelles sont dans [0,1]. Pour un parcours T :

```text
S_m(T) = moyenne des préférences du membre m sur les lieux de T
S_mean = moyenne des S_m
S_min  = minimum des S_m
S_group = (1 − λ) × S_mean + λ × S_min
```

L’interface affiche chaque S_m, la moyenne, le minimum, l’écart-type population, l’écart max−min et l’indice de Jain `J = (Σ S_m)² / (M Σ S_m²)`. Pour des satisfactions toutes nulles, J vaut 1 par convention d’égalité ; cela ne signifie pas une bonne satisfaction.

La diversité associe à parts égales la proportion de catégories distinctes et la moyenne de `1 − cosinus TF-IDF` entre lieux. Elle récompense des catégories et des caractéristiques différentes, sans imposer que toutes les catégories soient uniques.

## 10. Optimisation d’itinéraire

```text
RouteScore(T) = w_sat × S_group(T)
              + w_div × Diversity(T)
              − w_dist × (distance(T) / distance_max)
```

Les coefficients et λ sont réglables. Les contraintes dures sont le nombre d’étapes (3 ou 4), l’unicité des lieux, la distance totale, la distance maximale par tronçon et, si activé, le temps total. Le temps additionne les durées de visite et la marche à une vitesse réglable (4,5 km/h initialement).

Le départ est facultatif. Sans départ, le déplacement jusqu’à la première étape n’est pas compté. Le trajet est **ouvert**, sans retour obligatoire. Les distances Haversine sont à vol d’oiseau, **pas des distances de voirie**.

La recherche énumère toutes les combinaisons du pool et tous leurs ordres. Pour chaque ensemble, l’ordre faisable le plus court est retenu ; les trois meilleurs **ensembles distincts** sont renvoyés. Ce n’est pas la même sortie retournée dans trois ordres différents.

Le pool initial de 12 candidats (configurable jusqu’à 18) combine les meilleurs lieux de chaque membre, des catégories différentes, la proximité du départ si renseigné, puis le score de groupe. L’optimum est exact **à l’intérieur du pool**. Le choix du pool est heuristique et peut changer avec λ. Aucune optimalité globale sur les 35 lieux n’est revendiquée.

En cas d’échec, le diagnostic dénombre les premiers motifs de rejet : tronçon, distance totale, temps. Des alternatives sont recherchées avec distances doublées et temps augmenté de 50 %. Elles restent séparées et explicitement étiquetées comme **non conformes aux limites initiales**. Si le pool manque de coordonnées ou si même les contraintes assouplies échouent, aucun résultat n’est inventé.

## 11. Méthodologie d’évaluation

`split_ratings` répartit aléatoirement les interactions par utilisateur, graine 354. Avec 16 notes, les fractions nominales 70/15/15 arrondies donnent 12/2/2, soit **360/60/60** notes. Les profils de moins de quatre notes restent uniquement en entraînement. Une expérience sans validation ou test est refusée.

1. Tester K ∈ {2,3,5,8,12} et les quatre mesures sur les seules notes de validation.
2. Sélectionner la RMSE minimale, puis sélectionner alpha ∈ {0 ; 0,25 ; 0,5 ; 0,75 ; 1} avec le voisinage retenu.
3. Réentraîner sur les 420 notes entraînement + validation, jamais sur les 60 notes de test.
4. Calculer MAE, RMSE, précision@5, rappel@5, F1@5, couverture du catalogue et diversité intra-liste.

Les classements excluent les lieux déjà observés dans l’apprentissage final. Une note de test ≥ 4 définit la pertinence. Précision/rappel/F1 sont des moyennes macro sur les 24 profils ayant au moins un lieu pertinent au test ; les autres lieux non jugés sont des non-hits, pas des préférences négatives connues. La couverture et la diversité portent sur les 30 profils du test. Ce protocole incomplet est explicitement une limite.

L’augmentation utilise trois plis **à l’intérieur de son propre jeu d’apprentissage**, indépendamment du test externe. Un test instrumente chaque appel à `RatingModel.fit` de l’expérience pour vérifier qu’aucune paire de test n’entre dans l’entraînement.

Les dimensions latentes (8), époques (60), régularisation (0,03) et taux SGD (0,01) sont fixes dans le rapport livré ; ils ne sont pas revendiqués optimaux. Ils sont configurables dans le laboratoire. Les métriques de groupe comparent des satisfactions prédites pour les trois archétypes : ce ne sont pas des résultats d’une étude utilisateur.

## 12. Résultats expérimentaux calculés

Rapport de référence : [comparison.csv](reports/comparison.csv), [validation K](reports/knn.csv), [validation alpha](reports/alpha.csv), [groupes](reports/groups.csv), [paramètres](reports/settings.json).

La validation retient **K = 8, Pearson, alpha = 0,75**.

| Modèle | MAE test | RMSE test | Précision@5 | Rappel@5 |
|---|---:|---:|---:|---:|
| Collaboratif utilisateurs | 0,719 | 0,874 | 0,125 | 0,521 |
| Collaboratif lieux | 0,745 | 0,914 | 0,117 | 0,438 |
| FunkSVD | 0,702 | 0,869 | 0,125 | 0,500 |
| NMF masquée | 0,871 | 1,071 | 0,100 | 0,396 |
| TF-IDF cosinus | 1,090 | 1,234 | 0,125 | 0,500 |
| TF-IDF euclidien | 0,755 | 0,905 | 0,117 | 0,458 |
| Ridge contenu | 0,484 | 0,598 | 0,133 | 0,542 |
| Hybride pondéré | 0,624 | 0,806 | 0,142 | 0,583 |
| Commutation | 0,719 | 0,874 | 0,125 | 0,521 |
| Cascade | — | — | 0,117 | 0,458 |
| Mélange | — | — | 0,125 | 0,500 |
| Combinaison de caractéristiques | 0,478 | 0,596 | 0,133 | 0,542 |
| Augmentation de caractéristiques | 0,476 | 0,594 | 0,133 | 0,542 |
| Méta-niveau | 0,630 | 0,807 | 0,117 | 0,458 |

Sur ce jeu, Ridge et ses extensions bénéficient d’un générateur fortement dépendant des préférences explicites : cela explique une partie de leur avantage. Le contenu cosinus est utile pour classer mais sa conversion linéaire en notes n’est pas calibrée. Les performances ne prouvent pas une supériorité générale sur des utilisateurs réels.

Pour le groupe d’exemple, λ = 0 donne un minimum prédit de 0,493 et un écart de 0,171 ; λ = 0,5 donne un minimum de 0,559 et un écart de 0,092. La distance passe de 1,293 à 1,504 km. λ = 1 donne un minimum de 0,559 à l’arrondi, mais légèrement inférieur à celui de λ = 0,5 avant arrondi : les autres termes de l’objectif et la sélection du pool empêchent de promettre une hausse monotone du minimum. Les chiffres complets sont dans le rapport.

## 13. Qualité, limites et reproductibilité

Les tests couvrent les résultats numériques connus, le traitement des absences, les replis, les sept hybrides, l’indépendance hors pli, les partitions, la non-négativité, la reproductibilité, l’équité, Haversine, les routes strictes/assouplies et l’interface. `Streamlit AppTest` exerce les deux navigations, le parcours guidé, les favoris et la saisie des profils/avis. Un contrôle Playwright facultatif complète ces tests par une exécution dans Chrome et une vue mobile de 390 pixels.

Vérification finale de la refonte du **5 décembre 2026 : 42 tests réussis en 19,71 s**, aucune erreur ni avertissement Pytest. Les sept pages académiques, les 13 choix de recommandations, les quatre expériences du laboratoire et le parcours grand public ont été exécutés par AppTest. Chrome a également exécuté les parcours ordinateur et mobile, vérifié les points réellement dessinés dans l’aperçu, le téléchargement du programme et l’absence de débordement horizontal. La saisie d’avis accepte les horodatages ISO 8601 avec ou sans microsecondes dans une même colonne. Le serveur local a répondu HTTP 200 à son point de santé.

Les principales limites sont le jeu synthétique réduit, la calibration imparfaite des scores, la sélection heuristique du pool, l’absence d’horaires et de réseau routier, la partition aléatoire non temporelle et l’absence de validation humaine de la satisfaction. Les évaluations de groupe restent fondées sur le modèle lui-même. Aucune gestion d’authentification ou de droits multi-utilisateurs n’est prévue : c’est une application académique locale. [Détails des limites](docs/model_limitations.md).

Les données sont déterministes, les initialisations sont fixées, les divisions sont reproductibles et les versions testées sont verrouillées. Les résultats peuvent varier légèrement suivant les bibliothèques numériques ou la plateforme. Les modifications interactives sont conservées dans SQLite ; pour une seconde base indépendante, définir `CITYMIND_DB` avant le lancement.

## 14. Références techniques

- [Streamlit — tests d’application](https://docs.streamlit.io/develop/api-reference/app-testing) : API utilisée pour les tests de navigation et widgets.
- [Streamlit — affichage Plotly](https://docs.streamlit.io/develop/api-reference/charts/st.plotly_chart) : graphiques de matrices, pertes et résultats.
- [Scikit-learn — prévenir les fuites de données](https://scikit-learn.org/stable/common_pitfalls.html) : séparation stricte de l’apprentissage et des données d’évaluation.

Ces références documentent les outils ; elles ne remplacent pas un syllabus M354 complet et ne justifient pas une attribution au cours des extensions d’ingénierie.

## Publication GitHub

Le dépôt public contient le code, les tests, le catalogue et les données de démonstration. Les bases SQLite, comptes personnels, sessions, sauvegardes et captures locales sont exclus. Les bases sont créées automatiquement au premier lancement.

Les attributions et conditions des photos figurent dans `data/fes/places.json` et `data/fes/README.md` ; leur inclusion ne les place pas toutes sous une licence libre. Le workflow GitHub Actions vérifie les tests sur une installation propre.
