import numpy as np

from src.recommender.base import RatingModel


class FunkSVD(RatingModel):
    """SGD sur notes observées : p_u @ q_i, sans biais ni imputation."""
    def __init__(self, factors=8, epochs=80, learning_rate=.01, regularization=.03, seed=354):
        if factors < 1 or epochs < 1 or not 0 < learning_rate <= .1 or regularization < 0:
            raise ValueError('Paramètres de factorisation invalides.')
        self.factors, self.epochs = factors, epochs
        self.learning_rate, self.regularization, self.seed = learning_rate, regularization, seed

    def fit(self, ratings):
        super().fit(ratings)
        self.user_index = {u: n for n, u in enumerate(self.matrix.index)}
        self.item_index = {i: n for n, i in enumerate(self.matrix.columns)}
        rng = np.random.default_rng(self.seed)
        scale = np.sqrt(self.global_mean / self.factors)
        self.P = rng.normal(scale, .1, (len(self.user_index), self.factors))
        self.Q = rng.normal(scale, .1, (len(self.item_index), self.factors))
        observations = [(self.user_index[r.user_id], self.item_index[r.place_id], float(r.rating))
                        for r in ratings.itertuples()]
        self.loss_history = []
        for _ in range(self.epochs):
            for n in rng.permutation(len(observations)):
                u, i, rating = observations[n]
                p, q = self.P[u].copy(), self.Q[i].copy()
                error = rating - p @ q
                self.P[u] += self.learning_rate * (error * q - self.regularization * p)
                self.Q[i] += self.learning_rate * (error * p - self.regularization * q)
            errors = [(r - self.P[u] @ self.Q[i]) ** 2 for u, i, r in observations]
            self.loss_history.append(float(np.mean(errors)) if errors else 0.)
            if not np.isfinite(self.P).all() or not np.isfinite(self.Q).all():
                raise ValueError('Divergence SGD : réduire le taux d’apprentissage.')
        return self

    def predict(self, user, item):
        if user not in self.user_index or item not in self.item_index:
            return self.fallback(user, item)
        return float(np.clip(self.P[self.user_index[user]] @ self.Q[self.item_index[item]], 1, 5))
