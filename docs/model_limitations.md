# Limites et points à défendre à l’oral

## Données synthétiques et portée des résultats

Le jeu est petit (30 × 35), de densité 45,71 %, construit à partir d’affinités explicites de catégories. Cette structure avantage naturellement les modèles de contenu supervisés. Les corrélations observées et la bonne performance de Ridge ne prouvent pas leur efficacité sur des données réelles. Les trois archétypes facilitent la démonstration et ne représentent pas toute la diversité des usages.

Les profils, noms, avis, horodatages et coordonnées sont synthétiques et marqués. Les imports doivent déclarer leur origine ; aucune vérification d’établissement, de qualité d’avis ou de provenance externe n’est effectuée. Le logiciel ne fournit ni géocodage ni collecte de données publiques.

## Modèles

Les similarités reposent sur au moins deux observations communes, ce qui reste fragile. Il n’y a pas de shrinkage statistique, de pondération de confiance ni de correction de biais individuel. Le cosinus sur notes positives peut être élevé entre profils pourtant peu comparables. Pearson utilise les moyennes complètes des utilisateurs et exclut les voisins négatifs de la prédiction brute demandée.

FunkSVD n’a pas de biais explicites ; NMF est non convexe. Les résultats dépendent des dimensions, de la régularisation et de l’initialisation. Une seule graine et un nombre fixe d’époques sont rapportés. Les courbes ne sont pas des garanties de convergence globale et le produit latent n’a pas une interprétation sémantique automatique.

Le score de contenu combine texte et catégories avec des coefficients fixes 0,65/0,35. La conversion `1+4×score` est pratique mais non calibrée. Les caractéristiques Ridge ne représentent pas tous les aspects d’une expérience réelle. Les catégories évitées sont des préférences souples, pas des interdictions de trajet : elles ne doivent pas servir de mécanisme d’exclusion pour des besoins impératifs d’accessibilité ou autres contraintes non modélisées.

Une nouvelle ligne de catalogue bénéficie du contenu après recalcul. Un identifiant de lieu absent de tout le catalogue reçoit un repli, sans extraction automatique de caractéristiques. Les facteurs des utilisateurs/lieux sans note ne sont pas appris ; le contenu et la commutation assurent le démarrage à froid.

La comparaison des sept hybrides utilise des implémentations transparentes mais simplifiées : la cascade n’apprend pas un reranker, le mélange est une alternance et le méta-niveau est un voisinage de profils de contenu. Ils sont fonctionnels mais ne constituent pas une reproduction de toutes les variantes possibles de ces familles.

## Évaluation

La partition est aléatoire par utilisateur, pas temporelle. Les horodatages ne déterminent pas le partage ; aucune dérive des préférences n’est évaluée. Il n’y a qu’une séparation de référence et 60 notes de test, sans intervalle de confiance ni test de significativité.

La pertinence n’est connue que pour les notes retenues au test. Des lieux non jugés peuvent être appréciés en réalité, mais comptent comme non-hits dans le classement. Les métriques de classement ignorent les utilisateurs sans positif au test pour leurs moyennes macro, et ce nombre est affiché. L’expérience suppose que les métadonnées de tout le catalogue sont déjà disponibles.

K et alpha sont sélectionnés sur validation, mais les autres paramètres ne sont pas optimisés. La consultation répétée des résultats de test pour modifier le code créerait un biais de sélection scientifique ; un travail de recherche définitif devrait réserver un nouveau test indépendant.

Les résultats de groupe sont des diagnostics des préférences prédites par le même modèle qui choisit l’itinéraire. Ils ne démontrent pas une satisfaction humaine ni une équité sociale réelle. Une étude utilisateur ou des préférences indépendantes serait nécessaire. Jain peut valoir 1 pour un groupe uniformément insatisfait ; toujours lire le minimum et la moyenne en parallèle.

## Trajets et contraintes

Les coordonnées fictives servent au calcul, pas à un guidage. Haversine ne connaît ni rues, traversées, relief, travaux, transports, files d’attente, réservation ni horaires d’ouverture. Le temps de marche est distance/vitesse et la durée de visite est un attribut fixe. Le trajet est ouvert et le coût pour rejoindre la première étape est ignoré si aucun départ n’est fourni.

La recherche est exhaustive dans un pool heuristique, pas sur tout le catalogue. Une absence de route dans ce pool ne prouve pas l’absence de route ailleurs. Les résultats sont les trois meilleurs ensembles distincts, sans contrainte supplémentaire de différenciation entre alternatives : deux parcours peuvent partager plusieurs lieux.

Faire croître λ n’impose pas une hausse monotone de satisfaction minimale : le pool peut changer et la diversité/distance restent dans l’objectif. L’optimisation d’un score multi-critères ne garantit pas un seuil individuel minimal. Les alternatives assouplies violent au moins une contrainte initiale et sont clairement séparées des solutions faisables.

## Application

La base locale n’a pas de comptes, authentification, droits d’accès ou mécanisme de restauration intégré. L’application est destinée à une démonstration locale, pas à une mise en production publique. Les imports effectuent des fusions et peuvent remplacer des lignes de mêmes identifiants ; télécharger les CSV avant une modification importante permet de conserver une copie.

Les tests Streamlit n’inspectent pas visuellement les cartes ou les graphiques ; un contrôle Chrome complémentaire vérifie le parcours principal sur ordinateur et le rendu mobile. Cela ne garantit pas la disponibilité des tuiles en ligne, qui reste dépendante du réseau. Les paramètres et détails mathématiques sont accessibles dans l’espace académique, masqué par défaut. Les cartes ne doivent jamais être présentées comme des trajets routiers vérifiés.
