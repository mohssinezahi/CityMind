import streamlit as st

from src.ui.design import heading, empty_state


def _start_outing(group_id):
    st.session_state['selected_social_group']=group_id
    st.session_state['personal_page']='Nos sorties'


def friends_page(store,token,account):
    heading('Vos amis, vos prochaines sorties','Retrouvez votre petit monde.',
            f'Partagez votre identifiant @{account["username"]} pour que vos amis vous retrouvent.')
    friends=store.friends(token)
    pending=[f for f in friends if f['incoming'] and f['status']=='pending']
    if pending:
        st.subheader('Ils aimeraient vous retrouver')
        for friend in pending:
            st.write(f'{friend["name"]} · @{friend["username"]}')
            a,b=st.columns(2)
            if a.button('Accepter',key='friend_yes_'+friend['id']):
                store.respond_friend(token,friend['id'],True)
                st.rerun()
            if b.button('Décliner',key='friend_no_'+friend['id']):
                store.respond_friend(token,friend['id'],False)
                st.rerun()
    query=st.text_input('Rechercher un ami par @identifiant',placeholder='Exemple : lina.fes')
    existing={f['id']:f for f in friends}
    results=store.search_people(token,query)
    if len(query.strip().lstrip('@'))>=2 and not results:
        st.info('Aucun compte trouvé. Votre ami doit créer son propre compte avant de vous rejoindre.')
    for person in results:
        with st.container(border=True):
            st.write(f'{person["name"]} · @{person["username"]}')
            previous=existing.get(person['id'])
            if previous and previous['status']!='declined':
                st.caption({'pending':'Invitation en attente','accepted':'Vous êtes amis','declined':'Invitation déclinée'}[previous['status']])
            elif st.button('Ajouter à mes amis',key='add_'+person['id']):
                store.request_friend(token,person['id'])
                st.rerun()
    st.subheader('Mes amis')
    accepted=[f for f in friends if f['status']=='accepted']
    if not accepted:
        st.caption('Vos amis apparaîtront ici après avoir accepté votre demande.')
    for friend in accepted:
        a,b=st.columns([3,1])
        a.write(f'◉ {friend["name"]} · @{friend["username"]}')
        if b.button('Retirer',key='remove_friend_'+friend['id']):
            store.remove_friend(token,friend['id'])
            st.rerun()
    if accepted:
        st.caption('Retirer un ami ne quitte pas vos groupes communs. Vous pouvez quitter un groupe depuis « Mes groupes ».')
    for friend in friends:
        if not friend['incoming'] and friend['status']=='pending':
            st.caption(f'En attente de @{friend["username"]}')
            if st.button('Annuler la demande',key='cancel_friend_'+friend['id']):
                store.remove_friend(token,friend['id'])
                st.rerun()


def groups_page(store,token,account):
    heading('Des envies à réunir','Vos groupes, vos moments.',
            'Invitez vos amis. Chacun confirme sa place et garde la main sur ses propres préférences.')
    for invitation in store.group_invitations(token):
        with st.container(border=True):
            st.write(f'@{invitation["username"]} vous invite dans **{invitation["name"]}**.')
            st.caption('En rejoignant, vous acceptez que vos préférences servent à préparer des sorties et que vos affinités estimées soient visibles au groupe.')
            a,b=st.columns(2)
            if a.button('Rejoindre le groupe',key='join_'+invitation['id'],type='primary'):
                store.respond_group(token,invitation['id'],True)
                st.rerun()
            if b.button('Décliner',key='decline_'+invitation['id']):
                store.respond_group(token,invitation['id'],False)
                st.rerun()
    friends=[f for f in store.friends(token) if f['status']=='accepted']
    labels={f['id']:f'{f["name"]} · @{f["username"]}' for f in friends}
    with st.expander('＋ Créer un groupe',expanded=not bool(store.groups(token))):
        with st.form('new_social_group'):
            title=st.text_input('Nom de notre groupe',placeholder='Les balades du dimanche',max_chars=80)
            invited=st.multiselect('Inviter mes amis',list(labels),format_func=labels.get)
            st.caption('Vous rejoignez votre groupe automatiquement. Les autres membres doivent accepter l’invitation.')
            submit=st.form_submit_button('Créer et inviter',type='primary')
        if submit:
            try:
                group_id=store.create_group(token,title,invited)
                st.session_state['community_notice']='Groupe créé. Vos invitations sont disponibles dans les comptes de vos amis.'
                st.session_state['selected_social_group']=group_id
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    groups=store.groups(token)
    if not groups:
        empty_state('Votre première bande commence ici.', 'Créez un groupe ou acceptez une invitation.')
        return
    for group in groups:
        with st.container(border=True):
            st.subheader(group['name'])
            members=store.group_members(token,group['id'])
            for member in members:
                status={'accepted':'Dans le groupe','invited':'Invitation en attente','declined':'A décliné / quitté'}[member['status']]
                st.write(f'{member["name"]} · @{member["username"]} · {status}')
            if group['owner']==account['id']:
                available=[i for i in labels if i not in {m['id'] for m in members}]
                if available:
                    other=st.selectbox('Inviter un autre ami',available,format_func=labels.get,key='invite_'+group['id'])
                    if st.button('Envoyer l’invitation',key='send_group_'+group['id']):
                        store.invite_group(token,group['id'],other)
                        st.rerun()
            st.button('Préparer une sortie →',key='plan_'+group['id'],type='primary',
                      on_click=_start_outing,args=(group['id'],))
            if group['owner']!=account['id']:
                with st.expander('Quitter ce groupe'):
                    if st.button('Confirmer : quitter le groupe',key='leave_'+group['id']):
                        store.leave_group(token,group['id'])
                        st.session_state.pop('social_route',None)
                        st.rerun()
