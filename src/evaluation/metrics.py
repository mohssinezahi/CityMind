from itertools import combinations

import numpy as np


def rating_metrics(truth, predictions):
    truth, predictions = np.asarray(truth,float), np.asarray(predictions,float)
    if truth.shape != predictions.shape or not truth.size:
        raise ValueError('Notes et prédictions de même taille non vide requises.')
    if not np.isfinite(truth).all() or not np.isfinite(predictions).all():
        raise ValueError('Les métriques exigent des valeurs finies.')
    delta = truth-predictions
    return {'MAE':float(np.abs(delta).mean()), 'RMSE':float(np.sqrt(np.square(delta).mean()))}


def ranking_metrics(recommended, relevant, k=5):
    if k < 1:
        raise ValueError('K positif requis.')
    top = list(dict.fromkeys(recommended))[:k]
    relevant = set(relevant)
    hits = len(set(top)&relevant)
    precision, recall = hits/k, hits/len(relevant) if relevant else 0.
    return {'Precision@K':precision,'Recall@K':recall,
            'F1@K':2*precision*recall/(precision+recall) if precision+recall else 0.}


def intra_list_diversity(items, content):
    pairs = list(combinations(items,2))
    return float(np.mean([1-content.item_similarities[content.item_index[a],content.item_index[b]]
                          for a,b in pairs])) if pairs else 0.
