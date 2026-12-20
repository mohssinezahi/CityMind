import json
from uuid import uuid4
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from src.ui.design import heading, name, member_badges, navigate, CATEGORIES


def _group_members(selections, users, categories):
    """Convertit les prénoms saisis en profils neutres, sans inventer d'avis."""
    known = set(users.user_id)
    members, additions, entered = [], [], {}
    for selection in selections:
        if selection in known:
            member = selection
        else:
            nickname = selection.strip()
            if not nickname:
                raise ValueError('Prénom vide.')
            folded = nickname.casefold()
            if folded not in entered:
                member = f'u_{uuid4().hex}'
                entered[folded] = member
                additions.append(dict(user_id=member,name=nickname,
                    category_weights=json.dumps({c:.5 for c in categories},ensure_ascii=False),
                    preferred_tags='',disliked_categories='',demo_data=False))
            member = entered[folded]
        if member not in members:
            members.append(member)
    return members, additions


def render(db,users,places,ratings):
    heading('Les bonnes personnes, les bonnes envies', 'On part avec qui ?',
            'Un petit groupe, des goûts différents. Chacun a son mot à dire.')
    labels = {r.user_id:name(r.name) for r in users.itertuples()}
    groups = db.groups()
    notice = st.session_state.pop('people_notice',None)
    if notice:
        st.success(notice)
    tab = st.pills('Votre groupe',['Le groupe','Les envies de chacun','Les avis'],default='Le groupe')
    if tab == 'Le groupe':
        pending = st.session_state.pop('pending_people_group',None)
        if pending in groups:
            st.session_state['people_group'] = pending
        choice = st.selectbox('Vos groupes',list(groups)+['Créer un nouveau groupe'],key='people_group')
        current = groups.get(choice,[])
        if current:
            st.caption('Membres enregistrés')
            member_badges(current,users)
        with st.form('friendly_group'):
            group_name = st.text_input('Nom du groupe',value=name(choice) if choice in groups else '',placeholder='La bande du samedi')
            selections = st.multiselect('Qui vient ?',list(labels),default=current,
                format_func=lambda u:labels.get(u,u),accept_new_options=True,select_all=False,
                placeholder='Choisissez une personne ou ajoutez un prénom…')
            st.caption('Une personne manque ? Tapez son prénom puis appuyez sur Entrée pour l’ajouter. '
                       'Si une proposition ressemble au prénom, choisissez « Add: … » dans la liste.')
            if st.form_submit_button('Enregistrer mon groupe',type='primary'):
                try:
                    # Conserver le nom existant tant que l’utilisateur ne le renomme pas.
                    target = choice if choice in groups and group_name==name(choice) else group_name
                    members, additions = _group_members(selections,users,sorted(places.category.unique()))
                    db.save_group(target,members,new_users=additions)
                    target = target.strip()
                    st.session_state['pending_people_group'] = target
                    st.session_state['outing_group'] = target
                    st.session_state['outing_draft'] = {**st.session_state.get('outing_draft',{}),'group':target}
                    st.session_state['outing_step'] = 1
                    st.session_state['people_notice'] = ('Votre groupe est prêt. '
                        'Complétez les envies des nouvelles personnes dans « Les envies de chacun » pour personnaliser la sortie.'
                        if additions else 'Votre groupe est prêt. Il ne reste qu’à choisir la sortie !')
                    st.rerun()
                except ValueError:
                    st.error('Donnez un nom à votre groupe et choisissez au moins une personne.')
        st.button('Passer à la sortie →',on_click=navigate,args=('Ma sortie',),width='stretch')
        st.caption('Précisez les goûts de chaque personne dans « Les envies de chacun ».')
    elif tab == 'Les envies de chacun':
        person = st.selectbox('De qui parle-t-on ?',list(labels)+['new'],
            format_func=lambda u:'＋ Ajouter une personne' if u=='new' else labels[u])
        row = None if person=='new' else users.set_index('user_id').loc[person]
        weights = {} if row is None else json.loads(row.category_weights)
        categories = sorted(places.category.unique())
        favorites = [c for c in categories if weights.get(c,0)>=.7]
        dislikes = [] if row is None else [c for c in str(row.disliked_categories).split('|') if c in categories]
        with st.form('friendly_profile'):
            nickname = st.text_input('Prénom ou surnom',value='' if row is None else name(row['name']))
            selected = st.multiselect('Ce qui lui fait plaisir',categories,default=favorites,
                format_func=lambda c:f'{CATEGORIES.get(c,("✦",))[0]} {c}')
            avoided = st.multiselect('Ce qu’on préfère éviter',categories,default=dislikes)
            tags = st.text_input('Son ambiance idéale',value='' if row is None else row.preferred_tags,
                placeholder='Calme, convivial, nature, original…')
            demo = st.checkbox('Ce profil sert uniquement à essayer l’application',value=False if row is None else bool(row.demo_data))
            if st.form_submit_button('Enregistrer ses envies',type='primary'):
                if not nickname.strip():
                    st.error('Ajoutez un prénom ou un surnom.')
                elif set(selected)&set(avoided):
                    st.error('Une même envie ne peut pas être à la fois préférée et évitée.')
                else:
                    new_weights = dict(weights)
                    for category in categories:
                        old_favorite = category in favorites
                        new_weights[category] = weights.get(category,.5) if old_favorite==(category in selected) else (.95 if category in selected else .35)
                    record = dict(user_id=f'u_{uuid4().hex[:8]}' if person=='new' else person,
                        name=nickname.strip(),category_weights=json.dumps(new_weights,ensure_ascii=False),
                        preferred_tags=tags,disliked_categories='|'.join(avoided),demo_data=demo)
                    updated = pd.concat([users[users.user_id!=record['user_id']],pd.DataFrame([record])],ignore_index=True)
                    db.replace(updated,places,ratings)
                    st.session_state['people_notice'] = 'Envies enregistrées. Les prochaines idées en tiendront compte.'
                    st.rerun()
    else:
        st.write('Déjà passé quelque part ? Un avis nous aide à mieux comprendre vos envies.')
        with st.form('friendly_rating'):
            person = st.selectbox('Qui donne son avis ?',list(labels),format_func=labels.get)
            place_names = places.set_index('place_id').name.to_dict()
            item = st.selectbox('À propos de quel lieu ?',list(place_names),format_func=place_names.get)
            rating = st.radio('Votre ressenti',[1,2,3,4,5],index=3,horizontal=True,
                format_func=lambda n:['Pas pour moi','Plutôt déçu','C’était correct','J’ai aimé','Coup de cœur'][n-1])
            demo = st.checkbox('Avis pour essayer l’application',value=True)
            if st.form_submit_button('Partager mon avis',type='primary'):
                row = dict(user_id=person,place_id=item,rating=rating,timestamp=datetime.now(timezone.utc).isoformat(),demo_data=demo)
                existing = ratings[~((ratings.user_id==person)&(ratings.place_id==item))]
                db.replace(users,places,pd.concat([existing,pd.DataFrame([row])],ignore_index=True))
                st.session_state['people_notice'] = 'Merci ! Votre avis a été enregistré.'
                st.rerun()
