from datetime import datetime, time, timedelta
import hashlib
import json
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st

from src.group.route_optimizer import RouteConfig, optimize_routes
from src.recommender.personal import PersonalRecommender
from src.ui.design import heading, empty_state, member_badges
from src.ui.outing import display_route, WALKING, TIME, BALANCE


def render(store,token,account):
    heading('On se retrouve bientôt ?','Un programme qui nous ressemble.',
            'Composez une balade, choisissez un rendez-vous et partagez-la avec votre groupe.')
    groups=store.groups(token)
    if not groups:
        empty_state('Il manque votre équipe.', 'Créez ou rejoignez un groupe dans « Mes groupes ».')
        return
    labels={g['id']:g['name'] for g in groups}
    if st.session_state.get('selected_social_group') not in labels:
        st.session_state['selected_social_group']=next(iter(labels))
    group_id=st.selectbox('Avec quel groupe ?',list(labels),format_func=labels.get,key='selected_social_group')
    member_records=store.group_members(token,group_id)
    members=[m['id'] for m in member_records if m['status']=='accepted']
    users,places,ratings,signals=store.recommendation_data(token)
    member_badges(members,users)
    pending=sum(m['status']=='invited' for m in member_records)
    if pending:
        st.caption(f'{pending} invitation(s) en attente. Seuls les membres ayant accepté participent au calcul.')
    mode=st.pills('Nos programmes',['Imaginer une sortie','Sorties partagées'],default='Imaginer une sortie')
    if mode=='Sorties partagées':
        _plans(store,token,group_id,places,account)
        return
    # Tout changement d'avis, préférences, catalogue ou membres invalide la proposition précédente.
    signature=hashlib.sha256((group_id+json.dumps(members)+users.to_json()+places.to_json()+ratings.to_json()+signals.to_json()).encode()).hexdigest()
    saved=st.session_state.get('social_route')
    if saved and saved['signature']!=signature:
        st.session_state.pop('social_route',None)
        saved=None
        st.info('Les informations ont changé. Relancez la recherche pour préparer une sortie à jour.')
    with st.form('social_outing_preferences'):
        a,b=st.columns(2)
        duration=a.select_slider('Combien de temps avez-vous ?',options=list(TIME),value='Une demi-journée')
        walking=a.radio('Côté marche…',list(WALKING),index=1)
        stops=b.radio('Combien de découvertes ?',[3,4],horizontal=True,format_func=lambda n:f'{n} étapes')
        balance=b.selectbox('L’esprit de la sortie',list(BALANCE))
        varied=b.toggle('Varier les plaisirs',value=True)
        submit=st.form_submit_button('Imaginer notre sortie ✦',type='primary',width='stretch')
    if submit:
        with st.spinner('On rapproche vos envies…'):
            model=PersonalRecommender(users,places,ratings,signals)
            member_users=users[users.user_id.isin(members)]
            avoided=set('|'.join(member_users.disliked_categories).split('|'))-{''}
            hidden=set(signals.loc[signals.user_id.isin(members)&(signals.hidden==1),'place_id'])
            candidates=places[~places.category.isin(avoided)&~places.place_id.isin(hidden)]
            preferences=pd.DataFrame([[model.score(u,i) for i in candidates.place_id] for u in members],index=members,columns=candidates.place_id)
            if len(candidates)<stops:
                st.warning('Il reste trop peu de lieux après les préférences à éviter. Chaque membre peut revoir ses propres choix dans son compte.')
                return
            config=RouteConfig(stops=stops,max_distance=WALKING[walking],max_leg=min(3.,WALKING[walking]),
                               time_budget=TIME[duration],fairness=BALANCE[balance],w_div=.35 if varied else .1)
            result=optimize_routes(candidates.set_index('place_id'),preferences,model.content,config,offer_relaxed=False)
        saved=dict(signature=signature,result=result,config=config,preferences=preferences,members=members,
                   users=member_users.copy(),places=places.copy(),group=labels[group_id],real_accounts=True)
        st.session_state['social_route']=saved
    if not saved:
        st.caption('Les catégories que l’un de vous préfère éviter et les lieux masqués par un membre sont exclus de cette recherche.')
        return
    routes=saved['result']['routes']
    if not routes:
        st.warning('Aucun programme ne respecte ces limites dans les lieux présélectionnés. Essayez plus de temps, plus de marche ou trois étapes.')
        return
    st.success('Votre moment ensemble prend forme.')
    tabs=st.tabs(['Notre suggestion','Une autre envie','Un autre détour'][:len(routes)])
    for rank,(tab,route) in enumerate(zip(tabs,routes)):
        with tab:
            display_route(route,rank,saved,saved['config'],False)
            with st.expander('Fixer le rendez-vous et partager au groupe'):
                with st.form(f'publish_plan_{rank}'):
                    title=st.text_input('Le nom de notre sortie',value='Notre balade à Fès',key=f'title_{rank}',max_chars=100)
                    today=datetime.now(ZoneInfo('Africa/Casablanca')).date()
                    day=st.date_input('Quel jour ?',value=today+timedelta(days=1),min_value=today,key=f'day_{rank}')
                    hour=st.time_input('À quelle heure ?',value=time(10,0),key=f'hour_{rank}')
                    notes=st.text_area('Un message pour le groupe',placeholder='Point de rendez-vous, ce qu’on apporte…',key=f'notes_{rank}',max_chars=1000)
                    published=st.form_submit_button('Partager cette sortie',type='primary')
                if published:
                    try:
                        store.save_plan(token,group_id,title,datetime.combine(day,hour,tzinfo=ZoneInfo('Africa/Casablanca')).isoformat(),
                                        notes,route['items'],members)
                        st.success('La sortie est dans « Sorties partagées ». Chacun peut confirmer sa présence.')
                    except ValueError as exc:
                        st.error(str(exc))


def _plans(store,token,group_id,places,account):
    plans=store.plans(token,group_id)
    if not plans:
        empty_state('Le calendrier est encore libre.', 'Imaginez une sortie puis partagez-la avec le groupe.')
    indexed=places.set_index('place_id')
    answers={'yes':'Je viens','maybe':'Peut-être','no':'Pas disponible'}
    for plan in plans:
        with st.container(border=True):
            st.subheader(plan['title'])
            when=datetime.fromisoformat(plan['scheduled']).astimezone(ZoneInfo('Africa/Casablanca'))
            st.write(when.strftime('%d/%m/%Y à %H:%M')+' · heure de Fès')
            st.write(' → '.join(indexed.at[i,'name'] for i in plan['items']))
            if plan['notes']:
                st.write(plan['notes'])
            for response in plan['attendance']:
                st.caption(f'@{response["username"]} · {answers[response["answer"]]}')
            own=next((r['answer'] for r in plan['attendance'] if r['username']==account['username']),None)
            answer=st.radio('Vous serez là ?',[None]+list(answers),index=([None]+list(answers)).index(own),
                            format_func=lambda x:answers.get(x,'Pas encore répondu'),key='rsvp_'+plan['id'],horizontal=True)
            if st.button('Confirmer ma réponse',key='confirm_'+plan['id'],disabled=answer is None):
                store.rsvp(token,plan['id'],answer)
                st.rerun()
