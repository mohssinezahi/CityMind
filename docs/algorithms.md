# Algorithmes, formules et conventions

## Données observées

Ω = {(u,i) : une note existe}. R est construite avec un pivot Pandas ; les absences restent NaN. Les modèles reçoivent uniquement les interactions de leur jeu d’apprentissage. Les prédictions exprimées comme notes restent dans [1,5] ; les scores de groupe sont dans [0,1].

## Similarités et voisinages

Pour deux vecteurs a,b, C est l’ensemble des coordonnées finies communes. Si |C| < 2, la similarité vaut 0.

```text
Cosinus = Σ_C a_j b_j / (sqrt(Σ_C a_j²) sqrt(Σ_C b_j²))
Pearson = cosinus(a_C − moyenne_observée(a), b_C − moyenne_observée(b))
Euclide = 1 / (1 + sqrt(Σ_C (a_j − b_j)²))
Manhattan = 1 / (1 + Σ_C |a_j − b_j|)
Jaccard(A,B) = |A ∩ B| / |A ∪ B|
```

La convention Pearson emploie la moyenne de **toutes** les notes observées de chaque vecteur, puis le produit et les normes sur C. Elle diffère du coefficient calculé en recentrant sur les seules coordonnées communes ; cette variante correspond au centrage par moyenne utilisateur demandé. Une norme nulle renvoie 0. Les distances ne sont pas divisées par le nombre d’observations communes : les recouvrements plus longs peuvent produire des similarités plus faibles. Il n’y a ni pénalité de faible recouvrement ni shrinkage dans cette version.

Pour UserBasedCF, on filtre les utilisateurs ayant noté la cible, puis on prend les K similarités strictement positives au-dessus du seuil. Le voisinage est donc spécifique à la cible. La formule est la moyenne pondérée brute demandée : `r̂_ui = Σ_v s_uv r_vi / Σ_v s_uv` ; le centrage Pearson affecte la similarité, **pas** la formule de prédiction. ItemBasedCF applique la même logique aux lieux déjà notés, avec cosinus entre colonnes.

Les replis sont la moyenne du lieu, la moyenne du participant, puis la moyenne globale ; 3 en absence totale de notes. Les voisins et leurs notes sont exposés par `predict_details`. Le mécanisme de commutation teste la présence réelle de ces voisins, pas simplement l’existence d’une valeur issue d’un repli.

Jaccard compare des ensembles de lieux notés ≥ 4, sans prédiction explicite supplémentaire. Il sert à la démonstration des interactions implicites.

## FunkSVD

P ∈ R^(U×f), Q ∈ R^(I×f), `r̂_ui = P[u] · Q[i]`.

Initialisation normale de moyenne `sqrt(moyenne_des_notes/f)` et écart-type 0,1, graine fixée. Pour chaque époque, on permute uniquement les triplets observés. Avec les anciens vecteurs p,q :

```text
e = r_ui − p · q
p ← p + η (e q − β p)
q ← q + η (e p_ancien − β q)
```

Les mises à jour correspondent à une somme de pertes quadratiques avec pénalité L2 **par interaction** : les facteurs d’un profil fréquemment observé sont régularisés plus souvent. Les anciennes valeurs sont copiées pour éviter d’utiliser p déjà modifié dans la mise à jour de q. Aucun biais utilisateur/lieu n’est ajouté à la formule demandée. Les facteurs ne sont pas contraints positifs. La courbe représente la MSE **non clippée** sur Ω, hors pénalité. Les sorties utilisateur sont ensuite clippées.

Un utilisateur ou un lieu sans observation ne reçoit pas un facteur arbitraire présenté comme appris : le modèle utilise le repli. Le contenu assure la personnalisation des nouveaux profils dans le pipeline hybride.

## NMF masquée

P ∈ R₊^(U×f), Q ∈ R₊^(f×I). M_ui vaut 1 pour une note observée, 0 sinon. A = M ⊙ R représente un tampon contenant zéro aux positions absentes, sans transformer ces absences en cibles. L’objectif est :

```text
||M ⊙ (R − P Q)||²_F + β (||P||²_F + ||Q||²_F)

P ← P ⊙ (A Qᵀ) / ((M ⊙ P Q) Qᵀ + β P + ε)
Q ← Q ⊙ (Pᵀ A) / (Pᵀ (M ⊙ P Q) + β Q + ε)
```

Le second calcul utilise P actualisé. La division est élément par élément ; ε = 10⁻¹². Initialisation strictement positive, donc facteurs non négatifs. La courbe utilise `Σ_Ω (R−PQ)² / |Ω|` et les sorties sont bornées à [1,5]. La pénalité globale de NMF n’a pas exactement la même convention que celle du SGD.

## Représentation de contenu

TF-IDF de scikit-learn : unigrammes/bigrammes, accents normalisés, maximum 600 termes, IDF lissé et normalisation L2. Le texte concatène nom, catégorie, description, mots-clés, type d’expérience et token de prix. Aucune note n’entre dans le vocabulaire. Les durées et prix sont également des caractéristiques numériques du modèle supervisé.

Pour un utilisateur, le vecteur explicite commence par le TF-IDF de ses mots-clés. Pour chaque catégorie c, on ajoute `2(w_c − 0,5)` fois le centroïde des lieux de cette catégorie. Pour une catégorie évitée, le coefficient devient −2. Les catégories non renseignées ont un poids neutre de 0,5.

