import streamlit as st


def render_academic(users,places,ratings):
    st.caption('M354 · SYSTÈMES DE RECOMMANDATION · DÉMONSTRATION ACADÉMIQUE')
    st.title('Une sortie commune.\nUne place pour chacun.')
    st.markdown('CITYMIND compose des **expériences de groupe** : trois ou quatre lieux qui '
        'concilient les préférences individuelles, la diversité et la marche. '
        'La satisfaction du participant le moins satisfait reste visible.')
    cols = st.columns(4)
    for col,value,label in zip(cols,[len(users),len(places),len(ratings),
        f'{100*(1-len(ratings)/max(len(users)*len(places),1)):.1f} %'],
        ['Participants','Lieux','Notes observées','Notes manquantes']):
        col.metric(label,value)
    st.divider()
    left,right = st.columns([1.3,1])
    with left:
        st.subheader('Du profil au compromis')
        st.markdown('1. **Décrire** les goûts de chaque participant.\n'
            '2. **Apprendre** des notes et des caractéristiques des lieux.\n'
            '3. **Combiner** les estimations collaboratives et le contenu.\n'
            '4. **Équilibrer** la satisfaction moyenne et la moins bonne satisfaction.\n'
            '5. **Composer** trois itinéraires qui respectent vos contraintes.')
    with right:
        with st.container(border=True):
            st.subheader('Votre première démonstration')
            st.write('Le groupe « Les explorateurs » réunit Camille, Samir et Noa : '
                'lecture et calme, gastronomie et culture, originalité et découverte.')
            st.write('Ouvrez **Itinéraire de groupe**, puis lancez la recherche. '
                'Faites varier l’équité pour observer les compromis.')
    st.subheader('Des algorithmes inspectables')
    st.write('Filtrage collaboratif utilisateurs et lieux · KNN · Cosinus, Pearson et distances · '
        'FunkSVD · NMF masquée · TF-IDF · Ridge · Sept stratégies hybrides')
    st.info('Le catalogue initial présente 35 lieux réels de Fès, avec photos et coordonnées sourcées. '
        'Les profils et notes initiaux restent simulés. Budgets et durées sont des hypothèses de planification. '
        'Le benchmark historique entièrement synthétique est conservé séparément dans data/demo.')


def render(users, places, ratings, db):
    from html import escape
    from src.ui.design import city_art, place_image, image_alt, photo_credit, navigate, place_card, member_badges, eyebrow
    left, right = st.columns([1.15, 1], gap='large', vertical_alignment='center')
    with left:
        eyebrow('Fès se découvre mieux ensemble.')
        st.markdown('<div class="cm-hero"><h1>Des envies différentes.<br>Une sortie <em>ensemble.</em></h1>'
            '<p class="cm-lead">Un café dans la médina, un jardin, un détour par les artisans. Découvrez Fès au rythme de vos envies.</p></div>',unsafe_allow_html=True)
        a,b = st.columns([1.1,1])
        a.button('Composer ma sortie →',type='primary',width='stretch',on_click=navigate,args=('Ma sortie',))
        b.button('Explorer les lieux',width='stretch',on_click=navigate,args=('Explorer',))
        st.markdown('<p class="cm-note">✦ Vos amis, vos envies, votre rythme. On s’occupe des idées.</p>',unsafe_allow_html=True)
        st.caption('Des lieux réels de Fès. Des profils et avis simulés pour essayer.')
    with right:
        hero = places.loc[places['name']=='Bab Boujloud']
        if not hero.empty:
            row = hero.iloc[0]
            st.markdown(f'<div class="cm-hero-photo"><img src="{place_image(row)}" alt="{escape(image_alt(row))}"/>'
                '<div class="cm-hero-location"><span>Votre prochaine découverte</span><strong>Bab Boujloud, Fès</strong></div></div>'
                +photo_credit(row),unsafe_allow_html=True)
        else:
            st.markdown(f'<img class="cm-hero-art" src="{city_art()}" alt="Illustration d’amis en balade entre un café, un musée et un jardin"/>',unsafe_allow_html=True)
    st.write('')
    a,b = st.columns([1,1.6],gap='large')
    with a:
        eyebrow('Le programme ? Vous retrouver.')
        st.subheader('Une sortie en trois petits pas')
        for n,title,body in [('01','Réunissez votre petit monde','Choisissez vos compagnons et leurs envies.'),
                              ('02','Donnez le tempo','Un peu de marche, quelques heures, trois ou quatre étapes.'),
                              ('03','Choisissez votre balade','Comparez les idées et gardez celle qui vous ressemble.')]:
            st.markdown(f'<div class="cm-step"><div class="cm-step-number">{n}</div><div><strong>{title}</strong><p>{body}</p></div></div>',unsafe_allow_html=True)
    with b:
        with st.container(border=True):
            eyebrow('Prêt à essayer')
            groups = {n:m for n,m in db.groups().items() if m}
            if groups:
                group = next(iter(groups))
                st.subheader('Un groupe, plusieurs façons d’aimer la ville.')
                member_badges(groups[group][:6],users)
                st.write('Un groupe est déjà prêt pour découvrir CITYMIND. Vous pouvez le choisir ou composer le vôtre.')
                st.button('Personnaliser mon groupe →',on_click=navigate,args=('Mon groupe',))
            else:
                st.subheader('Les meilleurs moments commencent à plusieurs.')
                st.button('Créer mon premier groupe →',on_click=navigate,args=('Mon groupe',))
    st.write('')
    eyebrow('À chaque humeur, sa découverte')
    st.subheader('Et si on commençait par…')
    choices = places.drop_duplicates('category').head(3)
    columns = st.columns(3)
    for col,(_,row) in zip(columns,choices.iterrows()):
        with col:
            place_card(row)
            st.button('Découvrir d’autres idées →',key=f'home_{row.place_id}',width='stretch',
                on_click=_explore_category,args=(row.category,))


def _explore_category(category):
    from src.ui.design import navigate
    st.session_state['explore_category'] = category
    navigate('Explorer')
