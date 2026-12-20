import pandas as pd
import streamlit as st

from src.ui.common import models, selected_defaults
from src.ui.design import heading, place_card, place_details, name, empty_state, CATEGORIES


def render(users, places, ratings):
    heading('Fès, à votre façon', 'Qu’est-ce qui vous tente ?',
            'Une pause, une découverte, un détour. Faites de la place à vos envies.')
    mode = st.pills('Vos découvertes',['Tout explorer','Pour vous','Mes envies'],default='Tout explorer')
    a,b,c = st.columns([2,1,1])
    query = a.text_input('Un lieu, une ambiance…',placeholder='Boujloud, jardin, artisanat…')
    options = ['Toutes les envies']+sorted(places.category.unique())
    if st.session_state.get('explore_category') not in options:
        st.session_state['explore_category'] = options[0]
    category = b.selectbox('Une envie en particulier',options,key='explore_category',
        format_func=lambda c: f'{CATEGORIES.get(c,("✦",))[0]} {c}' if c in CATEGORIES else c)
    price_label = c.selectbox('Côté budget',['Tous les budgets','Petit budget','Budget intermédiaire'])
    selected = places.copy()
    if category != options[0]:
        selected = selected[selected.category==category]
    if query:
        selected = selected[selected[['name','description','tags']].fillna('').agg(' '.join,axis=1).str.contains(query,case=False,regex=False)]
    if price_label != 'Tous les budgets':
        selected = selected[selected.price_level <= (2 if price_label=='Petit budget' else 3)]
    favorites = set(st.session_state.get('saved_places',[]))
    reasons = {}
    if mode == 'Mes envies':
        selected = selected[selected.place_id.isin(favorites)]
        st.caption('Votre sélection est gardée pendant cette visite. Elle ne modifie pas vos notes.')
    elif mode == 'Pour vous':
        labels = {r.user_id:name(r.name) for r in users.itertuples()}
        person = st.selectbox('Pour qui cherche-t-on ?',list(labels),format_func=labels.get)
        k,metric,alpha = selected_defaults()
        _,_,_,hybrid = models(users,places,ratings,k,metric,0.,alpha)
        ranking = hybrid.rank(person,list(selected.place_id),n=len(selected))
        selected = ranking[['place_id','score']].merge(selected,on='place_id')
        reasons = {r.place_id:f'Affinité estimée avec vos goûts : {r.score:.0%}' for r in ranking.itertuples()}
        st.caption('Des suggestions selon vos envies et vos avis. Les lieux déjà notés sont masqués ; l’affinité est une estimation.')
    if selected.empty:
        empty_state('La bonne idée reste à trouver.', 'Essayez une autre envie ou un budget plus large.' if mode!='Mes envies'
            else 'Touchez « Garder cette idée » sur un lieu pour le retrouver ici.')
        return
    st.caption(f'{len(selected)} idées à explorer · Budgets et durées indicatifs. Les avis initiaux sont simulés.')
    page_size = 9
    page_count = (len(selected)-1)//page_size+1
    page = st.selectbox('Page',list(range(1,page_count+1)),format_func=lambda n:f'{n} / {page_count}') if page_count>1 else 1
    shown = selected.iloc[(page-1)*page_size:page*page_size]
    for start in range(0,len(shown),3):
        cols = st.columns(3)
        for col,(_,row) in zip(cols,shown.iloc[start:start+3].iterrows()):
            with col:
                place_card(row,reasons.get(row.place_id))
                saved = row.place_id in favorites
                st.button('♥ Dans mes envies' if saved else '♡ Garder cette idée',key=f'save_{row.place_id}',
                          width='stretch',on_click=_toggle_saved,args=(row.place_id,))
                with st.expander('En savoir un peu plus'):
                    st.write(row.description)
                    st.write('Ambiance : '+str(row.tags))
                    observed = ratings.loc[ratings.place_id==row.place_id]
                    for simulated, label in [(False,'avis partagés dans l’application'),(True,'avis simulés pour la démonstration')]:
                        subset = observed.loc[observed.demo_data==simulated,'rating']
                        if len(subset):
                            st.write(f'★ {subset.mean():.1f}/5 · {len(subset)} {label}')
                    if observed.empty:
                        st.caption('Pas encore d’avis.')
                    place_details(row)
                    if bool(row.demo_data):
                        st.caption('Lieu et emplacement fictifs, créés pour essayer l’application.')


def _toggle_saved(item):
    saved = set(st.session_state.get('saved_places',[]))
    saved.symmetric_difference_update({item})
    st.session_state['saved_places'] = sorted(saved)
