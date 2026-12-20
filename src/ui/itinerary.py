import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.group.route_optimizer import RouteConfig,optimize_routes
from src.ui.common import models,selected_defaults,table


def route_display(route,rank,members,users,places,pref,hybrid,config,best_score,relaxed=False):
    names = users.set_index('user_id').name.to_dict()
    indexed = places.set_index('place_id')
    items = route['items']
    sat = route['satisfaction']
    label = f'Alternative {rank+1}' if rank else 'Meilleur compromis du pool'
    if relaxed:
        label = f'Proposition avec contraintes assouplies {rank+1}'
    with st.expander(label,expanded=rank==0):
        cols = st.columns(4)
        for c,name,value in zip(cols,['Score objectif','Satisfaction moyenne','Membre le moins satisfait','Distance estimée'],
            [f'{route["score"]:.3f}',f'{sat["mean"]:.1%}',f'{sat["minimum"]:.1%}',f'{route["distance"]:.2f} km']):
            c.metric(name,value)
        st.write(f'**{route["total_minutes"]:.0f} min** au total : {route["visit_minutes"]:.0f} min de visites '
            f'et {route["travel_minutes"]:.0f} min de marche. Diversité : **{route["diversity"]:.3f}**. '
            f'Écart de satisfaction : **{sat["gap"]:.3f}** ; écart-type : **{sat["std"]:.3f}** ; Jain : **{sat["jain"]:.3f}**.')
        st.caption('Distances de Haversine à vol d’oiseau : estimations sans réseau routier. '
            'La marche réelle peut être plus longue. Trajet ouvert, sans retour au départ ni horaires d’ouverture.')
        ordered = indexed.loc[items].copy()
        ordered['Étape'] = range(1,len(items)+1)
        legs = route['legs'] if config.start else [0.]+route['legs']
        ordered['Distance depuis l’étape précédente (km)'] = legs
        ordered['Marche du tronçon (min)'] = [d/config.speed_kmh*60 for d in legs]
        table(ordered.reset_index()[['Étape','name','category','description','average_duration',
            'Distance depuis l’étape précédente (km)','Marche du tronçon (min)','demo_data']])
        map_points = [{'latitude':r.latitude,'longitude':r.longitude,'Étape':f'{n+1}. {r["name"]}'}
                      for n,(_,r) in enumerate(ordered.iterrows())]
        if config.start:
            map_points.insert(0,{'latitude':config.start[0],'longitude':config.start[1],'Étape':'Départ'})
        map_frame = pd.DataFrame(map_points)
        figure = go.Figure(go.Scattermap(lat=map_frame.latitude,lon=map_frame.longitude,mode='lines+markers',
            text=map_frame['Étape'],hoverinfo='text',marker={'size':14,'color':'#087E8B'},line={'width':4,'color':'#087E8B'}))
        figure.update_layout(map={'style':'carto-positron','center':{'lat':map_frame.latitude.mean(),
            'lon':map_frame.longitude.mean()},'zoom':13},height=400,margin={'l':0,'r':0,'t':0,'b':0})
        st.plotly_chart(figure,width='stretch',key=f'map_{relaxed}_{rank}')
        with st.expander('Schéma du parcours disponible sans fond de carte'):
            st.plotly_chart(px.line(map_frame,x='longitude',y='latitude',text='Étape',markers=True,
                labels={'longitude':'Longitude','latitude':'Latitude'}),width='stretch',key=f'route_xy_{relaxed}_{rank}')
        individuals = pd.DataFrame({'Participant':[names.get(u,u) for u in members],'Satisfaction':sat['individual']})
        fig = px.bar(individuals,x='Participant',y='Satisfaction',color='Participant',range_y=[0,1],text_auto='.1%')
        fig.update_layout(showlegend=False)
        st.plotly_chart(fig,width='stretch',key=f'fair_{relaxed}_{rank}')
        worst = members[min(range(len(members)),key=lambda n:sat['individual'][n])]
        best = members[max(range(len(members)),key=lambda n:sat['individual'][n])]
        st.write(f'**{names.get(best,best)}** reçoit la plus forte satisfaction moyenne ; '
            f'**{names.get(worst,worst)}** reçoit la plus faible. Avec λ = {config.fairness:.2f}, '
            f'le compromis vaut (1 − λ) × {sat["mean"]:.3f} + λ × {sat["minimum"]:.3f} = **{sat["group"]:.3f}**.')
        st.write(f'Objectif : {config.w_sat:.2f} × {sat["group"]:.3f} + '
            f'{config.w_div:.2f} × {route["diversity"]:.3f} − {config.w_dist:.2f} × '
            f'{route["travel_penalty"]:.3f} = **{route["score"]:.3f}**.')
        if rank and not relaxed:
            st.write(f'Cette alternative est classée derrière la première car son objectif est inférieur de '
                f'**{best_score-route["score"]:.4f}**, selon les poids et contraintes choisis.')
        st.subheader('Pourquoi ces lieux ?')
        for pos,item in enumerate(items):
            row = indexed.loc[item]
            scores = pref[item]
            beneficiary = scores.idxmax()
            category_count = int((ordered.category==row.category).sum())
            st.markdown(f'**{pos+1}. {row["name"]}**')
            st.write(f'Score le plus élevé pour {names.get(beneficiary,beneficiary)} : {scores.max():.1%} ; '
                f'score le plus faible : {scores.min():.1%}. La catégorie « {row.category} » apparaît '
                f'{category_count} fois dans ce parcours, qui couvre {ordered.category.nunique()} catégories. '
                f'Le tronçon entrant ajoute {legs[pos]:.2f} km. Le lieu appartient à la combinaison '
                'retenue par l’objectif global ; il n’est pas nécessairement le meilleur choix isolé.')
            rows = []
            for member in members:
                c = hybrid.components(member,item)
                rows.append({'Participant':names.get(member,member),'collaborative':c['collaborative'],
                    'content':c['content'],'weighted':c['weighted'],'hybrid':float(pref.at[member,item]),
                    'reliable':c['reliable'],'terms':', '.join(c['terms']),
                    'Voisins utilisés':', '.join(f'{n["neighbor"]} (s={n["similarity"]:.2f}, note={n["rating"]:.0f})' for n in c['neighbors'])})
            table(pd.DataFrame(rows))
        st.caption('Estimations calculées à partir des profils et des notes disponibles. '
            'Les préférences faibles restent visibles ; le modèle ne garantit pas une satisfaction réelle.')


