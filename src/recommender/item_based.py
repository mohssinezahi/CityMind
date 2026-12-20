from src.recommender.base import RatingModel
from src.recommender.knn import select_neighbors
from src.recommender.similarity import similarity_matrix


class ItemBasedCF(RatingModel):
    def __init__(self, k=5, threshold=0., min_common=2):
        select_neighbors({}, k, threshold)
        self.k, self.threshold, self.min_common = k, threshold, min_common

    def fit(self, ratings):
        super().fit(ratings)
        self.similarities = similarity_matrix(self.matrix.T, 'cosine', self.min_common)
        return self

    def predict_details(self, user, item):
        if user not in self.matrix.index or item not in self.similarities.index:
            return self.fallback(user, item), []
        seen = self.matrix.loc[user].dropna().drop(item, errors='ignore')
        neighbors = select_neighbors(self.similarities.loc[item, seen.index].to_dict(), self.k, self.threshold)
        terms = [{'neighbor': j, 'similarity': s, 'rating': float(seen[j])} for j, s in neighbors]
        if not terms:
            return self.fallback(user, item), []
        return sum(t['similarity'] * t['rating'] for t in terms) / sum(t['similarity'] for t in terms), terms

    def predict(self, user, item):
        return self.predict_details(user, item)[0]
