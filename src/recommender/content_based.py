import json

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.recommender.base import RatingModel


class ContentBased(RatingModel):
    def __init__(self, users, places, metric='cosine'):
        if metric not in ['cosine', 'euclidean']:
            raise ValueError('Mesure de contenu inconnue.')
        self.users = users.set_index('user_id')
        self.places = places.set_index('place_id')
        self.metric = metric
        self.ids = list(self.places.index)
        self.item_index = {i: n for n, i in enumerate(self.ids)}
        texts = places.apply(lambda r: ' '.join(str(r.get(c, '')) for c in
            ['name', 'category', 'description', 'tags', 'experience_type']) + f' prix_{r.price_level}', axis=1)
        self.vectorizer = TfidfVectorizer(strip_accents='unicode', ngram_range=(1, 2), max_features=600)
        self.features = self.vectorizer.fit_transform(texts).toarray()
        self.item_similarities = cosine_similarity(self.features)
        self.explicit_profiles = {u: self._explicit(u) for u in self.users.index}

    def _explicit(self, user):
        row = self.users.loc[user]
        profile = self.vectorizer.transform([str(row.preferred_tags)]).toarray()[0]
        weights = json.loads(row.category_weights)
        disliked = str(row.disliked_categories).split('|')
        for category in self.places.category.unique():
            indices = np.flatnonzero(self.places.category.to_numpy() == category)
            weight = -1. if category in disliked else weights.get(category, .5) - .5
            profile = profile + 2 * weight * self.features[indices].mean(axis=0)
        return profile

    def fit(self, ratings):
        super().fit(ratings)
        self.profiles = {u: p.copy() for u, p in self.explicit_profiles.items()}
        for user, rows in ratings.groupby('user_id'):
            profile = self.profiles.get(user, np.zeros(self.features.shape[1]))
            contributions = [(float(r.rating) - 3) / 2 * self.features[self.item_index[r.place_id]]
                             for r in rows.itertuples() if r.place_id in self.item_index]
            if contributions:
                profile = profile + np.mean(contributions, axis=0)
            self.profiles[user] = profile
        return self

    def category_affinity(self, user, item):
        if user not in self.users.index or item not in self.places.index:
            return .5
        row, category = self.users.loc[user], self.places.at[item, 'category']
        if category in str(row.disliked_categories).split('|'):
            return 0.
        return float(json.loads(row.category_weights).get(category, .5))

    def content_similarity(self, user, item):
        p = self.profiles.get(user)
        if p is None or item not in self.item_index or np.linalg.norm(p) < 1e-12:
            return .5
        p = p / np.linalg.norm(p)
        q = self.features[self.item_index[item]]
        if self.metric == 'euclidean':
            return float(np.clip(1 - np.linalg.norm(p - q) / 2, 0, 1))
        return float(np.clip(p @ q, 0, 1))

    def score(self, user, item):
        return .65 * self.content_similarity(user, item) + .35 * self.category_affinity(user, item)

    def predict(self, user, item):
        return 1 + 4 * self.score(user, item)

    def similar_items(self, item, k=5):
        if item not in self.item_index:
            return []
        sims = self.item_similarities[self.item_index[item]]
        return sorted([(i, float(sims[j])) for j, i in enumerate(self.ids) if i != item],
                      key=lambda x: (-x[1], x[0]))[:k]

    def matched_terms(self, user, item, n=6):
        if user not in self.profiles or item not in self.item_index:
            return []
        contributions = self.profiles[user] * self.features[self.item_index[item]]
        terms = self.vectorizer.get_feature_names_out()
        return [str(terms[i]) for i in np.argsort(-contributions)[:n] if contributions[i] > 0]
