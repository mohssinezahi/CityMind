import json
from datetime import datetime, timezone
from uuid import uuid4

import pandas as pd
import streamlit as st

from src.ui.common import user_picker, table


def render(db,users,places,ratings):
    st.title('Composer votre groupe')
    st.write('Des préférences explicites permettent de recommander dès la première visite.')
    names = users.set_index('user_id').name.to_dict()
    with st.form('group_form'):
        group_name = st.text_input('Nom du groupe',value='Mon groupe')
        members = st.multiselect('Participants',list(names),default=list(names)[:3],format_func=names.get)
        if st.form_submit_button('Enregistrer le groupe'):
            try:
                db.save_group(group_name,members)
                st.success('Groupe enregistré dans SQLite.')
            except ValueError as exc:
                st.error(str(exc))
    st.subheader('Groupes enregistrés')
    table(pd.DataFrame([{'Groupe':n,'Participants':', '.join(names.get(u,u) for u in members)}
                       for n,members in db.groups().items()]))
    st.subheader('Profils et préférences')
    mode = st.radio('Profil',['Modifier un participant','Créer un participant'],horizontal=True)
    new = mode == 'Créer un participant'
    selected = None if new else user_picker(users,key='edit_user')
    row = None if new else users.set_index('user_id').loc[selected]
    weights = {} if new else json.loads(row.category_weights)
    categories = sorted(places.category.unique())
    with st.form('profile_form'):
        name = st.text_input('Nom du participant',value='' if new else row['name'])
        tags = st.text_input('Mots-clés préférés',value='' if new else row.preferred_tags)
        disliked = st.multiselect('Catégories à éviter',categories,default=[] if new else
            [c for c in str(row.disliked_categories).split('|') if c in categories])
        st.caption('Poids de préférence : 0 = aucun intérêt, 1 = très apprécié. Une catégorie évitée reçoit une affinité nulle.')
        chosen = {}
        cols = st.columns(3)
        for idx,category in enumerate(categories):
            chosen[category] = cols[idx%3].slider(category,0.,1.,float(weights.get(category,.5)),.05)
        synthetic = st.checkbox('Profil de démonstration',value=True if new else bool(row.demo_data))
        submitted = st.form_submit_button('Enregistrer le profil')
        if submitted:
            if not name.strip():
                st.error('Le nom est requis.')
            else:
                record = dict(user_id=f'u_{uuid4().hex[:8]}' if new else selected,name=name.strip(),
                    preferred_tags=tags,disliked_categories='|'.join(disliked),
                    category_weights=json.dumps(chosen,ensure_ascii=False),demo_data=synthetic)
                updated = pd.concat([users[users.user_id != record['user_id']],pd.DataFrame([record])],ignore_index=True)
                db.replace(updated,places,ratings)
                st.rerun()
    st.subheader('Enregistrer une note')
    with st.form('rating_form'):
        participant = user_picker(users,key='rating_user')
        labels = places.set_index('place_id').name.to_dict()
        place = st.selectbox('Lieu',list(labels),format_func=labels.get)
        rating = st.slider('Note explicite',1,5,4)
        is_demo = st.checkbox('Interaction de démonstration',value=True)
        if st.form_submit_button('Enregistrer la note'):
            record = dict(user_id=participant,place_id=place,rating=rating,
                timestamp=datetime.now(timezone.utc).isoformat(),demo_data=is_demo)
            updated = ratings[~((ratings.user_id==participant)&(ratings.place_id==place))]
            db.replace(users,places,pd.concat([updated,pd.DataFrame([record])],ignore_index=True))
            st.success('Note enregistrée ; une note existante pour cette paire est remplacée.')
            st.rerun()
    table(ratings.tail(20).merge(places[['place_id','name']],on='place_id'))
