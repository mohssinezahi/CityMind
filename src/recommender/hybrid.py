import numpy as np
import pandas as pd

from src.recommender.knn import select_neighbors
from src.recommender.supervised import SupervisedContent

STRATEGIES = {
    'weighted': 'Pondération', 'switching': 'Commutation', 'cascade': 'Cascade',
    'mixed': 'Mélange', 'combination': 'Combinaison de caractéristiques',
    'augmentation': 'Augmentation de caractéristiques', 'meta': 'Méta-niveau',
}


class HybridRecommender:
    def __init__(self, cf, content, alpha=.6, min_history=3):
        if not 0 <= alpha <= 1:
            raise ValueError('Alpha doit être compris entre 0 et 1.')
        self.cf, self.content, self.alpha, self.min_history = cf, content, alpha, min_history
        self.ratings = cf.ratings
        self.second_stages = {}

    def components(self, user, item):
        prediction, neighbors = self.cf.predict_details(user, item)
        count = int((self.ratings.user_id == user).sum())
        reliable = count >= self.min_history and bool(neighbors)
        cb, cf = self.content.score(user, item), (prediction-1)/4
        return {'collaborative': cf, 'content': cb, 'weighted': self.alpha*cf+(1-self.alpha)*cb,
                'reliable': reliable, 'neighbors': neighbors,
                'terms': self.content.matched_terms(user, item)}

    def _stage(self, strategy):
        if strategy not in self.second_stages:
            self.second_stages[strategy] = SupervisedContent(self.content, strategy, k=self.cf.k).fit(self.ratings)
        return self.second_stages[strategy]

    def meta_neighbors(self, user):
        p = self.content.profiles.get(user)
        if p is None or np.linalg.norm(p) == 0:
            return []
        similarities = {}
        for v, q in self.content.profiles.items():
            norm = np.linalg.norm(p) * np.linalg.norm(q)
            if v != user and norm:
                similarities[v] = float(p @ q / norm)
        return select_neighbors(similarities, self.cf.k, self.cf.threshold)

    def score(self, user, item, strategy='weighted', cold_fallback=True):
        if strategy not in STRATEGIES:
            raise ValueError('Stratégie hybride inconnue.')
        if strategy in ['combination', 'augmentation']:
            return self._stage(strategy).score(user, item)
        if strategy == 'meta':
            terms = [(s, float(self.cf.matrix.at[v, item])) for v, s in self.meta_neighbors(user)
                     if v in self.cf.matrix.index and item in self.cf.matrix.columns
                     and pd.notna(self.cf.matrix.at[v, item])]
            return (sum(s*r for s, r in terms)/sum(s for s, _ in terms)-1)/4 if terms else self.content.score(user, item)
        parts = self.components(user, item)
        if strategy == 'switching':
            return parts['collaborative'] if parts['reliable'] else parts['content']
        if strategy in ['cascade', 'mixed']:
            # Ces deux stratégies définissent une liste ; voir rank() pour les sélections.
            return parts['content'] if strategy == 'cascade' else parts['weighted']
        if cold_fallback and not parts['reliable']:
            return parts['content']
        return parts['weighted']

    def rank(self, user, items, strategy='weighted', n=10, exclude_seen=True, candidate_count=15):
        seen = set(self.ratings.loc[self.ratings.user_id == user, 'place_id']) if exclude_seen else set()
        items = [i for i in items if i not in seen]
        cf_order = sorted(items, key=lambda i: (-self.cf.score(user, i), i))
        cb_order = sorted(items, key=lambda i: (-self.content.score(user, i), i))
        self.last_candidates = []
        origins = {}
        if strategy == 'cascade':
            self.last_candidates = cf_order[:max(n, candidate_count)]
            ordered = sorted(self.last_candidates, key=lambda i: (-self.content.score(user, i), i))
            origins = {i: 'Candidature collaborative → classement contenu' for i in ordered}
        elif strategy == 'mixed':
            ordered = []
            cf_list, cb_list = cf_order[:n], cb_order[:n]
            for pair in zip(cf_list, cb_list):
                for item in pair:
                    if item not in ordered:
                        ordered.append(item)
            origins = {i: ' + '.join(label for label, source in [('Collaboratif',cf_list), ('Contenu',cb_list)]
                                     if i in source) for i in ordered}
        else:
            ordered = sorted(items, key=lambda i: (-self.score(user, i, strategy), i))
        return pd.DataFrame([{'place_id': i, 'score': self.score(user, i, strategy),
            'origin': origins.get(i, STRATEGIES[strategy])} for i in ordered[:n]],
            columns=['place_id', 'score', 'origin'])
