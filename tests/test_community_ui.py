from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.data.community import CommunityStore, AccessError

ROOT=Path(__file__).resolve().parents[1]
PASSWORD='Une phrase de test 2026!'


@pytest.fixture
def environment(tmp_path,monkeypatch):
    path=tmp_path/'community.sqlite'
    monkeypatch.setenv('CITYMIND_COMMUNITY_DB',str(path))
    monkeypatch.setenv('CITYMIND_DB',str(tmp_path/'demo.sqlite'))
    return CommunityStore(path)


def button(app,label):
    return next(b for b in app.button if b.label==label)


def textbox(app,label):
    return next(t for t in app.text_input if t.label==label)


def select(app,label):
    return next(s for s in app.selectbox if s.label==label)


def check(app):
    assert not app.exception,[e.message for e in app.exception]
    assert not app.error,[e.value for e in app.error]


def authenticated(store,username):
    token=store.register(username,PASSWORD,username.title())
    store.save_profile(token,username.title(),['Café','Parc'],[],'calme convivial nature')
    store.finish_onboarding(token)
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=60)
    app.session_state['auth_token']=token
    return app.run(),token


def test_signup_onboarding_unvisited_and_account_persistence(environment):
    store=environment
    app=AppTest.from_file(str(ROOT/'app.py'),default_timeout=60).run()
    check(app)
    assert not app.sidebar.radio
    app.pills[0].set_value('Créer mon compte').run()
    textbox(app,'Votre prénom ou surnom').set_value('Khalid')
    textbox(app,'Votre identifiant').set_value('khalid.fes')
    textbox(app,'Choisissez un mot de passe').set_value(PASSWORD)
    textbox(app,'Confirmez le mot de passe').set_value(PASSWORD)
    button(app,'Créer mon compte →').click().run()
    check(app)
    token=app.session_state.auth_token
    next(m for m in app.multiselect if m.label=='Ce qui vous fait plaisir').set_value(['Parc'])
    textbox(app,'Votre ambiance idéale').set_value('nature promenade')
    button(app,'Continuer vers mes découvertes →').click().run()
    check(app)
    next(r for r in app.radio if r.key=='onboarding_visit_p01').set_value('unvisited').run()
    next(b for b in app.button if b.key=='onboarding_feedback_p01').click().run()
    check(app)
    assert store.recommendation_data(token)[2].empty
    button(app,'Continuer vers mon fil →').click().run()
    check(app)
    assert app.sidebar.radio[0].value=='Mon fil'
    button(app,'♡ Envie d’y aller').click().run()
    check(app)
    saved={i for i,v in store.my_feedback(token).items() if v['saved']}
    assert len(saved)==1 and store.recommendation_data(token)[2].empty
    button(app,'Me déconnecter').click().run()
    check(app)
    assert not app.sidebar.radio
    with pytest.raises(AccessError):
        store.me(token)
    textbox(app,'Identifiant').set_value('khalid.fes')
    textbox(app,'Mot de passe').set_value(PASSWORD)
    button(app,'Me connecter →').click().run()
    check(app)
    token=app.session_state.auth_token
    assert saved=={i for i,v in store.my_feedback(token).items() if v['saved']}
    app.sidebar.radio[0].set_value('Mes envies').run()
    check(app)
    assert any(b.label=='♥ Enregistré' for b in app.button)


def test_friend_invite_group_consent_and_shared_outing_ui(environment):
    store=environment
    app_a,a=authenticated(store,'alice')
    app_b,b=authenticated(store,'bobby')
    app_a.sidebar.radio[0].set_value('Mes amis').run()
    textbox(app_a,'Rechercher un ami par @identifiant').set_value('bobby').run()
    button(app_a,'Ajouter à mes amis').click().run()
    check(app_a)
    app_b.sidebar.radio[0].set_value('Mes amis').run()
    button(app_b,'Accepter').click().run()
    check(app_b)
    app_a.sidebar.radio[0].set_value('Mes groupes').run()
    textbox(app_a,'Nom de notre groupe').set_value('Les amis de Fès')
    next(m for m in app_a.multiselect if m.label=='Inviter mes amis').set_value([store.me(b)['id']])
    button(app_a,'Créer et inviter').click().run()
    check(app_a)
    assert len(store.groups(b))==0
    app_b.sidebar.radio[0].set_value('Mes groupes').run()
    button(app_b,'Rejoindre le groupe').click().run()
    check(app_b)
    button(app_a,'Préparer une sortie →').click().run()
    check(app_a)
    assert app_a.sidebar.radio[0].value=='Nos sorties'
    button(app_a,'Imaginer notre sortie ✦').click().run()
    check(app_a)
    assert len(app_a.session_state.social_route['members'])==2
    assert app_a.session_state.social_route['result']['routes']
    button(app_a,'Partager cette sortie').click().run()
    check(app_a)
    app_b.sidebar.radio[0].set_value('Nos sorties').run()
    app_b.pills[0].set_value('Sorties partagées').run()
    next(r for r in app_b.radio if r.label=='Vous serez là ?').set_value('yes').run()
    button(app_b,'Confirmer ma réponse').click().run()
    check(app_b)
    group=store.groups(a)[0]['id']
    assert store.plans(a,group)[0]['attendance'][0]['username']=='bobby'


def test_demo_isolation_profile_page_and_catalog_suggestion(environment):
    app,token=authenticated(environment,'alice')
    app.sidebar.radio[0].set_value('Mon compte').run()
    textbox(app,'Nom du lieu').set_value('Une nouvelle adresse')
    textbox(app,'Adresse ou quartier à Fès').set_value('Médina de Fès')
    textbox(app,'Lien vers le lieu').set_value('https://example.org/lieu')
    button(app,'Proposer ce lieu').click().run()
    check(app)
    assert len(environment.my_suggestions(token))==1
    assert len(environment.places())==35
    button(app,'Me déconnecter').click().run()
    button(app,'Explorer la démonstration').click().run()
    check(app)
    assert not environment.recommendation_data(environment.login('alice',PASSWORD))[2].shape[0]
    button(app,'← Quitter la démonstration').click().run()
    assert any(b.label=='Me connecter →' for b in app.button)
