import json

import pandas as pd
import plotly.express as px
import streamlit as st

from src.evaluation.comparison import run_experiment
from src.ui.common import ROOT,table


def show_results(result,label):
    st.subheader(label)
    settings = result['settings']
    st.write(f'Graine **{settings["seed"]}** · Entraînement **{settings["train"]}** · Validation **{settings["validation"]}** · '
        f'Test **{settings["test"]}**. Après sélection, réentraînement sur **{settings["final_train"]}** notes ; '
        'les notes de test restent exclues de tous les apprentissages.')
    st.success(f'Paramètres sélectionnés sur validation : K = {settings["K"]}, mesure = {settings["metric"]}, α = {settings["alpha"]}.')
    with st.expander('Justifier K et alpha par les résultats de validation',expanded=True):
        table(result['knn'])
        st.plotly_chart(px.line(result['knn'].sort_values('K'),x='K',y='RMSE',color='Mesure',markers=True,
            title='Effet du voisinage sur la validation'),width='stretch')
        table(result['alpha'])
    table(result['comparison'])
    st.plotly_chart(px.bar(result['comparison'].dropna(subset=['RMSE']),x='RMSE',y='Modèle',orientation='h',
        title='Erreur de prédiction sur le test · plus faible = meilleur'),width='stretch')
    st.plotly_chart(px.bar(result['comparison'],x='Recall@K',y='Modèle',orientation='h',
        title=f'Rappel à {settings["ranking_k"]} sur les notes de test ≥ 4'),width='stretch')
    st.caption('Cascade et mélange définissent un ordre de recommandation : MAE/RMSE non applicables. '
        'Les autres scores de contenu ou hybrides sont convertis en notes par 1 + 4 × score pour cette comparaison.')
    st.subheader('Équité du groupe de démonstration')
    if not result['groups'].empty:
        table(result['groups'])
        st.plotly_chart(px.line(result['groups'],x='Équité λ',y=['Moyenne','Minimum'],markers=True,
            labels={'value':'Satisfaction prédite','variable':'Mesure'}),width='stretch')
    else:
        st.info('Aucun itinéraire faisable pour les paramètres de cette expérience de groupe.')
    st.warning('Les métriques de groupe mesurent les satisfactions PRÉDITES, pas des retours réels sur une sortie. '
        'L’indice de Jain, les métriques de classement et l’optimisation de trajet sont des ajouts d’évaluation et d’ingénierie du projet.')
    for key,label_csv in [('comparison','Comparaison'),('knn','Validation K'),('alpha','Validation alpha'),('groups','Groupes')]:
        st.download_button(f'Exporter — {label_csv}',result[key].to_csv(index=False).encode('utf-8-sig'),
            file_name=f'{key}.csv',mime='text/csv',key=f'export_{key}')


def render(users,places,ratings):
    st.title('Évaluation des modèles')
    st.write('Partition aléatoire par utilisateur, graine 354 : environ 70 % / 15 % / 15 % '
        '(les arrondis donnent 75 % / 12,5 % / 12,5 % sur la démo). '
        'Sélection sur validation, puis réentraînement sur entraînement + validation et mesure finale sur test.')
    st.info('Les classements portent sur tous les lieux non notés dans le jeu d’apprentissage final. '
        'Seules les notes de test ≥ 4 définissent la pertinence ; les autres lieux restent non jugés. '
        'Précision, rappel et F1 sont moyennés sur les utilisateurs ayant au moins un lieu pertinent au test. '
        'La couverture et la diversité utilisent tous les utilisateurs du test. Ce protocole n’est pas une évaluation causale.')
    a,b = st.columns(2)
    factors = a.slider('Nombre de facteurs pour l’expérience',2,16,8)
    epochs = b.slider('Époques de factorisation pour l’expérience',20,120,60,10)
    if st.button('Exécuter les expériences sur les données actuelles',type='primary'):
        status = st.empty()
        try:
            with st.spinner('Calcul réel des expériences ; les résultats ne sont pas simulés…'):
                st.session_state.evaluation_result = run_experiment(users,places,ratings,
                    factors=factors,epochs=epochs,progress=status.info)
            status.success('Expériences terminées.')
        except ValueError as exc:
            st.error(str(exc))
    if 'evaluation_result' in st.session_state:
        st.caption('Résultats de la dernière exécution dans cette session. Relancez après modification des données ou paramètres.')
        show_results(st.session_state.evaluation_result,'Résultats calculés dans cette session')
    elif (ROOT/'reports'/'settings.json').exists():
        result = {key:pd.read_csv(ROOT/'reports'/f'{key}.csv') for key in ['comparison','knn','alpha','groups']}
        result['settings'] = json.loads((ROOT/'reports'/'settings.json').read_text(encoding='utf-8'))
        st.caption('Rapport livré : expérience sur le benchmark entièrement synthétique data/demo (480 notes). '
            'Il ne mesure pas les performances sur le catalogue actuel de Fès. '
            'Lancez une expérience ci-dessus pour évaluer les données actuelles.')
        show_results(result,'Expérience reproductible fournie')
    else:
        st.info('Lancez une expérience pour obtenir les tableaux, courbes et exports.')
