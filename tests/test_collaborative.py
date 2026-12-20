import numpy as np
import pandas as pd
import pytest

from src.recommender.similarity import similarity, jaccard
from src.recommender.knn import select_neighbors
from src.recommender.user_based import UserBasedCF
from src.recommender.item_based import ItemBasedCF


@pytest.fixture
def ratings():
    return pd.DataFrame([('a','x',5),('a','y',1),('b','x',5),('b','y',1),('b','z',4),
        ('c','x',1),('c','y',5),('c','z',2)], columns=['user_id','place_id','rating'])


def test_similarities():
    assert similarity([1,2,np.nan], [1,2,5]) == pytest.approx(1)
    assert similarity([1,np.nan], [1,3]) == 0
    assert similarity([1,5], [5,1], 'pearson') == pytest.approx(-1)
    assert similarity([2,2], [3,3], 'pearson') == 0
    assert similarity([1,2], [4,6], 'euclidean') == pytest.approx(1/6)
    assert similarity([1,2], [4,6], 'manhattan') == pytest.approx(1/8)
    assert jaccard(['x','y'], ['y','z']) == pytest.approx(1/3)
    assert select_neighbors({'a':-.9,'b':.2,'c':.8,'d':.6},2,.3) == [('c',.8),('d',.6)]


def test_user_formula_and_missing(ratings):
    model = UserBasedCF(k=1).fit(ratings)
    assert np.isnan(model.matrix.at['a','z'])
    assert model.predict('a','z') == 4
    assert model.predict('new','new') == pytest.approx(ratings.rating.mean())
    assert model.neighbors('new') == []
    pred, terms = UserBasedCF(k=2).fit(ratings).predict_details('a','z')
    assert pred == pytest.approx(sum(t['similarity']*t['rating'] for t in terms)/sum(t['similarity'] for t in terms))


def test_item_formula(ratings):
    model = ItemBasedCF(k=2).fit(ratings)
    pred, terms = model.predict_details('a','z')
    assert len(terms) == 2
    assert pred == pytest.approx(sum(t['similarity']*t['rating'] for t in terms)/sum(t['similarity'] for t in terms))
    assert 1 <= model.predict('new','new') <= 5
