"""Connexion et prise en main progressive des comptes personnels."""
import json

import streamlit as st

from src.ui.design import heading, place_card, CATEGORIES, place_image, photo_credit


def start_session(token):
    # Éliminer les formulaires, identités et itinéraires du compte précédent.
    st.session_state.clear()
    st.session_state['auth_token']=token
    st.rerun()


def entry(store):
    left,right=st.columns([1.1,1],gap='large')
    with left:
        heading('Fès, vos amis, vos envies','Vos prochaines sorties commencent par vous.',
                'Gardez les lieux qui vous tentent, retrouvez vos amis et inventez un programme ensemble.')
        place=store.places().query("place_id == 'p03'").iloc[0]
        st.markdown(f'<div class="cm-hero-photo"><img src="{place_image(place)}" alt="Bab Boujloud à Fès"/>'
                    '<div class="cm-hero-location"><span>À découvrir ensemble</span><strong>Fès vous attend.</strong></div></div>'
                    +photo_credit(place),unsafe_allow_html=True)
    with right:
        action=st.pills('Bienvenue',['Se connecter','Créer mon compte'],default='Se connecter')
        if action=='Créer mon compte':
            with st.form('signup'):
                display=st.text_input('Votre prénom ou surnom',max_chars=60)
                username=st.text_input('Votre identifiant',placeholder='khalid.fes',max_chars=30,
                                       help='Vos amis vous retrouveront avec cet identifiant unique.')
                password=st.text_input('Choisissez un mot de passe',type='password',max_chars=128,
                                       help='Au moins 12 caractères. Une phrase facile à retenir convient.')
                confirm=st.text_input('Confirmez le mot de passe',type='password',max_chars=128)
                st.caption('Votre identifiant et votre prénom sont visibles pour vous retrouver. Vos avis personnalisent les suggestions ; '
                           'rejoindre un groupe autorise le calcul d’un compromis avec ses membres.')
                submitted=st.form_submit_button('Créer mon compte →',type='primary',width='stretch')
            if submitted:
                if password!=confirm:
                    st.error('Les deux mots de passe doivent être identiques.')
                else:
                    try:
                        start_session(store.register(username,password,display))
                    except ValueError as exc:
                        st.error(str(exc))
        else:
            with st.form('login'):
                username=st.text_input('Identifiant',placeholder='Votre @identifiant')
                password=st.text_input('Mot de passe',type='password',max_chars=128)
                submitted=st.form_submit_button('Me connecter →',type='primary',width='stretch')
            if submitted:
                try:
                    start_session(store.login(username,password))
                except ValueError as exc:
                    st.error(str(exc))
        st.caption('Vos envies et groupes restent enregistrés sur ce serveur. Une nouvelle session de navigateur peut nécessiter une connexion.')
        st.divider()
        if st.button('Explorer la démonstration',width='stretch'):
            st.session_state.clear()
            st.session_state['demo_mode']=True
            st.rerun()
        st.caption('Un espace séparé avec des profils simulés pour découvrir le projet et ses algorithmes.')


def preferences(store,token,account,onboarding=False):
    profile=account['profile']
    cats=sorted(store.places().category.unique())
    weights=json.loads(profile['category_weights'])
    # Les choix se mettent à jour immédiatement, avant l'enregistrement.
    with st.container():
        display=st.text_input('Comment vous appelle-t-on ?',value=profile['name'],max_chars=60)
        favorites=st.multiselect('Ce qui vous fait plaisir',cats,default=[c for c in cats if weights.get(c,0)>=.7],
                                 format_func=lambda c:f'{CATEGORIES.get(c,("✦",))[0]} {c}',key='own_favorites')
        remaining=[c for c in cats if c not in favorites]
        previous=st.session_state.get('own_avoided',profile['disliked_categories'].split('|'))
        st.session_state['own_avoided']=[c for c in previous if c in remaining]
        avoided=st.multiselect('Ce que vous préférez éviter',remaining,key='own_avoided')
        tags=st.text_input('Votre ambiance idéale',value=profile['preferred_tags'],
                           placeholder='Calme, nature, artisanat, histoire…',max_chars=300)
        st.caption('Vous pouvez commencer sans historique de visites. Vos envies nous donnent les premières pistes.')
        submitted=st.button('Continuer vers mes découvertes →' if onboarding else 'Enregistrer mes préférences',type='primary')
    if submitted:
        try:
            store.save_profile(token,display,favorites,avoided,tags,advance=onboarding)
            st.session_state['community_notice']='Vos préférences sont enregistrées.'
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))


