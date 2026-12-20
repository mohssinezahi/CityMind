from itertools import combinations

import numpy as np


def diversity(items, places, content):
    if len(items) < 2:
        return 0.
    category_coverage = places.loc[items, 'category'].nunique() / len(items)
    dissimilarities = [1-content.item_similarities[content.item_index[a], content.item_index[b]]
                       for a,b in combinations(items,2)]
    return float(np.clip(.5*category_coverage+.5*np.mean(dissimilarities),0,1))
