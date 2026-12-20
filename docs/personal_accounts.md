# CITYMIND — comptes personnels et recommandations défendables

## L'idée à présenter

CITYMIND est un outil de découverte sociale de Fès : une personne possède son
profil, exprime ses goûts, garde des idées et donne un avis après une visite
déclarée. Des amis acceptent de rejoindre un groupe pour obtenir une sortie qui
équilibre leurs préférences. Le programme peut être daté, partagé au groupe et
accompagné de confirmations de présence.

L'inspiration de Pinterest porte sur les cartes visuelles, le fil personnel,
les envies sauvegardées et le contrôle des éléments masqués. Les demandes
d'amitié par @identifiant reprennent une convention sociale familière, sans
importer des contacts ou des informations depuis un réseau externe.
[Référence : fonctionnement du fil Pinterest](https://help.pinterest.com/en/article/explore-the-home-feed).

## Trois signaux qui ne doivent pas être confondus

| Action | Stockage | Effet sur le modèle |
|---|---|---|
| Déjà visité + note de 1 à 5 | Visite déclarée et note explicite | Apprentissage du contenu et du collaboratif |
| Déjà visité sans note | Visite sans note | Disponible dans « Mes visites », aucune note inventée |
| Jamais visité | État de visite, note NULL | Aucun jugement négatif ; reste recommandable |
| Je préfère passer | État inconnu, note NULL | Aucune note, aucune opinion déduite |
| Envie d'y aller | Marqueur saved | Faible signal de contenu, jamais un 4/5 ou 5/5 artificiel |
| Masquer | Marqueur hidden | Retrait du fil et des sorties de ce membre ; action réversible |

Changer une réponse vers « Jamais visité » ou « Je préfère passer » retire une
éventuelle note antérieure pour ce lieu. Les envies sont conservées séparément.
Une note est **autodéclarée** : il n'existe pas de preuve GPS ni de vérification
physique de visite. Le système empêche l'erreur de formulaire, pas un mensonge.

## Propriété et séparation des données

- `data/community.sqlite` : comptes, sessions, préférences, visites, avis,
  envies, demandes d'amitié, groupes, invitations, sorties, présences et propositions de lieux.
- `data/citymind.sqlite` : ancienne démonstration, profils sans comptes et avis simulés.
- `data/demo/` et `reports/` : benchmark entièrement synthétique reproductible.
- `data/fes/places.json` : catalogue initial sourcé, partagé en lecture.
- `extra_places` : lieux supplémentaires validés localement pour les comptes personnels.

Les profils de l'ancienne démonstration ne peuvent pas être revendiqués en
s'inscrivant avec le même prénom. Un compte reçoit un nouvel identifiant unique.
Les importations académiques ne modifient jamais les comptes personnels.
Les réglages historiques K=8 et alpha=0,75 ne sont pas transposés au nouveau moteur.

```mermaid
flowchart LR
    A[Compte authentifié] --> B[Préférences propres]
    A --> C[Visites et notes déclarées]
    A --> D[Envies sauvegardées]
    B --> E[Contenu TF-IDF]
    C --> E
    D --> E
    C --> F[Voisins sur des notes communes]
    E --> G[Score personnel]
    F --> G
    G --> H[Fil diversifié]
    G --> I[Membres ayant accepté le groupe]
    I --> J[Compromis et itinéraire]
    J --> K[Rendez-vous partagé et présences]
```

## Démarrage sans historique

L'inscription est suivie des préférences puis d'un échantillon de six catégories.
Il est possible de passer toutes les questions de visite. Avec zéro note, les
catégories et mots-clés alimentent un score de contenu. Si la personne ne fournit
aucun signal, le fil est présenté comme une **sélection de découverte**, pas
comme une prédiction fondée sur une connaissance inexistante de ses goûts.

Le score de contenu reprend TF-IDF (unigrammes et bigrammes, jusqu'à 600 termes),
cosinus et affinité de catégorie : 0,65 × similarité + 0,35 × affinité. Les avis
positifs et négatifs ajustent le profil ; les envies apportent une contribution
faible de 0,15 fois la moyenne des vecteurs sauvegardés non masqués. Elles ne sont
jamais ajoutées à la matrice des notes.

Le collaboratif personnel utilise jusqu'à cinq voisins de similarité positive,
une mesure centrée de type Pearson et au moins trois notes communes. Le mélange
est désactivé avant trois notes personnelles ou sans voisin exploitable pour le
lieu. Sinon :

`alpha = 0.5 × min(1, nombre_de_notes / 10) × min(1, nombre_de_voisins / 3)`

`score = (1 − alpha) × contenu + alpha × collaboratif_normalisé`

Ce réglage est une **heuristique prudente, non validée empiriquement**. Il évite
de donner immédiatement 75 % du poids à un voisinage minuscule. Les futures
évaluations doivent comparer cette règle à des baselines de contenu et à un
mélange fixe sur des retours réels, avec séparation entraînement/validation/test.

Le fil utilise une diversification séquentielle de type MMR : 85 % de pertinence,
15 % de nouveauté par rapport aux cartes déjà sélectionnées. Les lieux visités
sont accessibles dans « Mes visites ». Les catégories évitées et lieux masqués
sont exclus du fil personnel. « Tout Fès » permet de parcourir les autres
catégories ; l'onglet « Masqués » permet de réafficher un lieu.

## Les groupes représentent un consentement

Une relation d'amitié passe par une demande puis une acceptation. Seuls les amis
acceptés peuvent être invités. Une invitation au groupe ne vaut pas acceptation :
les membres en attente ne sont pas inclus dans les scores. Chaque personne
modifie uniquement ses préférences et notes. Un membre accepté peut consulter
le groupe, proposer une sortie et répondre pour sa propre présence.

Le créateur peut inviter des amis supplémentaires. Les autres membres peuvent
quitter le groupe ; ils perdent alors accès aux programmes et ne participent
plus aux calculs. Dans cette version, le créateur reste membre : transfert de
propriété et suppression de groupe sont hors périmètre.

Les parcours de trois ou quatre lieux gardent le moteur existant : compromis
moyenne/minimum, diversité et pénalité de distance, recherche exhaustive sur
une présélection de douze lieux par défaut. Les catégories évitées et lieux
masqués par un membre accepté sont exclus. Si aucune route ne respecte les
limites, le parcours personnel le dit et demande de modifier les contraintes.

Un changement de membres, avis, envies, préférences ou catalogue invalide la
proposition affichée. La publication vérifie à nouveau l'appartenance et les
membres actuels. Les répétitions identiques de publication ne dupliquent pas le
programme. Les rendez-vous doivent être futurs et utilisent le fuseau Africa/Casablanca.

Les membres voient leurs affinités estimées dans le compromis ; les listes
individuelles d'avis et préférences détaillées des autres ne sont pas exposées
par l'interface. Le calcul côté serveur utilise les avis de la communauté pour
apprendre des ressemblances.

## Authentification et périmètre de sécurité

Les identifiants sont uniques sans distinction de casse. Les mots de passe
(12 à 128 caractères) sont dérivés avec scrypt N=2^17, r=8, p=1 et un sel aléatoire
propre à chaque compte. Les mots de passe en clair ne sont jamais écrits en base.
Ce paramétrage suit les [recommandations scrypt d'OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html).

Les sessions sont des jetons aléatoires ; seule leur empreinte SHA-256 est
enregistrée, avec une expiration de huit heures. Les méthodes personnelles
résolvent l'acteur depuis la session, jamais depuis un user_id sélectionnable.
La déconnexion révoque la session et nettoie les données de session Streamlit.
Le changement de mot de passe exige le mot de passe actuel et révoque les autres
sessions. Cinq tentatives de connexion par identifiant sur quinze minutes sont
autorisées, y compris pour un identifiant inconnu.

Il s'agit d'un **prototype local académique**, pas d'un service public audité.
Une nouvelle session de navigateur peut demander une reconnexion. Il n'y a pas
encore de vérification d'e-mail, récupération de mot de passe, MFA, limitation
globale par adresse réseau, dispositifs anti-spam complets ou gestion de suppression
des comptes. Une exposition publique nécessiterait HTTPS, authentification gérée,
politiques de conservation, sauvegardes, gestion des abus et revue de sécurité.
Un administrateur ayant accès aux fichiers locaux peut lire les données de la
base ; les préférences ne sont pas chiffrées au repos.

## Ajouter des lieux sans polluer le catalogue

Dans « Mon compte », chacun peut proposer un nom, une catégorie, une adresse à
Fès et une URL. La proposition reste hors du fil tant qu'elle n'est pas vérifiée.
L'administrateur local consulte les demandes avec :

```powershell
.venv\Scripts\python.exe -m scripts.review_places list
```

Après vérification de l'identité, des coordonnées et des informations de visite,
préparer un fichier JSON conforme aux champs `places` du projet, avec un nouvel
identifiant, `demo_data: false`, `source_url`, `coordinates_source`, `visit_note`
et `planning_estimate: true`. Les durées et budgets doivent rester identifiés
comme estimations. Une photo locale peut être ajoutée sous `src/ui/assets/fes`
avec ses crédits ; sinon une illustration décorative est affichée.

```powershell
.venv\Scripts\python.exe -m scripts.review_places approve ID_DE_LA_PROPOSITION lieu_verifie.json
```

Le nouveau lieu rejoint le catalogue au prochain affichage et peut être proposé
par son contenu, même sans note. Aucune donnée client n'est générée pour le lancer.
L'outil d'approbation n'est pas accessible aux comptes dans l'interface.

## Scénario de soutenance reproductible

1. Ouvrir deux sessions de navigateur distinctes (par exemple normale et privée).
2. Créer `khalid.fes` et `lina.fes`, avec des goûts différents.
3. Khalid choisit « Jamais visité » pour un lieu ; constater que le nombre de
   notes reste nul. Il peut pourtant obtenir des suggestions de contenu.
4. Enregistrer une envie, se déconnecter puis se reconnecter : l'envie est conservée.
5. Rechercher Lina, envoyer une demande ; Lina l'accepte dans son compte.
6. Créer un groupe et inviter Lina. Montrer qu'elle n'influence pas le calcul
   avant d'avoir accepté l'invitation au groupe.
7. Après acceptation, générer des sorties et comparer les affinités des membres.
8. Partager un programme daté ; Lina confirme « Je viens » depuis son compte.
9. Ajouter un avis sur un lieu déclaré visité ; constater la mise à jour des
   suggestions. Le passage au collaboratif nécessite aussi des voisins exploitables.
10. Ouvrir la démonstration séparée pour inspecter les algorithmes et rappeler
    que ses résultats synthétiques ne mesurent pas la qualité pour des utilisateurs réels.

## Ce qui reste à évaluer

Les tests vérifient les règles de stockage, permissions, états et parcours, pas
la satisfaction réelle des visiteurs. Les priorités expérimentales sont :
contenu seul contre hybride adaptatif, taux de notes après visite, diversité,
satisfaction moyenne et minimale réellement déclarées après une sortie.
Un consentement au groupe n'est pas un avis positif sur tous ses lieux.

Les distances restent à vol d'oiseau, les temps sont indicatifs, les horaires et
conditions d'accès ne sont pas synchronisés. Le système ne garantit ni la
possibilité de pique-niquer dans un parc, ni une réservation, ni le meilleur
parcours sur l'ensemble de la ville. Une bonne présentation expose ces limites
et distingue clairement validation logicielle et validation du modèle.
