from itertools import permutations

import numpy as np
import pandas as pd
import pytest

from src.data.demo import generate_demo
from src.data.loader import load_csv_bundle
from src.recommender.content_based import ContentBased
from src.recommender.user_based import UserBasedCF
from src.recommender.item_based import ItemBasedCF
from src.recommender.hybrid import HybridRecommender
from src.recommender.funk_svd import FunkSVD
from src.recommender.nmf import MaskedNMF
from src.recommender.supervised import SupervisedContent
from src.group.route_optimizer import RouteConfig,optimize_routes,haversine


def test_empty_history_all_models_finite():
    u,p,r = generate_demo()
    empty = r.iloc[:0]
    cb = ContentBased(u,p).fit(empty)
    cf = UserBasedCF().fit(empty)
    models = [cf,ItemBasedCF().fit(empty),FunkSVD(epochs=2).fit(empty),MaskedNMF(epochs=2).fit(empty),
              cb,SupervisedContent(cb).fit(empty)]
    for model in models:
        assert 1 <= model.predict('u01','p01') <= 5
        assert 1 <= model.predict('new','new') <= 5
    hybrid = HybridRecommender(cf,cb)
    assert hybrid.score('u01','p01') == cb.score('u01','p01')
    assert hybrid.rank('u01',list(p.place_id),'meta',3).score.between(0,1).all()


def test_new_catalog_item_and_unreliable_neighbors():
    u,p,r = generate_demo()
    train = r[r.place_id != 'p01']
    cb = ContentBased(u,p).fit(train)
    cf = UserBasedCF(threshold=1.).fit(train)
    h = HybridRecommender(cf,cb)
    assert not h.components('u01','p01')['reliable']
    assert h.score('u01','p01','switching') == cb.score('u01','p01')
    for alpha in [0.,1.]:
        model = HybridRecommender(cf,cb,alpha)
        assert model.score('u02','p02',cold_fallback=False) == pytest.approx(
            cf.score('u02','p02') if alpha else cb.score('u02','p02'))


def test_route_matches_independent_permutation_oracle():
    u,p,r = generate_demo()
    cb = ContentBased(u,p).fit(r)
    p = p.set_index('place_id').iloc[:3]
    preferences = pd.DataFrame(.7,index=['u01','u02','u03'],columns=p.index)
    start = (33.58,-7.62)
    config = RouteConfig(max_distance=20,max_leg=20,time_budget=1000,start=start)
    route = optimize_routes(p,preferences,cb,config)['routes'][0]
    def distance(order):
        points = [start]+[tuple(p.loc[i,['latitude','longitude']]) for i in order]
        return sum(haversine(a,b) for a,b in zip(points,points[1:]))
    assert route['distance'] == pytest.approx(min(distance(order) for order in permutations(p.index)))
    # Distance juste trop faible : aucun résultat strict ; alternative explicitement séparée.
    limit = route['distance']*.75
    relaxed = optimize_routes(p,preferences,cb,RouteConfig(max_distance=limit,max_leg=20,time_budget=1000,start=start))
    assert not relaxed['routes'] and relaxed['relaxed_routes']
    assert relaxed['relaxed_routes'][0]['distance'] > limit


def test_bundle_csv_loads():
    from pathlib import Path
    u,p,r = load_csv_bundle(Path(__file__).resolve().parents[1]/'data'/'demo')
    assert len(r)==480 and u.demo_data.all() and p.demo_data.all()


def test_oof_prediction_independent_of_own_label():
    u,p,r = generate_demo()
    r = r.iloc[:60].copy()
    cb = ContentBased(u,p).fit(r)
    original = SupervisedContent(cb,'augmentation').fit(r)
    changed = r.copy()
    changed.loc[changed.index[0],'rating'] = 1 if r.iloc[0].rating != 1 else 5
    replacement = SupervisedContent(cb,'augmentation').fit(changed)
    assert original.oof_predictions[0] == replacement.oof_predictions[0]
