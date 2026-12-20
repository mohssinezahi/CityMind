from datetime import datetime, timedelta, timezone
import time

import pytest

from src.data.community import CommunityStore, AccessError
from src.recommender.personal import PersonalRecommender

PASSWORD='Une phrase de test 2026!'


@pytest.fixture
def store(tmp_path):
    return CommunityStore(tmp_path/'community.sqlite')


def register(store,username):
    token=store.register(username,PASSWORD,username.title())
    return token,store.me(token)['id']


def befriend(store,a,b):
    store.request_friend(a,store.me(b)['id'])
    store.respond_friend(b,store.me(a)['id'],True)


def test_auth_unique_accounts_hashes_expiration_and_revocation(store):
    token,user=register(store,'khalid')
    with store.connect() as c:
        row=c.execute('SELECT * FROM accounts').fetchone()
        assert row['password_hash']!=PASSWORD and len(row['salt'])==32
        assert token!=c.execute('SELECT token_hash FROM sessions').fetchone()[0]
    with pytest.raises(ValueError):
        store.register('KHALID',PASSWORD,'Someone else')
    with pytest.raises(AccessError):
        store.login('khalid','not the right password')
    fresh=store.login('@KHALID',PASSWORD)
    assert store.me(fresh)['id']==user
    store.logout(token)
    with pytest.raises(AccessError):
        store.me(token)
    with store.connect() as c:
        c.execute('UPDATE sessions SET expires=?',(time.time()-1,))
    with pytest.raises(AccessError):
        store.me(fresh)
    with pytest.raises(AccessError):
        store.my_feedback('invented-token')


def test_login_rate_limit_applies_to_unknown_user_as_well(store):
    for _ in range(5):
        with pytest.raises(AccessError,match='incorrect'):
            store.login('unknown',PASSWORD)
    with pytest.raises(AccessError,match='15 minutes'):
        store.login('unknown',PASSWORD)


def test_unvisited_bookmarks_and_hiding_never_create_ratings(store):
    token,user=register(store,'alice')
    store.set_signal(token,'p01','saved',True)
    store.set_signal(token,'p02','hidden',True)
    store.record_visit(token,'p01','unvisited')
    assert store.recommendation_data(token)[2].empty
    store.record_visit(token,'p03','visited',5)
    assert len(store.recommendation_data(token)[2])==1
    with pytest.raises(ValueError):
        store.record_visit(token,'p04','unvisited',1)
    with pytest.raises(ValueError):
        store.record_visit(token,'p04','visited',0)
    store.record_visit(token,'p03','unvisited')
    assert store.recommendation_data(token)[2].empty
    assert store.my_feedback(token)['p01']['saved']==1
    assert store.my_feedback(token)['p03']['rating'] is None
    store.record_visit(token,'p04','visited')
    assert store.my_feedback(token)['p04']['visit']=='visited'
    assert store.recommendation_data(token)[2].empty


def test_profile_and_feedback_actions_are_bound_to_session(store):
    a,alice=register(store,'alice')
    b,bob=register(store,'bobby')
    store.save_profile(a,'Alice',['Parc'],['Culture'],'nature calme',True)
    store.record_visit(a,'p07','visited',5)
    store.set_signal(a,'p07','saved',True)
    assert not store.my_feedback(b)
    assert store.me(b)['profile']['preferred_tags']==''
    assert store.me(a)['stage']==1
    store.finish_onboarding(a)
    assert store.me(a)['stage']==2
    # L'identifiant personnel n'est jamais utilisé comme jeton d'authentification.
    with pytest.raises(AccessError):
        store.record_visit(alice,'p07','visited',1)
    assert store.my_feedback(a)['p07']['rating']==5


def test_friend_and_group_invites_require_correct_recipient_and_consent(store):
    a,alice=register(store,'alice')
    b,bob=register(store,'bobby')
    c,carol=register(store,'carol')
    assert set(store.search_people(a,'bo')[0])=={'id','username','name'}
    with pytest.raises(AccessError):
        store.create_group(a,'Sans consentement',[bob])
    store.request_friend(a,bob)
    with pytest.raises(AccessError):
        store.respond_friend(c,alice,True)
    assert not [f for f in store.friends(a) if f['status']=='accepted']
    store.respond_friend(b,alice,True)
    group=store.create_group(a,'Nos balades',[bob])
    assert store.groups(b)==[]
    with pytest.raises(AccessError):
        store.group_members(b,group)
    with pytest.raises(AccessError):
        store.respond_group(c,group,True)
    store.respond_group(b,group,True)
    assert len(store.groups(b))==1
    assert {m['id'] for m in store.group_members(b,group) if m['status']=='accepted'}=={alice,bob}
    befriend(store,b,c)
    with pytest.raises(AccessError):
        store.invite_group(b,group,carol)
    with pytest.raises(AccessError):
        store.group_members(c,group)
    store.leave_group(b,group)
    with pytest.raises(AccessError):
        store.group_members(b,group)


