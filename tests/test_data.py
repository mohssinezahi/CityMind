import numpy as np
import pandas as pd
import pytest

from src.data.demo import generate_demo
from src.data.database import Database
from src.data.validation import validate_dataset, validate_frame


def test_demo_reproducible_and_sparse():
    a, b = generate_demo(), generate_demo()
    for x, y in zip(a, b):
        pd.testing.assert_frame_equal(x, y)
        assert x.demo_data.all()
    u, p, r = validate_dataset(*a)
    assert (len(u), len(p), len(r)) == (30, 35, 480)
    assert r.pivot(index='user_id', columns='place_id', values='rating').isna().sum().sum() == 570


def test_validation_and_atomic_storage(tmp_path):
    u, p, r = generate_demo()
    db = Database(tmp_path / 'test.sqlite')
    db.replace(u, p, r)
    db.save_group('Démo', list(u.user_id[:3]))
    assert len(db.load()[2]) == 480
    invalid = r.copy()
    invalid.loc[0, 'rating'] = 7
    with pytest.raises(ValueError):
        db.replace(u, p, invalid)
    assert len(db.load()[2]) == 480
    invalid = r.copy()
    invalid.loc[0, 'user_id'] = 'inconnu'
    with pytest.raises(ValueError):
        validate_dataset(u, p, invalid)
    p.loc[0, ['latitude', 'longitude']] = np.nan
    assert validate_frame(p, 'places').latitude.isna().sum() == 1
    p.loc[1, 'latitude'] = np.inf
    with pytest.raises(ValueError):
        validate_frame(p, 'places')


def test_rating_timestamps_accept_mixed_iso_precision():
    ratings = generate_demo()[2].iloc[:3].copy()
    ratings.loc[ratings.index[0],'timestamp'] = '2026-12-04T19:00:00.123456+00:00'
    ratings.loc[ratings.index[1],'timestamp'] = '2026-12-04T20:00:00+01:00'
    validated = validate_frame(ratings,'ratings')
    assert validated.iloc[0].timestamp == '2026-12-04T19:00:00.123456+00:00'
    assert validated.iloc[1].timestamp == '2026-12-04T19:00:00+00:00'
    ratings.loc[ratings.index[2],'timestamp'] = 'date invalide'
    with pytest.raises(ValueError):
        validate_frame(ratings,'ratings')


def test_group_with_new_people_is_saved_atomically(tmp_path):
    users, places, ratings = generate_demo()
    db = Database(tmp_path/'group.sqlite')
    db.replace(users,places,ratings)
    db.save_group('Amis',['u01'])
    person = users.iloc[0].to_dict() | {'user_id':'new_khalid','name':'khalid'}
    # Un groupe invalide ne doit ni créer un profil isolé, ni écraser le groupe.
    for group_name,members in [('', ['new_khalid']),('Amis',['new_khalid','unknown'])]:
        with pytest.raises(ValueError):
            db.save_group(group_name,members,new_users=[person])
        assert len(db.load()[0])==30
        assert db.groups()=={'Amis':['u01']}
    db.save_group('Amis',['u01','new_khalid'],new_users=[person])
    assert len(db.load()[0])==31
    assert db.groups()['Amis']==['u01','new_khalid']