Le profil appris ajoute la moyenne des contributions `(r_ui−3)/2 × x_i` de son historique d’apprentissage. Une note 5 ajoute le vecteur du lieu ; 1 le soustrait ; 3 reste neutre. Le vecteur peut être signé.

```text
Sim_texte = max(0, cosinus(profil, lieu))
ou Sim_texte = 1 − ||profil_normalisé − lieu_normalisé||₂ / 2
S_contenu = 0,65 × Sim_texte + 0,35 × affinité_catégorie
r̂_contenu = 1 + 4 × S_contenu
```

Une absence de profil ou une norme nulle donne une similarité neutre 0,5. Une catégorie évitée donne une affinité 0. Ce score explicite n’est pas calibré comme une probabilité ni comme une espérance statistique de note. `matched_terms` affiche uniquement les termes dont le produit profil×lieu est positif.

## Régression supervisée et prévention de fuite

Le modèle de base est Ridge, alpha de pénalité 2, solveur LSQR. Le vecteur contient : profil **explicite** normalisé p, TF-IDF du lieu q, produits élémentaires p⊙q, prix/4, durée/120 et affinité de catégorie. Aucun profil construit avec la note cible n’est utilisé comme caractéristique.

La combinaison ajoute quatre statistiques : moyenne utilisateur/5, moyenne lieu/5, log(1+nombre de notes utilisateur)/5, log(1+nombre de notes lieu)/5. En entraînement, la ligne cible est retirée des comptes, sommes et de la moyenne globale de repli ; en inférence, toutes les notes d’apprentissage sont utilisées. Les autres cibles d’entraînement restent légitimement utilisables, mais aucune cible externe de validation/test n’est incluse.

L’augmentation ajoute une prédiction CF normalisée. En entraînement, trois plis mélangés avec graine 354 sont utilisés : chaque ligne reçoit une prédiction d’un CF entraîné sur les deux autres plis. Le CF auxiliaire utilise un cosinus, seuil 0, deux co-observations et K configurable. Il reste distinct du CF principal, dont la mesure peut être Pearson. Le modèle auxiliaire final est réentraîné sur toutes les notes autorisées pour prédire les nouvelles lignes. Avec une seule note, la caractéristique d’entraînement est une valeur neutre 3 ; sans note, le modèle retourne le contenu.

## Stratégies de liste et méta-niveau

Cascade : prendre jusqu’à 15 candidats CF (au moins le nombre demandé), puis classer ces candidats selon le contenu. Le repli CF des candidats est la moyenne du lieu si nécessaire ; les profils froids utilisent de préférence la commutation dans l’application principale.

Mélange : construire deux listes indépendantes de longueur N, puis alterner les propositions en conservant la première occurrence de chaque lieu. L’origine indique CF, contenu ou les deux. Le score pondéré affiché n’est pas la clé de tri du mélange.

Méta-niveau : le premier étage transmet le **vecteur de préférence appris complet** au second. Ce dernier calcule le cosinus entre profils, sélectionne K voisins positifs, puis agrège les notes des voisins qui ont évalué la cible. Sans note utilisable, repli contenu. Contrairement à l’augmentation, aucune prédiction scalaire CF n’est injectée dans un vecteur de caractéristiques et aucune Ridge n’est nécessaire.

## Groupe, route et explication

L’équité porte sur les moyennes individuelles de parcours. La diversité vaut `0,5 × catégories_distinctes / étapes + 0,5 × moyenne(1 − cosinus_texte)`. La pénalité de distance est normalisée par la limite totale de la recherche, y compris la nouvelle limite lorsqu’une alternative assouplie est explicitement proposée.

Pour chaque combinaison de 3 ou 4 lieux du pool, toutes les permutations sont testées. Les permutations dépassant la limite d’un tronçon sont supprimées. Parmi les restantes, le chemin le plus court minimise aussi le temps de marche et la pénalité de trajet. Il suffit alors de vérifier la limite totale et le budget temps. Les durées de visite ne dépendentant pas de l’ordre, aucune permutation plus longue ne peut sauver une combinaison trop lente. La satisfaction et la diversité ne dépendent pas de l’ordre.

Haversine utilise R_terre = 6371,0088 km. Aucun retour au point de départ n’est ajouté. Le prix est une caractéristique de préférence et de filtre du catalogue, pas un budget de route caché.

Les explications affichent les scores individuels, les termes textuels partagés, les voisins et leurs poids, les catégories présentes et les distances entrantes. Elles expliquent l’appartenance à une combinaison optimisée ; elles ne prétendent pas prouver que chaque lieu pris isolément est indispensable, ni fournir une attribution causale de type Shapley.

## Métriques

MAE = moyenne(|r−r̂|), RMSE = racine(moyenne((r−r̂)²)). Précision@K = hits/K (même si moins de K candidats), rappel@K = hits/pertinents, F1 par utilisateur puis moyenne macro. Les doublons sont supprimés avant calcul.

Couverture = nombre de lieux distincts recommandés / taille du catalogue. Diversité intra-liste = moyenne des dissimilarités TF-IDF par paire, puis moyenne sur les utilisateurs. Elle est distincte de la diversité de parcours qui inclut aussi les catégories.

Jain = `(Σ s)²/(n Σ s²)`, écart-type population avec ddof=0, écart max−min. Les mesures de satisfaction de groupe sont prédictives et ne constituent pas une mesure indépendante de satisfaction vécue.
