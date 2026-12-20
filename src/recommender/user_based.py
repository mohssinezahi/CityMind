from src.recommender.base import RatingModel
from src.recommender.knn import select_neighbors
from src.recommender.similarity import similarity_matrix


class UserBasedCF(RatingModel):
    def __init__(self, k=5, metric='cosine', threshold=0., min_common=2):
        select_neighbors({}, k, threshold)
        self.k, self.metric, self.threshold, self.min_common = k, metric, threshold, min_common

    def fit(self, ratings):
        super().fit(ratings)
        self.similarities = similarity_matrix(self.matrix, self.metric, self.min_common)
        return self

    def neighbors(self, user, item=None):
        if user not in self.similarities.index:
            return []
        sims = self.similarities.loc[user].drop(user).to_dict()
        if item is not None:
            if item not in self.matrix.columns:
                return []
            sims = {u: s for u, s in sims.items() if self.matrix.at[u, item] == self.matrix.at[u, item]}
        return select_neighbors(sims, self.k, self.threshold)

    def predict_details(self, user, item):
        neighbors = self.neighbors(user, item)
        if not neighbors:
            return self.fallback(user, item), []
        terms = [{'neighbor': v, 'similarity': s, 'rating': float(self.matrix.at[v, item])}
                 for v, s in neighbors]
        return sum(t['similarity'] * t['rating'] for t in terms) / sum(t['similarity'] for t in terms), terms

    def predict(self, user, item):
        return self.predict_details(user, item)[0]
