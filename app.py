"""CITYMIND : comptes personnels et démonstration académique isolés."""
import os
from pathlib import Path

import streamlit as st

from src.data.community import CommunityStore, AccessError
from src.ui import account, community_feed, community_groups, community_outings
from src.ui.design import inject_style

st.set_page_config(page_title='CITYMIND · Vos envies, vos amis, Fès',page_icon='✦',layout='wide')
inject_style()
st.markdown('<div class="cm-mobile-brand">✦ CITYMIND · La ville se partage.</div>',unsafe_allow_html=True)

if st.session_state.get('demo_mode'):
    from src.ui.legacy_app import render
    with st.sidebar:
        if st.button('← Quitter la démonstration'):
            st.session_state.clear()
            st.rerun()
    st.info('Démonstration isolée : profils et avis simulés. Les comptes personnels et leurs groupes sont dans un espace séparé.')
    render()
    st.stop()

root=Path(__file__).resolve().parent
store=CommunityStore(os.environ.get('CITYMIND_COMMUNITY_DB',str(root/'data/community.sqlite')))
token=st.session_state.get('auth_token')
person=None
if token:
    try:
        person=store.me(token)
    except AccessError:
        st.session_state.clear()
        st.info('Votre session a expiré. Reconnectez-vous pour retrouver vos envies.')
if person is None:
    account.entry(store)
    st.stop()

with st.sidebar:
    st.markdown('<div class="cm-brand"><span>✦</span> CITYMIND</div><div class="cm-brand-sub">Fès se partage.</div>',unsafe_allow_html=True)
    st.write(f'@{person["username"]}')
    if person['stage']==2:
        page=st.radio('Mon espace',['Mon fil','Mes envies','Mes amis','Mes groupes','Nos sorties','Mon compte'],
                      key='personal_page',label_visibility='collapsed')
    st.divider()
    if st.button('Me déconnecter',width='stretch'):
        store.logout(token)
        st.session_state.clear()
        st.rerun()
    st.caption('Vos avis vous appartiennent. Vos amis rejoignent les groupes sur invitation.')

notice=st.session_state.pop('community_notice',None)
if notice:
    st.success(notice)
try:
    if person['stage']<2:
        account.onboarding(store,token,person)
    elif page=='Mon fil':
        community_feed.render(store,token,person)
    elif page=='Mes envies':
        community_feed.render(store,token,person,saved_only=True)
    elif page=='Mes amis':
        community_groups.friends_page(store,token,person)
    elif page=='Mes groupes':
        community_groups.groups_page(store,token,person)
    elif page=='Nos sorties':
        community_outings.render(store,token,person)
    else:
        account.profile_page(store,token,person)
except ValueError as exc:
    st.error(str(exc))
