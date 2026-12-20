import numpy as np
import pandas as pd


def interaction_matrix(ratings, users=None, items=None):
    matrix = ratings.pivot(index='user_id', columns='place_id', values='rating').astype(float)
    return matrix.reindex(index=users if users is not None else matrix.index,
                          columns=items if items is not None else matrix.columns)


class RatingModel:
    def fit(self, ratings):
        self.ratings = ratings.copy()
        self.matrix = interaction_matrix(ratings)
        self.global_mean = float(ratings.rating.mean()) if len(ratings) else 3.
        self.item_means = ratings.groupby('place_id').rating.mean().to_dict()
        self.user_means = ratings.groupby('user_id').rating.mean().to_dict()
        return self

    def fallback(self, user, item):
        return float(np.clip(self.item_means.get(item, self.user_means.get(user, self.global_mean)), 1, 5))

    def score(self, user, item):
        return (self.predict(user, item) - 1) / 4

    def recommend(self, user, items, n=10, exclude_seen=True):
        seen = set(self.ratings.loc[self.ratings.user_id == user, 'place_id']) if exclude_seen else set()
        rows = [(item, self.predict(user, item)) for item in items if item not in seen]
        return pd.DataFrame(rows, columns=['place_id', 'prediction']).sort_values(
            ['prediction', 'place_id'], ascending=[False, True]).head(n)
