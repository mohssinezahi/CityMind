import numpy as np
import pytest

from src.data.demo import generate_demo
from src.recommender.content_based import ContentBased
from src.recommender.user_based import UserBasedCF
from src.recommender.supervised import SupervisedContent
from src.recommender.hybrid import HybridRecommender, STRATEGIES


@pytest.fixture(scope='module')
def bundle():
    u, p, r = generate_demo()
    train = r[r.user_id != 'u01']
    content = ContentBased(u,p).fit(train)
    return u,p,train,content,HybridRecommender(UserBasedCF().fit(train),content)


def test_content_cold_start_and_vectors(bundle):
    u,p,r,cb,h = bundle
    assert cb.features.shape[0] == 35
    np.testing.assert_allclose(np.linalg.norm(cb.features,axis=1), 1)
    assert cb.predict('u01','p01') > cb.predict('u01','p02')
    assert 1 <= cb.predict('new','new') <= 5
    assert 1 <= ContentBased(u,p,'euclidean').fit(r).predict('u01','p01') <= 5


def test_weighted_and_switching(bundle):
    *_, h = bundle
    c = h.components('u02','p01')
    assert h.score('u02','p01',cold_fallback=False) == pytest.approx(.6*c['collaborative']+.4*c['content'])
    assert h.score('u01','p01') == h.content.score('u01','p01')
    assert h.score('u01','p01','switching') == h.content.score('u01','p01')


@pytest.mark.parametrize('strategy', STRATEGIES)
def test_all_hybrids_work(bundle, strategy):
    _,p,_,_,h = bundle
    result = h.rank('u02',list(p.place_id),strategy,n=5,candidate_count=8)
    assert len(result) == 5 and result.place_id.is_unique
    assert result.score.between(0,1).all()
    seen = set(h.ratings.query("user_id == 'u02'").place_id)
    assert not seen & set(result.place_id)
    if strategy == 'cascade':
        assert set(result.place_id) <= set(h.last_candidates)
    if strategy == 'mixed':
        assert result.origin.str.contains('Collaboratif|Contenu').all()


def test_supervised_oof_and_leave_one_out(bundle):
    _,_,r,cb,_ = bundle
    model = SupervisedContent(cb,'augmentation').fit(r)
    indices = []
    for train, hold in model.oof_folds:
        assert not set(train) & set(hold)
        indices.extend(hold)
    assert sorted(indices) == list(range(len(r)))
    # Vérification indépendante d'une prédiction OOF.
    train, hold = model.oof_folds[0]
    row = r.iloc[hold[0]]
    expected = UserBasedCF().fit(r.iloc[train]).predict(row.user_id,row.place_id)
    assert model.oof_predictions[hold[0]] == pytest.approx(expected)
    combination = SupervisedContent(cb,'combination').fit(r)
    row = r.iloc[0]
    stats = combination._statistics(row.user_id,row.place_id,row.rating)
    observed = r[(r.place_id == row.place_id) & (r.user_id != row.user_id)].rating.mean()
    assert stats[1]*5 == pytest.approx(observed)


def test_ridge_explanation_reconstructs_prediction(bundle):
    _,_,r,cb,_ = bundle
    for mode in ['content','combination','augmentation']:
        model = SupervisedContent(cb,mode).fit(r)
        details = model.explain('u02','p01')
        reconstructed = details['intercept']+sum(t['Contribution'] for t in details['terms'])+details['remainder']
        assert reconstructed == pytest.approx(details['raw'])
        assert np.clip(reconstructed,1,5) == pytest.approx(model.predict('u02','p01'))
