"""Parcours grand public : le choix du rythme pilote les paramètres du moteur existant."""
from dataclasses import replace
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.group.route_optimizer import RouteConfig, optimize_routes
from src.ui.common import models, selected_defaults
from src.ui.design import heading, name, member_badges, navigate, place_image, image_alt, photo_credit, place_details, empty_state
from src.ui.route_visual import route_preview

WALKING = {'Petite balade':2.5,'Un peu d’exploration':6.,'On aime marcher':10.}
TIME = {'Deux heures':120.,'Trois heures':180.,'Une demi-journée':300.}
BALANCE = {'Un bon compromis':.5,'Faire plaisir à chacun':.85,'Suivre l’envie générale':.15}


def render(db, users, places, ratings):
    heading('Votre prochaine parenthèse', 'Et si on sortait ensemble ?',
            'Réunissez vos envies. Choisissez le rythme. Découvrez votre programme.')
    groups = {n:m for n,m in db.groups().items() if m}
    if not groups:
        empty_state('Il manque juste votre équipe.', 'Créez un groupe avant de composer votre sortie.')
        st.button('Créer mon groupe →',on_click=navigate,args=('Mon groupe',))
        return
    step = st.session_state.get('outing_step',1)
    st.progress((step-1)/2,text=['1 · Votre petit monde','2 · À votre rythme','3 · Vos idées de sortie'][step-1])
    draft = st.session_state.get('outing_draft',{})
    if step == 1:
        st.subheader('Les compagnons de la balade')
        if st.session_state.get('outing_group') not in groups:
            st.session_state['outing_group'] = draft.get('group') if draft.get('group') in groups else next(iter(groups))
        chosen = st.selectbox('Avec quel groupe ?',list(groups),key='outing_group',format_func=name)
        member_badges(groups[chosen],users)
        a,b = st.columns([1,1])
        if a.button('Choisir notre rythme →',type='primary',width='stretch'):
            st.session_state['outing_draft'] = {**draft,'group':chosen}
            st.session_state['outing_step'] = 2
            st.rerun()
        b.button('Modifier mon groupe',width='stretch',on_click=navigate,args=('Mon groupe',))
        if st.session_state.get('friendly_route_result'):
            if st.button('Retrouver notre dernière sortie'):
                st.session_state['outing_step'] = 3
                st.rerun()
        return
    if step == 2:
        if draft.get('group') not in groups:
            st.session_state['outing_step'] = 1
            st.rerun()
        member_badges(groups[draft['group']],users)
        with st.form('outing_preferences'):
            st.subheader('À quoi ressemble votre moment idéal ?')
            a,b = st.columns(2)
            with a:
                duration = st.select_slider('Combien de temps avez-vous ?',options=list(TIME),value=draft.get('duration','Une demi-journée'))
                walking = st.radio('Côté marche…',list(WALKING),index=list(WALKING).index(draft.get('walking','Un peu d’exploration')))
                st.caption('Petite balade : 2,5 km maximum · Exploration : 6 km · Grande balade : 10 km.')
            with b:
                stops = st.radio('Combien de découvertes ?',[3,4],index=0 if draft.get('stops',3)==3 else 1,horizontal=True,
                    format_func=lambda n:f'{n} étapes')
                balance = st.selectbox('L’esprit de la sortie',list(BALANCE),index=list(BALANCE).index(draft.get('balance','Un bon compromis')),
                    help='« Faire plaisir à chacun » accorde plus d’attention à la personne la moins enthousiaste.')
                varied = st.toggle('Varier les plaisirs',value=draft.get('varied',True))
            with st.expander('Un point de départ ou une préférence en plus ?'):
                available = places.dropna(subset=['latitude','longitude']).set_index('place_id')
                starts = ['free']+list(available.index)
                start_id = st.selectbox('On se retrouve où ?',starts,index=starts.index(draft.get('start_id','free')) if draft.get('start_id','free') in starts else 0,
                    format_func=lambda i:'On choisira sur place' if i=='free' else available.at[i,'name'])
                unseen = st.checkbox('Seulement des lieux que personne n’a encore notés',value=draft.get('unseen',False))
            submitted = st.form_submit_button('Imaginer notre sortie ✦',type='primary',width='stretch')
        if st.button('← Revenir au groupe'):
            st.session_state['outing_step'] = 1
            st.rerun()
        if submitted:
            draft = {**draft,'duration':duration,'walking':walking,'stops':stops,'balance':balance,
                     'varied':varied,'start_id':start_id,'unseen':unseen}
            st.session_state['outing_draft'] = draft
            members = groups[draft['group']]
            candidates = places.copy()
            if unseen:
                seen = set(ratings.loc[ratings.user_id.isin(members),'place_id'])
                candidates = candidates[~candidates.place_id.isin(seen)]
            if len(candidates)<stops:
                st.warning('Il reste trop peu de lieux à découvrir ensemble. Autorisez aussi les lieux déjà notés.')
                return
            k,metric,alpha = selected_defaults()
            with st.spinner('On rapproche vos envies et on dessine votre balade…'):
                _,_,cb,hybrid = models(users,places,ratings,k,metric,0.,alpha)
                preferences = pd.DataFrame([[hybrid.score(u,i) for i in candidates.place_id] for u in members],
                                           index=members,columns=candidates.place_id)
                start = tuple(available.loc[start_id,['latitude','longitude']]) if start_id!='free' else None
                config = RouteConfig(stops=stops,max_distance=WALKING[walking],max_leg=min(3.,WALKING[walking]),
                    time_budget=TIME[duration],start=start,fairness=BALANCE[balance],w_div=.35 if varied else .1)
                result = optimize_routes(candidates.set_index('place_id'),preferences,cb,config)
            st.session_state['friendly_route_result'] = dict(result=result,config=config,preferences=preferences,
                members=members,users=users.copy(),places=places.copy(),group=draft['group'],draft=draft.copy())
            st.session_state['outing_step'] = 3
            st.rerun()
        return
    saved = st.session_state.get('friendly_route_result')
    if not saved:
        st.session_state['outing_step'] = 1
        st.rerun()
    a,b = st.columns([2,1])
    a.caption(f'Votre dernière recherche pour {name(saved["group"])}. Modifiez vos envies pour créer un nouveau programme.')
    if b.button('← Ajuster notre sortie',width='stretch'):
        st.session_state['outing_step'] = 2
        st.rerun()
    result, config = saved['result'],saved['config']
    routes = result['routes']
    relaxed = not bool(routes)
    if relaxed:
        st.warning('On n’a pas trouvé de sortie qui respecte toutes vos envies et vos limites de trajet.')
        if result.get('excluded_coordinates'):
            st.caption('Certains lieux n’ont pas d’emplacement et n’ont pas pu être utilisés.')
        routes = result['relaxed_routes']
        if not routes:
            empty_state('Essayons avec un peu plus de liberté.', 'Prévoyez plus de temps, un peu plus de marche ou moins d’étapes.')
            return
        limits = result['relaxed_limits']
        st.error(f'Ces idées dépassent vos limites initiales. Elles autorisent jusqu’à {limits["distance"]:g} km de trajet '
                 f'et {int(limits["time"])} minutes au total. Elles ne constituent pas des sorties conformes à votre demande.')
        config = replace(config,max_distance=limits['distance'],max_leg=limits['leg'],time_budget=limits['time'])
    else:
        st.markdown('<div class="cm-route-banner"><h2>Votre moment ensemble prend forme.</h2>'
            f'<p>{len(routes)} '+('idée à explorer' if len(routes)==1 else 'façons de passer un bon moment')+
            '. À vous de choisir votre préférée.</p></div>',unsafe_allow_html=True)
    labels = ['Notre suggestion','Une autre envie','Un autre détour'][:len(routes)]
    if relaxed:
        labels = [f'Idée à ajuster {i+1}' for i in range(len(routes))]
    tabs = st.tabs(labels)
    for rank,(tab,route) in enumerate(zip(tabs,routes)):
        with tab:
            display_route(route,rank,saved,config,relaxed)


