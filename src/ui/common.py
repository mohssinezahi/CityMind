import json
from pathlib import Path

import pandas as pd
import streamlit as st

from src.data.database import Database
from src.data.fes import generate_fes_demo, migrate_fictional_catalog
from src.recommender.user_based import UserBasedCF
from src.recommender.item_based import ItemBasedCF
from src.recommender.content_based import ContentBased
from src.recommender.hybrid import HybridRecommender

ROOT = Path(__file__).resolve().parents[2]
RENAMES = {'user_id':'Identifiant du participant','place_id':'Identifiant du lieu','name':'Nom',
    'category':'Catégorie','description':'Description','tags':'Mots-clés','price_level':'Niveau de prix',
    'average_duration':'Durée sur place (min)','latitude':'Latitude','longitude':'Longitude',
    'demo_data':'Donnée de démonstration','rating':'Note','timestamp':'Horodatage',
    'experience_type':'Expérience','prediction':'Note prédite','score':'Score normalisé','origin':'Origine',
    'neighbor':'Voisin','similarity':'Similarité','category_weights':'Poids des catégories',
    'preferred_tags':'Mots-clés préférés','disliked_categories':'Catégories évitées',
    'collaborative':'Score collaboratif','content':'Score contenu','weighted':'Somme pondérée',
    'reliable':'Voisinage exploitable','hybrid':'Score hybride appliqué','terms':'Termes compatibles'}


def table(frame, **kwargs):
    return st.dataframe(frame.rename(columns=RENAMES),width='stretch',hide_index=True,**kwargs)


def initialize_database():
    import os
    db = Database(os.environ.get('CITYMIND_DB',str(ROOT/'data'/'citymind.sqlite')))
    if not db.initialized():
        db.replace(*generate_fes_demo())
        db.save_group('Les explorateurs · démo',['u01','u02','u03'])
    else:
        migrate_fictional_catalog(db)
    return db


def user_picker(users, label='Participant', key=None):
    names = users.set_index('user_id').name.to_dict()
    return st.selectbox(label,list(names),format_func=lambda u: f'{names[u]} · {u}',key=key)


def selected_defaults():
    path = ROOT/'reports'/'settings.json'
    if path.exists():
        values = json.loads(path.read_text(encoding='utf-8'))
        return int(values['K']),values['metric'],float(values['alpha'])
    return 5,'cosine',.5


@st.cache_resource(show_spinner='On cherche ce qui pourrait vous plaire…',max_entries=4)
def models(users,places,ratings,k=5,metric='cosine',threshold=0.,alpha=.5,content_metric='cosine'):
    cf = UserBasedCF(k,metric,threshold).fit(ratings)
    item = ItemBasedCF(k,threshold).fit(ratings)
    cb = ContentBased(users,places,content_metric).fit(ratings)
    return cf,item,cb,HybridRecommender(cf,cb,alpha)


def explain_components(hybrid,user,items,places):
    rows = []
    for item in items:
        c = hybrid.components(user,item)
        rows.append({'name':places.set_index('place_id').at[item,'name'],
            'collaborative':c['collaborative'],'content':c['content'],'weighted':c['weighted'],
            'hybrid':hybrid.score(user,item),'reliable':c['reliable'],
            'terms':', '.join(c['terms'])})
    table(pd.DataFrame(rows))
    st.caption('Chaque note collaborative est normalisée par (note − 1) / 4. '
        'La somme pondérée utilise alpha ; sans historique suffisant ou voisin fiable, '
        'le score appliqué revient au contenu. Les scores expriment une estimation, pas une probabilité.')
