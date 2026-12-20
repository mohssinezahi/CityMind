from pathlib import Path

import pandas as pd
from PIL import Image

from src.data.database import Database
from src.data.demo import generate_demo
from src.data.fes import generate_fes_demo, load_fes_places, migrate_fictional_catalog
from src.data.validation import validate_dataset
from src.ui.design import place_image, image_alt

ROOT = Path(__file__).resolve().parents[1]


def test_real_fes_catalog_and_photos():
    users, places, ratings = validate_dataset(*generate_fes_demo())
    assert (len(users),len(places),len(ratings)) == (30,35,480)
    assert not places.demo_data.any()
    assert users.demo_data.all() and ratings.demo_data.all()
    assert places.latitude.between(34.04,34.08).all()
    assert places.longitude.between(-5.01,-4.95).all()
    assert places.name.is_unique and places.photo_path.is_unique
    for row in places.to_dict('records'):
        assert row['source_url'].startswith('https://')
        assert row['coordinates_source'].startswith('https://')
        assert row['photo_source'].startswith('https://')
        assert row['photo_credit'] and row['visit_note'] and row['planning_estimate']
        with Image.open(ROOT/row['photo_path']) as photo:
            assert photo.width >= 500 and photo.height >= 300
            photo.verify()
        assert place_image(row).startswith('data:image/jpeg;base64,')
        assert image_alt(row) == f'Photo de {row["name"]}'


def test_migration_preserves_reviews_groups_and_original_backup(tmp_path):
    db = Database(tmp_path/'app.sqlite')
    original = generate_demo()
    db.replace(*original)
    db.save_group('Amis',['u01','u02'])
    before_users, _, before_ratings = db.load()
    assert migrate_fictional_catalog(db) == 35
    users, places, ratings = db.load()
    pd.testing.assert_frame_equal(users,before_users)
    pd.testing.assert_frame_equal(ratings,before_ratings)
    assert db.groups() == {'Amis':['u01','u02']}
    assert not places.demo_data.any()
    backup = Database(tmp_path/'app.before-fes.sqlite')
    assert backup.load()[1].demo_data.all()
    assert migrate_fictional_catalog(db) == 0


def test_migration_does_not_reassign_real_reviews_or_edited_places(tmp_path):
    db = Database(tmp_path/'edited.sqlite')
    users, places, ratings = generate_demo()
    places.loc[places.place_id=='p01','description'] = 'Ma description personnalisée'
    places.loc[places.place_id=='p04',['latitude','longitude']] = None
    ratings.loc[ratings.place_id=='p02','demo_data'] = False
    db.replace(users,places,ratings)
    assert migrate_fictional_catalog(db) == 32
    updated = db.load()[1].set_index('place_id')
    assert updated.at['p01','description']=='Ma description personnalisée'
    assert updated.at['p02','name'].startswith('Lieu fictif')
    assert updated.at['p03','name']=='Bab Boujloud'
    assert pd.isna(updated.at['p04','latitude'])


def test_photo_import_cannot_read_outside_asset_directory():
    row = load_fes_places().iloc[0].to_dict()
    row['photo_path']='../../../Windows/win.ini'
    assert place_image(row).startswith('data:image/svg+xml;')
    assert image_alt(row).startswith('Illustration décorative')
