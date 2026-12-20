"""Lancement : streamlit run app.py"""
import streamlit as st

from src.ui.common import initialize_database
from src.ui import home, group_builder, place_catalog, recommendation_lab, itinerary, algorithm_lab, evaluation
from src.ui import explore, people, outing
from src.ui.design import inject_style



def render():
    db = initialize_database()
    users,places,ratings = db.load()
    with st.sidebar:
        st.markdown('<div class="cm-brand"><span>✦</span> CITYMIND</div><div class="cm-brand-sub">La ville se partage.</div>',unsafe_allow_html=True)
        academic = st.session_state.get('academic_mode',False)
        if academic:
            page = st.radio('Navigation',['Accueil','Créer un groupe','Catalogue des lieux','Recommandations',
                'Itinéraire de groupe','Laboratoire des algorithmes','Évaluation des modèles'],key='academic_page')
        else:
            labels = {'Découvrir':'✦  Découvrir','Explorer':'⌕  Explorer les lieux','Mon groupe':'◉  Mon groupe','Ma sortie':'↗  Ma sortie'}
            page = st.radio('Vos moments ensemble',list(labels),key='experience_page',format_func=labels.get,label_visibility='collapsed')
        st.divider()
        st.caption('Une envie pour chacun. Une sortie pour tous.')
        st.toggle('Espace académique',key='academic_mode',help='Retrouvez les algorithmes, les réglages détaillés, les imports et les résultats du projet.')
        st.caption('À la découverte de Fès. Les profils et avis initiaux sont simulés pour la démonstration.')

    if not academic:
        if page == 'Découvrir':
            home.render(users,places,ratings,db)
        elif page == 'Explorer':
            explore.render(users,places,ratings)
        elif page == 'Mon groupe':
            people.render(db,users,places,ratings)
        else:
            outing.render(db,users,places,ratings)
    elif page == 'Accueil':
        home.render_academic(users,places,ratings)
    elif page == 'Créer un groupe':
        group_builder.render(db,users,places,ratings)
    elif page == 'Catalogue des lieux':
        place_catalog.render(db,users,places,ratings)
    elif page == 'Recommandations':
        recommendation_lab.render(users,places,ratings)
    elif page == 'Itinéraire de groupe':
        itinerary.render(db,users,places,ratings)
    elif page == 'Laboratoire des algorithmes':
        algorithm_lab.render(users,places,ratings)
    else:
        evaluation.render(users,places,ratings)
