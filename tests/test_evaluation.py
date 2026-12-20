import numpy as np
import pytest

from src.data.demo import generate_demo
from src.evaluation.validation import split_ratings
from src.evaluation.metrics import rating_metrics, ranking_metrics
from src.evaluation.comparison import tune_knn


def test_metrics_known_answers():
    assert rating_metrics([1,5],[2,3]) == {'MAE':1.5,'RMSE':np.sqrt(2.5)}
    m = ranking_metrics(['a','b','c'],{'a','d'},3)
    assert m['Precision@K'] == pytest.approx(1/3)
    assert m['Recall@K'] == .5 and m['F1@K'] == .4


def test_split_no_leakage_and_validation():
    r = generate_demo()[2]
    train,val,test = split_ratings(r)
    keys = [set(zip(f.user_id,f.place_id)) for f in [train,val,test]]
    assert not keys[0]&keys[1] and not keys[0]&keys[2] and not keys[1]&keys[2]
    assert len(train)+len(val)+len(test) == len(r)
    assert len(train) == 360 and len(val) == len(test) == 60
    table = tune_knn(train,val,ks=[2,5],metrics=['cosine'])
    assert len(table) == 2 and table.RMSE.is_monotonic_increasing


def test_full_experiment_never_fits_test_interactions(monkeypatch):
    from src.recommender.base import RatingModel
    from src.evaluation.comparison import run_experiment
    u,p,r = generate_demo()
    test = split_ratings(r)[2]
    held_out = set(zip(test.user_id,test.place_id))
    original = RatingModel.fit
    sizes = []
    def checked_fit(self,frame):
        assert not held_out & set(zip(frame.user_id,frame.place_id))
        sizes.append(len(frame))
        return original(self,frame)
    monkeypatch.setattr(RatingModel,'fit',checked_fit)
    result = run_experiment(u,p,r,epochs=10,factors=3)
    assert max(sizes) == 420
    assert len(result['comparison']) == 14
    assert result['comparison'].RMSE.notna().sum() == 12
    assert len(result['groups']) == 3
