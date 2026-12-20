import json
import streamlit as st

from src.recommender.personal import PersonalRecommender
from src.ui.account import visit_control
from src.ui.design import heading, place_card, place_details, empty_state, CATEGORIES


def render(store,token,account,saved_only=False):
    users,places,ratings,signals=store.recommendation_data(token)
    feedback=store.my_feedback(token)
    heading('Vos envies prennent vie','Mes envies' if saved_only else f'Une idée pour vous, {account["profile"]["name"]} ?',
            'Vos adresses à garder pour plus tard.' if saved_only else 'Des lieux pour vous inspirer. Un retour après une visite, une envie pour demain.')
    mode='Mes envies' if saved_only else st.pills('Mon fil',['Pour vous','Tout Fès','Mes visites','Masqués'],default='Pour vous')
    left,right=st.columns([2,1])
    query=left.text_input('Chercher une ambiance ou un lieu',placeholder='Nature, terrasse, artisanat…')
    category=right.selectbox('Votre envie du moment',['Toutes les envies']+sorted(places.category.unique()),
                             format_func=lambda c:f'{CATEGORIES.get(c,("✦",))[0]} {c}')
    selected=places.copy()
    if category!='Toutes les envies':
        selected=selected[selected.category==category]
    if query:
        selected=selected[selected[['name','description','tags']].agg(' '.join,axis=1).str.contains(query,case=False,regex=False)]
    hidden={i for i,r in feedback.items() if r['hidden']}
    visited={i for i,r in feedback.items() if r['visit']=='visited'}
    if mode=='Masqués':
        selected=selected[selected.place_id.isin(hidden)]
    else:
        selected=selected[~selected.place_id.isin(hidden)]
    if mode=='Mes envies':
        selected=selected[selected.place_id.isin([i for i,r in feedback.items() if r['saved']])]
    elif mode=='Mes visites':
        selected=selected[selected.place_id.isin(visited)]
    elif mode=='Pour vous':
        avoided=set(account['profile']['disliked_categories'].split('|'))
        selected=selected[~selected.place_id.isin(visited)&~selected.category.isin(avoided)]
    if selected.empty:
        empty_state('La prochaine idée reste à trouver.',
                    'Enregistrez des lieux depuis votre fil pour les retrouver ici.' if mode=='Mes envies' else 'Essayez une autre catégorie ou revenez dans « Tout Fès ».')
        return
    reasons={}
    if mode=='Pour vous':
        model=PersonalRecommender(users,places,ratings,signals)
        profile=account['profile']
        has_preferences=(bool(profile['preferred_tags'].strip()) or bool(profile['disliked_categories'])
                         or any(abs(w-.5)>.01 for w in json.loads(profile['category_weights']).values())
                         or bool(model.counts.get(account['id'])) or bool(model.saved.get(account['id'])))
        if not has_preferences:
            st.info('Pour commencer, voici une sélection variée. Précisez vos goûts dans « Mon compte » ou gardez des envies pour personnaliser votre fil.')
        ranked=model.rank(account['id'],list(selected.place_id))
        selected=ranked.merge(selected,on='place_id')
        reasons=dict(zip(ranked.place_id,ranked.reason))
        st.caption('Votre fil suit vos goûts et vos retours, avec un peu de variété. Les lieux déjà visités sont dans « Mes visites ».')
    else:
        st.caption('Une envie n’est pas une visite. Vous pouvez garder un lieu avant de le découvrir.')
    pages=list(range(1,(len(selected)-1)//6+2))
    page=st.selectbox('Page du fil',pages,format_func=lambda p:f'{p} / {len(pages)}') if len(pages)>1 else 1
    shown=selected.iloc[(page-1)*6:page*6]
    for offset in range(0,len(shown),3):
        for col,(_,row) in zip(st.columns(3),shown.iloc[offset:offset+3].iterrows()):
            with col:
                item=row.place_id
                current=feedback.get(item,{})
                place_card(row,reasons.get(item))
                a,b=st.columns([1.4,1])
                if a.button('♥ Enregistré' if current.get('saved') else '♡ Envie d’y aller',key=f'pin_{item}',width='stretch'):
                    store.set_signal(token,item,'saved',not bool(current.get('saved')))
                    st.rerun()
                if b.button('Réafficher' if item in hidden else 'Masquer',key=f'hide_{item}',width='stretch'):
                    store.set_signal(token,item,'hidden',item not in hidden)
                    st.rerun()
                with st.expander('Mon expérience ici'):
                    visit_control(store,token,row,feedback,'feed')
                with st.expander('Préparer ma visite'):
                    place_details(row)
                    observed=ratings.loc[ratings.place_id==item,'rating']
                    if len(observed):
                        st.caption(f'{observed.mean():.1f} / 5 · {len(observed)} avis de membres de CITYMIND')
                    else:
                        st.caption('Pas encore d’avis de membres. Votre retour après la visite pourra aider.')