def display_route(route, rank, saved, config, relaxed):
    indexed = saved['places'].set_index('place_id')
    people = saved['users'].set_index('user_id')
    members = saved['members']
    ordered = indexed.loc[route['items']]
    stats = route['satisfaction']
    legs = route['legs'] if config.start else [0.]+route['legs']
    st.markdown(f'<div class="cm-stats"><div><strong>{len(ordered)} étapes</strong><span>pour varier les moments</span></div>'
        f'<div><strong>{int(round(route["total_minutes"]))} min</strong><span>visites et marche estimées</span></div>'
        f'<div><strong>{route["distance"]:.1f} km</strong><span>de trajet estimé</span></div></div>',unsafe_allow_html=True)
    left,right = st.columns([1.15,1],gap='large')
    with left:
        st.subheader('Le fil de votre balade')
        for pos,(item,row) in enumerate(ordered.iterrows()):
            scores = saved['preferences'][item]
            beneficiary = name(people.at[scores.idxmax(),'name'])
            st.markdown(f'<div class="cm-timeline"><img src="{place_image(row)}" alt="{escape(image_alt(row))}" loading="lazy"/>'
                f'<div><span class="cm-tag">{pos+1} · {escape(row.category)}</span><h3>{escape(row["name"])}</h3>'
                f'<p>~ {int(row.average_duration)} min sur place'+(' · lieu fictif' if bool(row.demo_data) else '')+'</p></div></div>'+photo_credit(row),unsafe_allow_html=True)
            st.caption(f'Une étape qui correspond surtout aux envies de {beneficiary} ({scores.max():.0%} d’affinité estimée). '
                +(f'Environ {legs[pos]/config.speed_kmh*60:.0f} min de marche depuis '+('le départ.' if pos==0 else 'l’étape précédente.') if legs[pos] else 'Votre balade commence ici.'))
            with st.expander(f'Le détail de l’étape {pos+1}'):
                st.write(row.description)
                st.write(f'Ambiance : {row.tags}')
                st.write(f'Budget indicatif : {int(row.price_level)} sur 4.')
                place_details(row)
                st.caption(f'Cette catégorie apparaît {int((ordered.category==row.category).sum())} fois sur les '
                    f'{len(ordered)} étapes. Le lieu participe au compromis de l’ensemble de la sortie.')
    with right:
        st.subheader('Votre parcours en un regard')
        coords = ordered[['latitude','longitude']].copy()
        point_names = [f'{i+1}. {n}' for i,n in enumerate(ordered['name'])]
        if config.start:
            coords = pd.concat([pd.DataFrame([config.start],columns=coords.columns),coords],ignore_index=True)
            point_names = ['Départ']+point_names
        view = st.radio('Vue du parcours',['Aperçu du parcours','Carte en ligne'],horizontal=True,
                        key=f'route_view_{rank}',label_visibility='collapsed')
        if view=='Carte en ligne':
            fig = go.Figure(go.Scattermap(lat=coords.latitude.tolist(),lon=coords.longitude.tolist(),mode='lines+markers',
                text=point_names,hoverinfo='text',marker={'size':14,'color':'#C7553B'},line={'width':4,'color':'#C7553B'}))
            fig.update_layout(map={'style':'carto-positron','center':{'lat':coords.latitude.mean(),'lon':coords.longitude.mean()},'zoom':13},
                height=330,margin={'l':0,'r':0,'t':0,'b':0})
            st.plotly_chart(fig,width='stretch',key=f'friendly_map_{rank}',config={'displayModeBar':False})
            st.caption('Si la carte reste vide, revenez à « Aperçu du parcours », disponible sans connexion.')
        else:
            st.plotly_chart(route_preview(coords,point_names,config.start is not None),width='stretch',
                            key=f'friendly_preview_{rank}',theme=None,config={'displayModeBar':False,'scrollZoom':False})
            st.caption('Suivez les numéros et les flèches. Survolez un point pour retrouver son lieu. '
                       +('Le point 0 est votre départ.' if config.start is not None else ''))
        st.caption('Distances à vol d’oiseau et temps indicatifs. Le chemin réel peut être plus long. '
                   'Vérifiez les horaires et les conditions d’accès avant de partir.')
        with st.container(border=True):
            st.subheader('Et chacun dans tout ça ?')
            for member,value in zip(members,stats['individual']):
                st.progress(float(value),text=f'{name(people.at[member,"name"])} · {value:.0%} d’affinité estimée')
            worst = members[min(range(len(members)),key=lambda i:stats['individual'][i])]
            st.caption('Ces affinités sont des estimations selon vos goûts, pas des garanties de satisfaction.')
            if stats['minimum']<.45:
                st.warning(f'{name(people.at[worst,"name"])} pourrait moins apprécier cette proposition. '
                           'Essayez « Faire plaisir à chacun » ou une autre idée.')
            else:
                st.write(f'Le niveau d’affinité le plus bas reste visible : **{stats["minimum"]:.0%}**, '
                         f'pour **{name(people.at[worst,"name"])}**.')
    if rank and not relaxed:
        best = saved['result']['routes'][0]
        differences = []
        if abs(route['distance']-best['distance'])>.05:
            differences.append(f'{abs(route["distance"]-best["distance"]):.1f} km de marche '+('en plus' if route['distance']>best['distance'] else 'en moins'))
        if abs(stats['minimum']-best['satisfaction']['minimum'])>.005:
            differences.append('une meilleure affinité pour la personne la moins enthousiaste' if stats['minimum']>best['satisfaction']['minimum']
                               else 'une affinité plus faible pour la personne la moins enthousiaste')
        st.info('Par rapport à notre première suggestion : '+(', '.join(differences) if differences else 'un autre choix de lieux, avec des estimations proches')+'.')
    text = _export_route(route,ordered,saved,config,relaxed)
    st.download_button('↓ Garder le programme',text.encode('utf-8'),file_name=f'citymind-sortie-{rank+1}.txt',
                       mime='text/plain',key=f'outing_download_{rank}')
    with st.expander('Comment lire cette proposition ?'):
        st.write('Nous rapprochons les envies de votre groupe, puis cherchons un programme varié avec un trajet raisonnable. '
            'Les propositions sont les meilleures parmi les lieux présélectionnés, pas nécessairement parmi tout le catalogue. '
            'Les avis et préférences utilisés sont ceux de votre dernière recherche. Le parcours ne prévoit pas de retour au départ.')
        st.write(f'Ce programme comprend {ordered.category.nunique()} catégories différentes. '
                 f'Il prévoit {route["visit_minutes"]:.0f} minutes de visite et {route["travel_minutes"]:.0f} minutes de marche estimée.')
        st.caption('Vos préférences et vos avis déclarés guident cette estimation ; les horaires et accès restent à vérifier.'
                   if saved.get('real_accounts') else 'Pour inspecter les calculs, activez l’espace académique dans le menu.')


def _export_route(route, ordered, saved, config, relaxed):
    lines = [f'CITYMIND — Sortie de {name(saved["group"])}',
             'ATTENTION : cette proposition dépasse les contraintes initiales.' if relaxed else 'Programme proposé selon vos envies.',
             f'{route["total_minutes"]:.0f} min estimées · {route["distance"]:.2f} km à vol d’oiseau', '']
    for i,(_,row) in enumerate(ordered.iterrows()):
        lines.extend([f'{i+1}. {row["name"]} — {row.category} — {int(row.average_duration)} min',str(row.description),
                      'Lieu et coordonnées fictifs de démonstration.' if row.demo_data else str(row.get('visit_note','')), ''])
    lines.append('Budgets et durées indicatifs. Proposition fondée sur les préférences et avis déclarés des membres.'
                 if saved.get('real_accounts') else 'Budgets et durées indicatifs. Les avis initiaux utilisés pour les suggestions sont simulés.')
    lines.append('Distances non routières. Vérifiez le trajet réel et les horaires avant toute sortie. Aucun retour au départ inclus.')
    return '\n'.join(lines)
