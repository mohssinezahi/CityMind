# Catalogue de Fès

`places.json` contient 35 lieux réels de Fès, leurs noms français, descriptions,
coordonnées, sources, conditions de visite et références des photos. Les images
sont livrées dans `src/ui/assets/fes/` : aucune requête externe n'est nécessaire
pour afficher les fiches ou les étapes de sortie.

Les profils et les 480 notes initiales restent des simulations, explicitement
signalées dans l'interface. Les notes sont conservées par identifiant lors de la
migration ; elles ne proviennent ni des établissements ni de leurs visiteurs.
Les catégories, mots-clés, niveaux de budget et durées sont des choix éditoriaux
de planification. Ils ne constituent pas des tarifs ou horaires vérifiés.

## Sources

Vérification des sources le 5 décembre 2026. Chaque entrée distingue :

- `source_url` : identité et description du lieu ;
- `coordinates_source` : position géographique du site, sans garantie d'entrée piétonne ;
- `photo_source`, `photo_credit`, `photo_license`, `photo_license_url` : attribution de la photo ;
- `photo_url` : fichier téléchargé depuis cette source ;
- `visit_note` : étape extérieure ou accès à confirmer selon le lieu.

Les monuments sont documentés dans les articles correspondants de Wikipédia,
avec photos Wikimedia Commons. Les réponses des API sont archivées dans
`sources/`. Dar Adiyel utilise les coordonnées de Wikidata Q96375951.
Le musée Al Batha utilise aussi la [fiche de la Fondation nationale des musées](https://www.fnm.ma/museums/44).

Les photos de [Café Clock](https://www.cafeclock.com/fez-gallery) proviennent de
sa galerie officielle de Fès ; ses coordonnées proviennent d'[OpenStreetMap](https://www.openstreetmap.org/node/2237379907).
La photo du [Fez Café](https://jardindesbiehn.com/le-restaurant-fez-cafe-au-jardin-des-biehn/)
et les [coordonnées du Jardin des Biehn](https://jardindesbiehn.com/contact-acces-au-jardin-des-biehn/)
proviennent du site de l'établissement. Ces deux photos ne sont pas présentées
comme des images sous licence ouverte.

Les photos sont téléchargées sans retouche depuis les versions servies par les
sources ; le cadrage d'affichage dépend de la carte. Les attributions et liens
de licence apparaissent dans l'interface. Une photo d'intérieur ne garantit pas
l'accès actuel à cet intérieur : les étapes concernées portent une note dédiée.

## Maintenance et reproductibilité

`python scripts/fetch_fes_sources.py` collecte les métadonnées publiques.
`python scripts/build_fes_catalog.py` construit le catalogue éditorial et télécharge
les photos sélectionnées. Ces outils de maintenance nécessitent Internet ; ils
ne sont jamais exécutés au lancement de l'application.

`src/data/fes.py` charge le catalogue et migre les lieux synthétiques d'origine
uniquement s'ils sont intacts et ne portent pas d'avis réel. La sauvegarde SQLite
précédant la migration conserve aussi les groupes. Les appels suivants ne
réécrivent pas les lieux déjà migrés. Les imports personnalisés restent conservés.

`data/demo` et `reports/` restent le benchmark synthétique historique. Pour
mesurer les modèles sur les lieux de Fès, utiliser « Exécuter les expériences sur
les données actuelles » dans l'espace académique. Les réglages initiaux du moteur
proviennent du benchmark historique, pas d'une validation sur des avis réels.