def render(db,users,places,ratings):
    st.title('Une expérience qui rassemble')
    st.write('Composez un parcours de trois ou quatre étapes. L’équité protège le membre le moins satisfait '
        'au niveau du parcours complet : un lieu peut compenser un autre.')
    groups = {n:m for n,m in db.groups().items() if m}
    if not groups:
        st.info('Créez d’abord un groupe avec au moins un participant.')
        return
    with st.form('route_form'):
        group_name = st.selectbox('Groupe',list(groups))
        a,b,c = st.columns(3)
        stops = a.selectbox('Nombre d’étapes',[3,4])
        max_distance = b.number_input('Distance totale maximale (km)',.1,50.,6.,.5)
        max_leg = c.number_input('Marche maximale par tronçon (km)',.1,25.,3.,.5)
        a,b,c = st.columns(3)
        limit_time = a.checkbox('Limiter le temps total',value=True)
        budget = b.number_input('Temps disponible (min)',15,1440,300,15)
        speed = c.number_input('Vitesse de marche (km/h)',1.,8.,4.5,.5)
        start_enabled = st.checkbox('Définir un point de départ')
        a,b = st.columns(2)
        lat = a.number_input('Latitude du départ',-90.,90.,34.06166667,format='%.5f')
        lon = b.number_input('Longitude du départ',-180.,180.,-4.98388889,format='%.5f')
        fairness = st.slider('Équité λ · poids du membre le moins satisfait',0.,1.,.5,.05)
        a,b,c = st.columns(3)
        w_sat = a.slider('Poids satisfaction',0.,2.,1.,.05)
        w_div = b.slider('Poids diversité',0.,1.,.25,.05)
        w_dist = c.slider('Poids distance',0.,1.,.2,.05)
        st.caption('Objectif = poids satisfaction × compromis équitable + poids diversité × diversité '
            '− poids distance × (distance / limite totale). Les limites de trajet et de temps restent des contraintes dures.')
        pool = st.slider('Nombre maximal de candidats explorés',6,18,12)
        default_k,default_metric,default_alpha = selected_defaults()
        alpha = st.slider('Poids collaboratif α',0.,1.,default_alpha,.05)
        strategy = st.selectbox('Stratégie individuelle',['weighted','switching'],
            format_func=lambda x:'Pondération avec repli contenu' if x=='weighted' else 'Commutation collaboratif / contenu')
        unseen = st.checkbox('Exclure les lieux déjà notés par au moins un membre',value=False)
        submitted = st.form_submit_button('Trouver les trois meilleurs itinéraires',type='primary')
    if submitted:
        members = groups[group_name]
        cf,_,cb,hybrid = models(users,places,ratings,default_k,default_metric,0.,alpha)
        candidates = places.copy()
        if unseen:
            seen = set(ratings.loc[ratings.user_id.isin(members),'place_id'])
            candidates = candidates[~candidates.place_id.isin(seen)]
        if len(candidates) < stops:
            st.error('Pas assez de lieux candidats. Autorisez les lieux déjà notés ou importez davantage de lieux.')
        else:
            pref = pd.DataFrame([[hybrid.score(u,i,strategy) for i in candidates.place_id] for u in members],
                                index=members,columns=candidates.place_id)
            config = RouteConfig(stops,max_distance,max_leg,float(budget) if limit_time else None,
                (lat,lon) if start_enabled else None,speed,fairness,w_sat,w_div,w_dist,pool)
            with st.spinner('Exploration des combinaisons et des ordres de visite…'):
                result = optimize_routes(candidates.set_index('place_id'),pref,cb,config)
            st.session_state.route_result = dict(result=result,config=config,pref=pref,members=members,
                alpha=alpha,group=group_name,strategy=strategy,k=default_k,metric=default_metric,
                users=users.copy(),places=places.copy(),ratings=ratings.copy())
    saved = st.session_state.get('route_result')
    if not saved:
        return
    result,config,pref,members = (saved[k] for k in ['result','config','pref','members'])
    _,_,_,hybrid = models(saved['users'],saved['places'],saved['ratings'],saved['k'],saved['metric'],0.,saved['alpha'])
    st.divider()
    st.caption(f'Dernière recherche enregistrée pour « {saved["group"]} » : {config.stops} étapes, '
        f'{config.max_distance:g} km, λ = {config.fairness:g}, α = {saved["alpha"]:g}. '
        'Relancez la recherche après une modification des paramètres ou des données.')
    st.write(f'**{len(result["pool"])} candidats explorés** ; {result.get("feasible_count",0)} combinaisons faisables. '
        f'{result["excluded_coordinates"]} lieux sans coordonnées exclus.')
    if result['pruned']:
        st.info('Le pool réunit des favoris individuels, des catégories variées et, si un départ est renseigné, '
            'des lieux proches. L’optimum est garanti uniquement dans ce pool, pas sur tout le catalogue.')
    routes = result['routes']
    if routes:
        table(pd.DataFrame([{'Itinéraire':n+1,'Objectif':r['score'],'Moyenne':r['satisfaction']['mean'],
            'Minimum':r['satisfaction']['minimum'],'Diversité':r['diversity'],'Distance (km)':r['distance'],
            'Durée (min)':r['total_minutes']} for n,r in enumerate(routes)]))
        if len(routes)<3:
            st.info(f'Seulement {len(routes)} combinaisons distinctes respectent les contraintes dans ce pool.')
    else:
        st.warning(result['reason'])
        routes = result['relaxed_routes']
        if routes:
            limits = result['relaxed_limits']
            st.error(f'ALTERNATIVES ASSOUPLIES — elles ne respectent pas les limites initiales. '
                f'Nouvelle distance totale : {limits["distance"]:g} km ; tronçon : {limits["leg"]:g} km ; '
                f'temps : {limits["time"] if limits["time"] else "sans limite"} min.')
            from dataclasses import replace
            config = replace(config,max_distance=limits['distance'],max_leg=limits['leg'],time_budget=limits['time'])
        else:
            st.info('Aucune alternative trouvée même avec distances doublées et temps augmenté de 50 %.')
    for rank,route in enumerate(routes):
        route_display(route,rank,members,saved['users'],saved['places'],pref,hybrid,config,routes[0]['score'],
                      relaxed=not bool(result['routes']))
