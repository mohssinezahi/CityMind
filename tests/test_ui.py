from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app(tmp_path,monkeypatch):
    monkeypatch.setenv('CITYMIND_COMMUNITY_DB',str(tmp_path/'community.sqlite'))
    monkeypatch.setenv('CITYMIND_DB',str(tmp_path/'ui.sqlite'))
    app = AppTest.from_file(str(ROOT/'app.py'),default_timeout=60).run()
    next(b for b in app.button if b.label=='Explorer la démonstration').click().run()
    app.sidebar.toggle[0].set_value(True).run()
    return app


@pytest.fixture
def friendly_app(tmp_path,monkeypatch):
    monkeypatch.setenv('CITYMIND_COMMUNITY_DB',str(tmp_path/'community.sqlite'))
    monkeypatch.setenv('CITYMIND_DB',str(tmp_path/'friendly.sqlite'))
    app = AppTest.from_file(str(ROOT/'app.py'),default_timeout=60).run()
    return next(b for b in app.button if b.label=='Explorer la démonstration').click().run()


def test_friendly_home_navigation_and_hidden_laboratory(friendly_app):
    app = friendly_app
    assert not app.exception
    assert len(app.sidebar.radio[0].options)==4
    assert not any(s.label=='K voisins' for s in app.slider)
    next(b for b in app.button if b.label=='Composer ma sortie →').click().run()
    assert not app.exception
    assert app.sidebar.radio[0].value=='Ma sortie'


def test_friendly_outing_wizard_and_edit(friendly_app):
    app = friendly_app
    app.sidebar.radio[0].set_value('Ma sortie').run()
    next(b for b in app.button if b.label=='Choisir notre rythme →').click().run()
    assert not app.exception
    next(b for b in app.button if b.label=='Imaginer notre sortie ✦').click().run(timeout=60)
    assert not app.exception, [e.message for e in app.exception]
    saved = app.session_state.friendly_route_result
    assert len(saved['result']['routes'])==3
    assert saved['config'].max_distance==6
    next(b for b in app.button if b.label=='← Ajuster notre sortie').click().run()
    assert not app.exception
    assert next(s for s in app.select_slider if s.label=='Combien de temps avez-vous ?').value=='Une demi-journée'


def test_friendly_explore_and_bookmark(friendly_app):
    app = friendly_app
    app.sidebar.radio[0].set_value('Explorer').run()
    assert not app.exception
    assert any('Café Clock' in m.value and 'data:image/jpeg;base64,' in m.value for m in app.markdown)
    assert any('avis simulés pour la démonstration' in m.value for m in app.markdown)
    next(b for b in app.button if b.label=='♡ Garder cette idée').click().run()
    assert not app.exception
    assert len(app.session_state.saved_places)==1
    next(b for b in app.button if b.label=='♥ Dans mes envies').click().run()
    assert len(app.session_state.saved_places)==0
    app.sidebar.radio[0].set_value('Mon groupe').run()
    assert not app.exception
    next(t for t in app.text_input if t.label=='Nom du groupe').set_value('Les amis du test')
    next(b for b in app.button if b.label=='Enregistrer mon groupe').click().run()
    assert not app.exception
    assert any('Votre groupe est prêt' in s.value for s in app.success)
    assert app.session_state.outing_step==1
    assert app.session_state.outing_draft['group']=='Les amis du test'


def test_friendly_personalization_and_new_profile(friendly_app):
    app = friendly_app
    app.sidebar.radio[0].set_value('Explorer').run()
    app.pills[0].set_value('Pour vous').run()
    assert not app.exception
    assert any('Affinité estimée' in m.value for m in app.markdown)
    app.pills[0].set_value('Mes envies').run()
    assert not app.exception
    assert any('La bonne idée reste à trouver' in m.value for m in app.markdown)
    app.sidebar.radio[0].set_value('Mon groupe').run()
    app.pills[0].set_value('Les envies de chacun').run()
    next(s for s in app.selectbox if s.label=='De qui parle-t-on ?').set_value('new').run()
    next(t for t in app.text_input if t.label=='Prénom ou surnom').set_value('Lina')
    next(m for m in app.multiselect if m.label=='Ce qui lui fait plaisir').set_value(['Café','Parc'])
    next(b for b in app.button if b.label=='Enregistrer ses envies').click().run()
    assert not app.exception
    assert any('Envies enregistrées' in s.value for s in app.success)
    app.pills[0].set_value('Les avis').run()
    next(b for b in app.button if b.label=='Partager mon avis').click().run()
    assert not app.exception
    assert any('avis a été enregistré' in s.value for s in app.success)


