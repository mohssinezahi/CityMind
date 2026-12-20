"""Ridge sur métadonnées et préférences explicites, avec extensions sans fuite cible."""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold

from src.recommender.base import RatingModel
from src.recommender.user_based import UserBasedCF


class SupervisedContent(RatingModel):
    def __init__(self, content, mode='content', k=5, seed=354):
        if mode not in ['content', 'combination', 'augmentation']:
            raise ValueError('Mode supervisé inconnu.')
        self.content, self.mode, self.k, self.seed = content, mode, k, seed

    def _base_features(self, user, item):
        size = self.content.features.shape[1]
        p = self.content.explicit_profiles.get(user, np.zeros(size))
        norm = np.linalg.norm(p)
        p = p / norm if norm else p
        if item in self.content.item_index:
            q = self.content.features[self.content.item_index[item]]
            row = self.content.places.loc[item]
            structured = [row.price_level / 4, row.average_duration / 120,
                          self.content.category_affinity(user, item)]
        else:
            q, structured = np.zeros(size), [.5, .5, .5]
        return np.concatenate([p, q, p*q, structured])

    def _statistics(self, user, item, exclude_rating=None):
        """En entraînement, retrait de la ligne cible de TOUTES les statistiques."""
        subtract = 1 if exclude_rating is not None else 0
        value = exclude_rating if exclude_rating is not None else 0.
        count = self.total_count - subtract
        global_mean = (self.total_sum-value)/count if count else 3.
        uc, us = self.user_stats.get(user, (0, 0.))
        ic, its = self.item_stats.get(item, (0, 0.))
        uc, ic = uc-subtract, ic-subtract
        return [(us-value)/uc/5 if uc else global_mean/5,
                (its-value)/ic/5 if ic else global_mean/5,
                np.log1p(max(uc, 0))/5, np.log1p(max(ic, 0))/5]

    def fit(self, ratings):
        super().fit(ratings)
        self.user_stats = {u: (len(g), float(g.rating.sum())) for u, g in ratings.groupby('user_id')}
        self.item_stats = {i: (len(g), float(g.rating.sum())) for i, g in ratings.groupby('place_id')}
        self.total_count, self.total_sum = len(ratings), float(ratings.rating.sum())
        records = list(ratings.itertuples())
        self.oof_predictions = np.full(len(ratings), 3.)
        self.oof_folds = []
        if self.mode == 'augmentation':
            if len(ratings) >= 2:
                for train_idx, hold_idx in KFold(n_splits=min(3, len(ratings)), shuffle=True,
                                               random_state=self.seed).split(ratings):
                    model = UserBasedCF(k=self.k).fit(ratings.iloc[train_idx])
                    self.oof_folds.append((train_idx.copy(), hold_idx.copy()))
                    for idx in hold_idx:
                        row = records[idx]
                        self.oof_predictions[idx] = model.predict(row.user_id, row.place_id)
            self.cf = UserBasedCF(k=self.k).fit(ratings)
        X = []
        for idx, row in enumerate(records):
            features = self._base_features(row.user_id, row.place_id)
            if self.mode == 'combination':
                features = np.r_[features, self._statistics(row.user_id, row.place_id, row.rating)]
            if self.mode == 'augmentation':
                features = np.r_[features, (self.oof_predictions[idx]-1)/4]
            X.append(features)
        self.regressor = Ridge(alpha=2., solver='lsqr') if X else None
        if X:
            self.regressor.fit(np.asarray(X), ratings.rating.to_numpy(float))
        return self

    def feature_vector(self, user, item):
        features = self._base_features(user, item)
        if self.mode == 'combination':
            features = np.r_[features, self._statistics(user, item)]
        if self.mode == 'augmentation':
            features = np.r_[features, self.cf.score(user, item)]
        return features

    def predict(self, user, item):
        if self.regressor is None:
            return self.content.predict(user, item)
        features = self.feature_vector(user, item)
        return float(np.clip(self.regressor.predict(features.reshape(1, -1))[0], 1, 5))

    def explain(self, user, item, top=10):
        """Décomposition exacte d'une prédiction linéaire, avant bornage."""
        if self.regressor is None:
            return {'fallback':True,'prediction':self.predict(user,item),'terms':[]}
        vocabulary = self.content.vectorizer.get_feature_names_out()
        names = [f'{prefix} · {word}' for prefix in ['Préférence explicite','Contenu du lieu','Interaction profil–lieu']
                 for word in vocabulary]
        names += ['Prix / 4','Durée / 120','Affinité de catégorie']
        if self.mode == 'combination':
            names += ['Moyenne utilisateur / 5','Moyenne lieu / 5','Fréquence utilisateur','Fréquence lieu']
        if self.mode == 'augmentation':
            names += ['Prédiction collaborative auxiliaire normalisée']
        features = self.feature_vector(user,item)
        products = features*self.regressor.coef_
        selected = np.argsort(-np.abs(products))[:top]
        terms = [{'Caractéristique':names[i],'Valeur':float(features[i]),
                  'Coefficient':float(self.regressor.coef_[i]),'Contribution':float(products[i])} for i in selected]
        intercept = float(self.regressor.intercept_)
        return {'fallback':False,'intercept':intercept,'terms':terms,
            'remainder':float(products.sum()-products[selected].sum()),
            'raw':float(intercept+products.sum()),'prediction':self.predict(user,item)}
