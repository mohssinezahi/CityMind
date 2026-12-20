"""Recommandations des comptes réels : signaux explicites et envies séparés."""
import numpy as np
import pandas as pd

from src.recommender.content_based import ContentBased
from src.recommender.user_based import UserBasedCF


class PersonalRecommender:
    def __init__(self,users,places,ratings,signals):
        if ratings.demo_data.any() or users.demo_data.any():
            raise ValueError('Les données simulées ne sont pas admises dans le moteur personnel.')
        self.users,self.places,self.ratings=users,places,ratings
        self.content=ContentBased(users,places).fit(ratings)
        self.cf=UserBasedCF(k=5,metric='pearson',min_common=3).fit(ratings)
        self.counts=ratings.groupby('user_id').size().to_dict()
        self.saved={}
        for user,rows in signals.groupby('user_id'):
            ids=[i for i in rows.loc[(rows.saved==1)&(rows.hidden==0),'place_id'] if i in self.content.item_index]
            self.saved[user]=ids
            # Une envie est un signal faible de contenu, jamais une note inventée.
            if ids and user in self.content.profiles:
                vectors=[self.content.features[self.content.item_index[i]] for i in ids]
                self.content.profiles[user]=self.content.profiles[user]+.15*np.mean(vectors,axis=0)

    def components(self,user,item):
        content=self.content.score(user,item)
        prediction,neighbors=self.cf.predict_details(user,item)
        history=self.counts.get(user,0)
        alpha=.5*min(1.,history/10)*min(1.,len(neighbors)/3) if history>=3 and neighbors else 0.
        return dict(content=content,collaborative=(prediction-1)/4,alpha=alpha,
                    score=(1-alpha)*content+alpha*(prediction-1)/4,neighbors=len(neighbors))

    def score(self,user,item):
        return self.components(user,item)['score']

    def reason(self,user,item):
        parts=self.components(user,item)
        terms=[t for t in self.content.matched_terms(user,item,10) if 'prix_' not in t][:3]
        if parts['alpha']:
            return 'Vos goûts et les avis de personnes aux préférences proches.'
        if terms:
            return 'Dans vos envies : '+', '.join(terms)+'.'
        if self.saved.get(user):
            return 'Une piste inspirée de vos envies enregistrées.'
        if self.content.category_affinity(user,item)>.5:
            return 'Une catégorie que vous aimez.'
        return 'Une idée à découvrir pour préciser vos goûts.'

    def rank(self,user,items):
        """Diversification légère du fil (MMR), sans modifier la note d'affinité."""
        remaining=list(items)
        scores={i:self.score(user,i) for i in remaining}
        chosen=[]
        idx=self.content.item_index
        while remaining:
            def objective(i):
                novelty=1-max((self.content.item_similarities[idx[i],idx[j]] for j in chosen),default=0)
                return .85*scores[i]+.15*novelty
            best=max(remaining,key=lambda i:(objective(i),scores[i],i))
            chosen.append(best)
            remaining.remove(best)
        return pd.DataFrame([dict(place_id=i,score=scores[i],reason=self.reason(user,i)) for i in chosen],
                            columns=['place_id','score','reason'])