def visit_control(store,token,row,feedback,prefix):
    item=row['place_id']
    current=feedback.get(item,{})
    choices={'unknown':'Je préfère passer','unvisited':'Jamais visité','visited':'Déjà visité'}
    visit=st.radio('Vous connaissez ce lieu ?',list(choices),format_func=choices.get,
                    index=list(choices).index(current.get('visit','unknown')),key=f'{prefix}_visit_{item}')
    rating=None
    if visit=='visited':
        rating=st.selectbox('Votre note', [None,1,2,3,4,5],index=int(current.get('rating') or 0),
                            format_func=lambda n:'Pas de note pour le moment' if n is None else f'{n} / 5',
                            key=f'{prefix}_rating_{item}')
    elif visit=='unvisited':
        st.caption('Aucune note ne sera ajoutée. Ce lieu peut toujours vous être proposé.')
    if st.button('Enregistrer mon retour',key=f'{prefix}_feedback_{item}',width='stretch'):
        store.record_visit(token,item,visit,rating)
        st.session_state['community_notice']='Retour enregistré.' if rating is not None else 'Réponse enregistrée, sans ajouter de note.'
        st.rerun()


def onboarding(store,token,account):
    if account['stage']==0:
        heading('Bienvenue @'+account['username'],'Qu’est-ce qui vous ressemble ?',
                'Quelques envies suffisent pour commencer. Vous pourrez les changer à tout moment.')
        st.progress(.25,text='1 · Vos envies')
        preferences(store,token,account,onboarding=True)
        return
    heading('On apprend à vous connaître','Vous connaissez déjà ces lieux ?',
            'Notez uniquement les lieux que vous avez visités. Vous pouvez passer cette étape entièrement.')
    st.progress(.65,text='2 · Vos expériences, si vous en avez')
    feedback=store.my_feedback(token)
    known=sum(r['rating'] is not None for r in feedback.values())
    st.caption(f'{known} avis enregistrés · « Jamais visité » et « Je préfère passer » ne sont pas des notes.')
    if st.button('Continuer vers mon fil →',type='primary'):
        store.finish_onboarding(token)
        st.rerun()
    places=store.places().drop_duplicates('category').head(6)
    for offset in range(0,len(places),3):
        for col,(_,row) in zip(st.columns(3),places.iloc[offset:offset+3].iterrows()):
            with col:
                place_card(row)
                visit_control(store,token,row,feedback,'onboarding')
    if st.button('Passer cette étape, je découvre Fès'):
        store.finish_onboarding(token)
        st.rerun()


def profile_page(store,token,account):
    heading('Mon compte','Mes goûts évoluent. Mes idées aussi.',f'Votre identifiant : @{account["username"]}')
    preferences(store,token,account)
    feedback=store.my_feedback(token)
    st.caption(f'{sum(r["rating"] is not None for r in feedback.values())} avis · '
               f'{sum(bool(r["saved"]) for r in feedback.values())} envies enregistrées')
    with st.expander('Changer mon mot de passe'):
        with st.form('change_password'):
            old=st.text_input('Mot de passe actuel',type='password',max_chars=128)
            new=st.text_input('Nouveau mot de passe',type='password',max_chars=128)
            confirmation=st.text_input('Confirmer le nouveau mot de passe',type='password',max_chars=128)
            change=st.form_submit_button('Changer le mot de passe')
        if change:
            if new!=confirmation:
                st.error('Les deux nouveaux mots de passe doivent être identiques.')
            else:
                try:
                    start_session(store.change_password(token,old,new))
                except ValueError as exc:
                    st.error(str(exc))
    with st.expander('Proposer un nouveau lieu à Fès'):
        st.write('Une adresse manque ? Proposez-la. Elle sera ajoutée après vérification, sans inventer de notes.')
        with st.form('suggest_place'):
            title=st.text_input('Nom du lieu',max_chars=100)
            category=st.selectbox('Catégorie du lieu',sorted(store.places().category.unique()))
            address=st.text_input('Adresse ou quartier à Fès',max_chars=300)
            source=st.text_input('Lien vers le lieu',placeholder='https://…',max_chars=1000)
            submitted=st.form_submit_button('Proposer ce lieu')
        if submitted:
            try:
                store.suggest_place(token,title,category,address,source)
                st.success('Merci ! Votre proposition attend sa vérification.')
            except ValueError as exc:
                st.error(str(exc))
        for suggestion in store.my_suggestions(token):
            st.write(suggestion['name']+' · '+('Ajouté au catalogue' if suggestion['status']=='approved' else 'En attente de vérification'))
