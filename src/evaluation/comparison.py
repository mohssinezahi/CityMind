import numpy as np
import pandas as pd

from src.evaluation.metrics import rating_metrics, ranking_metrics, intra_list_diversity
from src.evaluation.validation import split_ratings
from src.recommender.user_based import UserBasedCF
from src.recommender.item_based import ItemBasedCF
from src.recommender.content_based import ContentBased
from src.recommender.funk_svd import FunkSVD
from src.recommender.nmf import MaskedNMF
from src.recommender.supervised import SupervisedContent
from src.recommender.hybrid import HybridRecommender, STRATEGIES
from src.group.route_optimizer import optimize_routes, RouteConfig


def tune_knn(train, validation, ks=(2,3,5,8,12), metrics=('cosine','pearson','euclidean','manhattan')):
    if validation.empty:
        raise ValueError('Pas assez de notes pour créer un jeu de validation.')
    rows = []
    for metric in metrics:
        for k in ks:
            model = UserBasedCF(k=k,metric=metric).fit(train)
            predictions = [model.predict(r.user_id,r.place_id) for r in validation.itertuples()]
            rows.append({'K':k,'Mesure':metric,**rating_metrics(validation.rating,predictions)})
    return pd.DataFrame(rows).sort_values(['RMSE','MAE','K','Mesure']).reset_index(drop=True)


def tune_alpha(users, places, train, validation, k, metric):
    cb = ContentBased(users,places).fit(train)
    cf = UserBasedCF(k=k,metric=metric).fit(train)
    rows = []
    for alpha in [0.,.25,.5,.75,1.]:
        hybrid = HybridRecommender(cf,cb,alpha)
        predictions = [1+4*hybrid.score(r.user_id,r.place_id) for r in validation.itertuples()]
        rows.append({'Alpha':alpha,**rating_metrics(validation.rating,predictions)})
    return pd.DataFrame(rows).sort_values(['RMSE','Alpha']).reset_index(drop=True)


def run_experiment(users, places, ratings, seed=354, ranking_k=5, factors=8, epochs=60, progress=None):
    train,val,test = split_ratings(ratings,seed)
    if val.empty or test.empty:
        raise ValueError('Évaluation impossible : au moins un profil avec quatre notes est nécessaire.')
    if progress:
        progress('Sélection de K et de la mesure sur validation…')
    knn = tune_knn(train,val)
    best_k,best_metric = int(knn.iloc[0].K),str(knn.iloc[0].Mesure)
    alphas = tune_alpha(users,places,train,val,best_k,best_metric)
    alpha = float(alphas.iloc[0].Alpha)
    final_train = pd.concat([train,val],ignore_index=True)
    cb = ContentBased(users,places).fit(final_train)
    cf = UserBasedCF(k=best_k,metric=best_metric).fit(final_train)
    hybrid = HybridRecommender(cf,cb,alpha)
    models = {'Collaboratif utilisateurs':cf,
        'Collaboratif lieux':ItemBasedCF(k=best_k).fit(final_train),
        'FunkSVD':FunkSVD(factors=factors,epochs=epochs,seed=seed).fit(final_train),
        'NMF masquée':MaskedNMF(factors=factors,epochs=epochs,seed=seed).fit(final_train),
        'Contenu TF-IDF cosinus':cb,
        'Contenu TF-IDF euclidien':ContentBased(users,places,'euclidean').fit(final_train),
        'Régression Ridge':SupervisedContent(cb).fit(final_train)}
    entries = [(label,model,None) for label,model in models.items()]
    entries += [(f'Hybride · {label}',hybrid,strategy) for strategy,label in STRATEGIES.items()]
    rows = []
    ids = list(places.place_id)
    for label,model,strategy in entries:
        if progress:
            progress(f'Évaluation : {label}…')
        # Cascade/mélange produisent une liste ; aucune pseudo-erreur de notes inventée.
        errors = {'MAE':np.nan,'RMSE':np.nan}
        if strategy not in ['cascade','mixed']:
            predictions = [(model.predict(r.user_id,r.place_id) if strategy is None else
                            1+4*model.score(r.user_id,r.place_id,strategy)) for r in test.itertuples()]
            errors = rating_metrics(test.rating,predictions)
        ranked_metrics,diversities,covered = [],[],set()
        for user,held in test.groupby('user_id'):
            ranking = model.recommend(user,ids,ranking_k) if strategy is None else model.rank(user,ids,strategy,ranking_k)
            recommended = list(ranking.place_id)
            covered.update(recommended)
            diversities.append(intra_list_diversity(recommended,cb))
            relevant = set(held.loc[held.rating>=4,'place_id'])
            if relevant:
                ranked_metrics.append(ranking_metrics(recommended,relevant,ranking_k))
        averaged = {metric:float(np.mean([r[metric] for r in ranked_metrics])) if ranked_metrics else np.nan
                    for metric in ['Precision@K','Recall@K','F1@K']}
        rows.append({'Modèle':label,**errors,**averaged,'Couverture':len(covered)/len(ids),
            'Diversité intra-liste':float(np.mean(diversities)), 'Utilisateurs pertinents':len(ranked_metrics)})
    if progress:
        progress('Analyse de l’équité des itinéraires…')
    members = list(users.user_id[:3])
    preferences = pd.DataFrame([[hybrid.score(u,i) for i in ids] for u in members],index=members,columns=ids)
    group_rows = []
    for fairness in [0.,.5,1.]:
        result = optimize_routes(places.set_index('place_id'),preferences,cb,
            RouteConfig(fairness=fairness,time_budget=360,max_distance=8,max_leg=4))
        if result['routes']:
            route = result['routes'][0]
            s = route['satisfaction']
            group_rows.append({'Équité λ':fairness,'Moyenne':s['mean'],'Minimum':s['minimum'],
                'Écart-type':s['std'],'Écart':s['gap'],'Jain':s['jain'],'Distance (km)':route['distance'],
                'Diversité':route['diversity'],'Étapes':' → '.join(route['items'])})
    return {'comparison':pd.DataFrame(rows),'knn':knn,'alpha':alphas,'groups':pd.DataFrame(group_rows),
        'settings':{'seed':seed,'train':len(train),'validation':len(val),'test':len(test),'final_train':len(final_train),
            'K':best_k,'metric':best_metric,'alpha':alpha,'ranking_k':ranking_k,'factors':factors,'epochs':epochs,
            'group_members':members}}