def test_group_accepts_typed_names_and_keeps_saved_members(friendly_app):
    import os
    import json
    from src.data.database import Database

    app = friendly_app
    app.sidebar.radio[0].set_value('Mon groupe').run()
    next(s for s in app.selectbox if s.label=='Vos groupes').set_value('Créer un nouveau groupe').run()
    picker = next(m for m in app.multiselect if m.label=='Qui vient ?')
    assert picker.value == []
    next(t for t in app.text_input if t.label=='Nom du groupe').set_value('mhzhgrp')
    picker.set_value(['khalid','Salma','u01'])
    next(b for b in app.button if b.label=='Enregistrer mon groupe').click().run()
    assert not app.exception, [e.message for e in app.exception]
    assert next(s for s in app.selectbox if s.label=='Vos groupes').value=='mhzhgrp'
    db = Database(os.environ['CITYMIND_DB'])
    users, _, ratings = db.load()
    khalid = users[users.name=='khalid'].iloc[0]
    salma = users[users.name=='Salma'].iloc[0]
    assert set(db.groups()['mhzhgrp'])=={khalid.user_id,salma.user_id,'u01'}
    assert len(users)==32 and len(ratings)==480
    assert set(json.loads(khalid.category_weights).values())=={.5}
    assert not ratings.user_id.isin([khalid.user_id,salma.user_id]).any()
    # Enregistrer une seconde fois ne doit pas dupliquer les profils.
    next(b for b in app.button if b.label=='Enregistrer mon groupe').click().run()
    assert not app.exception and len(db.load()[0])==32
    next(b for b in app.button if b.label=='Passer à la sortie →').click().run()
    assert next(s for s in app.selectbox if s.label=='Avec quel groupe ?').value=='mhzhgrp'


def test_all_pages_launch(app):
    assert not app.exception
    for page in ['Créer un groupe','Catalogue des lieux','Recommandations','Itinéraire de groupe',
                 'Laboratoire des algorithmes','Évaluation des modèles']:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, (page,[e.message for e in app.exception])


def test_route_and_recommendation_algorithms(app):
    app.sidebar.radio[0].set_value('Itinéraire de groupe').run()
    next(b for b in app.button if b.label=='Trouver les trois meilleurs itinéraires').click().run(timeout=60)
    assert not app.exception
    assert len(app.session_state.route_result['result']['routes']) == 3
    app.sidebar.radio[0].set_value('Recommandations').run()
    for strategy in ['user','item','svd','nmf','content','ridge','weighted','switching','cascade',
                     'mixed','combination','augmentation','meta']:
        next(s for s in app.selectbox if s.label=='Algorithme').set_value(strategy).run(timeout=60)
        assert not app.exception, (strategy,[e.message for e in app.exception])


def test_algorithm_tabs(app):
    app.sidebar.radio[0].set_value('Laboratoire des algorithmes').run()
    for tab in ['Matrice et voisinage','Représentation du contenu','Facteurs latents','Sept hybrides']:
        next(r for r in app.radio if r.label=='Expérience').set_value(tab).run(timeout=60)
        assert not app.exception, (tab,[e.message for e in app.exception])


def test_group_profile_and_rating_persist(app):
    app.sidebar.radio[0].set_value('Créer un groupe').run()
    next(t for t in app.text_input if t.label=='Nom du groupe').set_value('Groupe de test')
    next(b for b in app.button if b.label=='Enregistrer le groupe').click().run()
    assert not app.exception
    assert any('Groupe enregistré' in s.value for s in app.success)
    next(r for r in app.radio if r.label=='Profil').set_value('Créer un participant').run()
    next(t for t in app.text_input if t.label=='Nom du participant').set_value('Nouveau profil test')
    next(b for b in app.button if b.label=='Enregistrer le profil').click().run()
    assert not app.exception
    app.sidebar.radio[0].set_value('Accueil').run()
    assert app.metric[0].value == '31'
