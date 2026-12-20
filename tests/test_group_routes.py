import numpy as np
import pandas as pd
import pytest

from src.data.demo import generate_demo
from src.group.group_satisfaction import group_satisfaction
from src.group.fairness import jain_index
from src.group.route_optimizer import haversine, optimize_routes, RouteConfig
from src.recommender.content_based import ContentBased


def test_fairness():
    result = group_satisfaction([[1,1],[0,0]],.75)
    assert result['mean'] == .5 and result['minimum'] == 0
    assert result['group'] == .125 and result['gap'] == 1 and result['std'] == .5
    assert jain_index([1,0]) == .5 and jain_index([0,0]) == 1
    # Le compromis équilibré gagne lorsque l'équité domine.
    balanced = group_satisfaction([[.4,.4],[.4,.4]],.75)
    assert balanced['group'] > result['group']
    with pytest.raises(ValueError):
        group_satisfaction([[np.nan]],.5)


def test_haversine():
    assert haversine((0,0),(0,0)) == 0
    assert haversine((0,0),(0,1)) == pytest.approx(111.19508,rel=1e-5)
    assert haversine((0,1),(0,0)) == haversine((0,0),(0,1))
    with pytest.raises(ValueError):
        haversine((np.nan,0),(0,0))


@pytest.mark.parametrize('stops',[3,4])
def test_routes_feasible_unique_and_reproducible(stops):
    u,p,r = generate_demo()
    content = ContentBased(u,p).fit(r)
    p = p.set_index('place_id').iloc[:8]
    pref = pd.DataFrame([[content.score(user,item) for item in p.index] for user in ['u01','u02','u03']],
                        index=['u01','u02','u03'],columns=p.index)
    config = RouteConfig(stops=stops,max_distance=12,max_leg=6,time_budget=600,start=(33.58,-7.62))
    result = optimize_routes(p,pref,content,config)
    assert len(result['routes']) == 3
    assert len({frozenset(t['items']) for t in result['routes']}) == 3
    for route in result['routes']:
        assert len(set(route['items'])) == stops
        assert route['distance'] <= 12 and max(route['legs']) <= 6
        assert route['total_minutes'] <= 600
        assert sum(route['legs']) == pytest.approx(route['distance'])
        assert route['score'] == pytest.approx(route['satisfaction']['group']+.25*route['diversity']-.2*route['distance']/12)
    assert result == optimize_routes(p,pref,content,config)
    impossible = optimize_routes(p,pref,content,RouteConfig(stops=stops,time_budget=1))
    assert not impossible['routes'] and 'reason' in impossible
    p[['latitude','longitude']] = np.nan
    assert not optimize_routes(p,pref,content,config)['routes']