def test_shared_plans_access_rsvp_and_membership_changes(store):
    a,alice=register(store,'alice')
    b,bob=register(store,'bobby')
    befriend(store,a,b)
    group=store.create_group(a,'Weekend',[bob])
    store.respond_group(b,group,True)
    args=(group,'Notre balade',(datetime.now(timezone.utc)+timedelta(days=7)).isoformat(),'Rendez-vous à la porte',['p01','p03','p07'])
    with pytest.raises(ValueError,match='changé'):
        store.save_plan(a,*args,[alice])
    plan=store.save_plan(a,*args,[alice,bob])
    assert store.save_plan(a,*args,[alice,bob])==plan
    store.rsvp(b,plan,'yes')
    assert store.plans(a,group)[0]['attendance']==[{'username':'bobby','answer':'yes'}]
    store.leave_group(b,group)
    with pytest.raises(AccessError):
        store.rsvp(b,plan,'no')
    with pytest.raises(AccessError):
        store.plans(b,group)


def test_personalization_with_zero_ratings_and_demo_isolation(store):
    a,alice=register(store,'alice')
    b,bob=register(store,'bobby')
    store.save_profile(a,'Alice',['Parc'],[],'nature promenade')
    store.save_profile(b,'Bob',['Musée'],[],'histoire art musée')
    data=store.recommendation_data(a)
    assert (len(data[0]),len(data[1]),len(data[2]))==(2,35,0)
    model=PersonalRecommender(*data)
    assert model.score(alice,'p07')>model.score(bob,'p07')
    assert model.score(bob,'p04')>model.score(alice,'p04')
    assert model.components(alice,'p07')['alpha']==0
    assert len(model.rank(alice,list(data[1].place_id)))==35
    # Aucune note, y compris un zéro, n'est nécessaire pour personnaliser.
    store.record_visit(a,'p07','unvisited')
    after=PersonalRecommender(*store.recommendation_data(a))
    assert after.score(alice,'p07')==pytest.approx(model.score(alice,'p07'))
    synthetic=data[0].copy()
    synthetic.loc[synthetic.user_id==alice,'demo_data']=True
    with pytest.raises(ValueError,match='simulées'):
        PersonalRecommender(synthetic,*data[1:])


def test_collaborative_weight_requires_real_overlap_and_varied_ratings(store):
    a,alice=register(store,'alice')
    b,bob=register(store,'bobby')
    for token in (a,b):
        for item,rating in [('p01',5),('p02',1),('p03',4)]:
            store.record_visit(token,item,'visited',rating)
    store.record_visit(b,'p04','visited',5)
    model=PersonalRecommender(*store.recommendation_data(a))
    assert 0<model.components(alice,'p04')['alpha']<=.5
    store.record_visit(a,'p01','unvisited')
    assert PersonalRecommender(*store.recommendation_data(a)).components(alice,'p04')['alpha']==0


def test_catalog_suggestion_needs_local_approval_then_supports_cold_start(store):
    a,alice=register(store,'alice')
    store.suggest_place(a,'Lieu de test','Parc','Fès','https://example.org/lieu')
    suggestion=store.my_suggestions(a)[0]
    assert len(store.places())==35
    place=store.places().iloc[6].to_dict() | dict(place_id='new_verified',name='Lieu de test',source_url='https://example.org/lieu')
    store.approve_suggestion_local(suggestion['id'],place)
    assert len(store.places())==36
    assert store.my_suggestions(a)[0]['status']=='approved'
    assert store.recommendation_data(a)[2].empty
    model=PersonalRecommender(*store.recommendation_data(a))
    assert 0<=model.score(alice,'new_verified')<=1


def test_password_change_revokes_other_sessions_and_preserves_account(store):
    a,alice=register(store,'alice')
    other=store.login('alice',PASSWORD)
    replacement=store.change_password(a,PASSWORD,'Une nouvelle phrase 2026!')
    assert store.me(replacement)['id']==alice
    for revoked in (a,other):
        with pytest.raises(AccessError):
            store.me(revoked)
    with pytest.raises(AccessError):
        store.login('alice',PASSWORD)
    assert store.me(store.login('alice','Une nouvelle phrase 2026!'))['id']==alice
