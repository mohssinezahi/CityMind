import numpy as np

from src.recommender.base import RatingModel


class MaskedNMF(RatingModel):
    """Mises à jour multiplicatives de ||M*(R-PQ)||² + régularisation L2."""
    def __init__(self, factors=8, epochs=100, regularization=.03, seed=354):
        if factors < 1 or epochs < 1 or regularization < 0:
            raise ValueError('Paramètres NMF invalides.')
        self.factors, self.epochs, self.regularization, self.seed = factors, epochs, regularization, seed

    def fit(self, ratings):
        super().fit(ratings)
        self.user_index = {u: n for n, u in enumerate(self.matrix.index)}
        self.item_index = {i: n for n, i in enumerate(self.matrix.columns)}
        values = self.matrix.to_numpy()
        self.mask = np.isfinite(values).astype(float)
        # Zéro est seulement un tampon algébrique, toujours multiplié par M.
        observed = np.nan_to_num(values, nan=0.)
        rng = np.random.default_rng(self.seed)
        scale = np.sqrt(self.global_mean / self.factors)
        self.P = rng.uniform(.5, 1.5, (len(values), self.factors)) * scale
        self.Q = rng.uniform(.5, 1.5, (self.factors, values.shape[1])) * scale
        self.loss_history = []
        eps = 1e-12
        for _ in range(self.epochs):
            self.P *= (observed @ self.Q.T) / (
                (self.mask * (self.P @ self.Q)) @ self.Q.T + self.regularization * self.P + eps)
            self.Q *= (self.P.T @ observed) / (
                self.P.T @ (self.mask * (self.P @ self.Q)) + self.regularization * self.Q + eps)
            loss = np.square(self.mask * (observed - self.P @ self.Q)).sum() / max(self.mask.sum(), 1)
            self.loss_history.append(float(loss))
        return self

    def predict(self, user, item):
        if user not in self.user_index or item not in self.item_index:
            return self.fallback(user, item)
        return float(np.clip(self.P[self.user_index[user]] @ self.Q[:, self.item_index[item]], 1, 5))
