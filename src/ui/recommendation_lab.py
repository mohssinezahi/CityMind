import pandas as pd
import plotly.express as px
import streamlit as st

from src.recommender.funk_svd import FunkSVD
from src.recommender.nmf import MaskedNMF
from src.recommender.supervised import SupervisedContent
from src.recommender.hybrid import STRATEGIES
from src.ui.common import models,selected_defaults,user_picker,table,explain_components

METRICS = {'cosine':'Cosinus','pearson':'Pearson','euclidean':'Distance euclidienne','manhattan':'Distance de Manhattan'}
ALGORITHMS = {'user':'Collaboratif utilisateurs','item':'Collaboratif lieux','svd':'FunkSVD',
    'nmf':'NMF masquée','content':'Contenu TF-IDF','ridge':'Régression Ridge',
    **{k:f'Hybride · {v}' for k,v in STRATEGIES.items()}}

DESCRIPTIONS = {
    'weighted':'Combinaison des scores normalisés : α × collaboratif + (1 − α) × contenu. '
        'Retour au contenu si le profil possède moins de trois notes ou aucun voisin exploitable.',
    'switching':'Le modèle utilise le collaboratif avec au moins trois notes et un voisin exploitable pour le lieu ; sinon le contenu.',
    'cascade':'Le collaboratif sélectionne des candidats, puis le contenu classe uniquement ces candidats.',
    'mixed':'Alternance des listes indépendantes collaborative et contenu, suppression des doublons et conservation de leur origine. '
        'L’ordre final provient de cette alternance ; le score pondéré est fourni seulement comme diagnostic.',
    'combination':'Ridge reçoit les vecteurs TF-IDF, les préférences explicites, leurs interactions et des statistiques collaboratives. '
        'La note cible est retirée des statistiques de sa propre ligne d’entraînement.',
    'augmentation':'Un collaboratif produit des prédictions hors pli (trois plis). Une seconde régression Ridge reçoit '
        'ces prédictions en plus des caractéristiques de contenu ; aucun modèle de premier niveau ne voit sa cible hors pli.',
    'meta':'Le modèle de contenu apprend un vecteur de préférence par participant. Un second étage trouve les utilisateurs '
        'proches dans cet espace et agrège leurs notes observées. Il reçoit une représentation complète, pas une prédiction scalaire.',
}


@st.cache_resource(show_spinner='Entraînement de la factorisation…',max_entries=8)
def factor_model(ratings,kind,factors,epochs,learning_rate,regularization):
    return (FunkSVD(factors,epochs,learning_rate,regularization) if kind=='svd' else
            MaskedNMF(factors,epochs,regularization)).fit(ratings)


def controls():
    default_k,default_metric,default_alpha = selected_defaults()
    a,b,c = st.columns(3)
    k = a.slider('K voisins',1,20,default_k)
    metric = b.selectbox('Similarité collaborative',list(METRICS),index=list(METRICS).index(default_metric),format_func=METRICS.get)
    alpha = c.slider('Poids collaboratif α',0.,1.,default_alpha,.05)
    threshold = st.slider('Similarité minimale des voisins',0.,1.,0.,.05)
    st.caption('Valeurs initiales issues de la validation de la démo fournie, lorsqu’un rapport est présent. '
        'Petit K : voisinage local ; grand K : estimation plus générale. Le seuil écarte les voisins faibles. '
        'Après un import, relancez l’évaluation pour justifier de nouveaux paramètres.')
    return k,metric,threshold,alpha


def ridge_explanation(model,user,item):
    details = model.explain(user,item)
    if details['fallback']:
        st.info('Pas de notes pour apprendre la régression : repli sur le contenu.')
        return
    table(pd.DataFrame(details['terms']))
    st.write(f'Constante : {details["intercept"]:.3f} ; somme des autres contributions non affichées : '
        f'{details["remainder"]:.3f}. Note brute = constante + toutes les contributions = '
        f'**{details["raw"]:.3f}** ; note bornée : **{details["prediction"]:.3f}/5**.')
    st.caption('Les contributions expliquent le calcul linéaire du modèle ; elles ne constituent pas des effets causaux.')


def render(users,places,ratings):
    st.title('Recommandations individuelles')
    user = user_picker(users)
    strategy = st.selectbox('Algorithme',list(ALGORITHMS),format_func=ALGORITHMS.get)
    k,metric,threshold,alpha = controls()
    cm = st.selectbox('Similarité du contenu',['cosine','euclidean'],format_func=METRICS.get)
    cf,item,cb,hybrid = models(users,places,ratings,k,metric,threshold,alpha,cm)
    n = st.slider('Nombre de recommandations',3,15,8)
    exclude_seen = st.checkbox('Exclure les lieux déjà notés',value=True)
    ids = list(places.place_id)
    if strategy in STRATEGIES:
        st.info(DESCRIPTIONS[strategy])
        ranking = hybrid.rank(user,ids,strategy,n,exclude_seen)
        if strategy == 'cascade':
            with st.expander('Étape 1 · Candidats collaboratifs'):
                table(pd.DataFrame({'place_id':hybrid.last_candidates,
                    'Score collaboratif':[cf.score(user,i) for i in hybrid.last_candidates]}))
    else:
        model = {'user':cf,'item':item,'content':cb}.get(strategy)
        if strategy in ['svd','nmf']:
            a,b = st.columns(2)
            factors = a.slider('Facteurs latents',2,20,8)
            epochs = b.slider('Époques d’entraînement',10,200,60,10)
            lr = st.number_input('Taux d’apprentissage SGD',.001,.1,.01,.001)
            regularization = st.number_input('Régularisation L2',0.,1.,.03,.01)
            model = factor_model(ratings,strategy,factors,epochs,lr,regularization)
            st.plotly_chart(px.line(x=range(1,len(model.loss_history)+1),y=model.loss_history,
                labels={'x':'Époque','y':'Erreur quadratique sur notes observées'},title='Apprentissage sans imputation des absences'),width='stretch')
            with st.expander('Représentations latentes apprises'):
                st.write('FunkSVD autorise des facteurs signés ; NMF impose leur non-négativité. '
                    'Les facteurs sont des dimensions mathématiques : ils ne possèdent pas de sens sémantique garanti.')
                st.write('Matrice des utilisateurs P')
                st.dataframe(pd.DataFrame(model.P,index=model.matrix.index),width='stretch')
                st.write('Matrice des lieux Q (une ligne par lieu)')
                st.dataframe(pd.DataFrame(model.Q if strategy=='svd' else model.Q.T,index=model.matrix.columns),width='stretch')
        if strategy == 'ridge':
            model = SupervisedContent(cb).fit(ratings)
            st.info('Ridge prédit les notes à partir des préférences explicites, du contenu des lieux et de leurs interactions. '
                'Les scores présentés ici utilisent toutes les notes disponibles ; les performances indépendantes figurent dans Évaluation.')
        ranking = model.recommend(user,ids,n,exclude_seen)
        ranking['score'] = (ranking.prediction-1)/4
    if ranking.empty:
        st.info('Aucun lieu non noté ne reste dans le catalogue pour ce participant.')
        return
    table(ranking.merge(places[['place_id','name','category','demo_data']],on='place_id'))
    st.subheader('Comprendre les estimations')
    selected = st.selectbox('Lieu à expliquer',list(ranking.place_id),format_func=places.set_index('place_id').name.to_dict().get)
    if strategy in STRATEGIES:
        explain_components(hybrid,user,[selected],places)
        st.caption('Le tableau décompose le socle pondéré. Pour les autres hybrides, la transformation décrite ci-dessus détermine le classement final.')
        if strategy == 'meta':
            table(pd.DataFrame(hybrid.meta_neighbors(user),columns=['neighbor','similarity']))
        if strategy == 'augmentation':
            stage = hybrid._stage('augmentation')
            table(pd.DataFrame({'Prédiction collaborative hors pli':stage.oof_predictions[:20]}))
        if strategy in ['combination','augmentation']:
            ridge_explanation(hybrid._stage(strategy),user,selected)
    if strategy == 'ridge':
        ridge_explanation(model,user,selected)
    if strategy in ['user','item']:
        prediction,terms = (cf if strategy=='user' else item).predict_details(user,selected)
        st.latex(r'\hat r_{ui}=\frac{\sum_v s_{uv}r_{vi}}{\sum_v s_{uv}}' if strategy=='user' else
                 r'\hat r_{ui}=\frac{\sum_j s_{ij}r_{uj}}{\sum_j s_{ij}}')
        if terms:
            table(pd.DataFrame(terms))
            st.write(f'La somme pondérée de ces notes donne **{prediction:.3f}/5**. Les voisins de similarité négative ou nulle sont exclus.')
        else:
            st.warning('Voisinage insuffisant : moyenne du lieu, puis moyenne du participant, puis moyenne globale comme repli.')
    if strategy == 'content':
        st.write('Termes positivement compatibles : '+(', '.join(cb.matched_terms(user,selected)) or 'aucun terme positif partagé'))
        st.write(f'Similarité du profil : {cb.content_similarity(user,selected):.3f} ; '
                 f'affinité de catégorie : {cb.category_affinity(user,selected):.3f}. Score = 0,65 × similarité + 0,35 × affinité.')
    if strategy in ['svd','nmf']:
        if user in model.user_index and selected in model.item_index:
            p = model.P[model.user_index[user]]
            q = model.Q[model.item_index[selected]] if strategy=='svd' else model.Q[:,model.item_index[selected]]
            table(pd.DataFrame({'Facteur':range(1,len(p)+1),'Utilisateur':p,'Lieu':q,'Produit':p*q}))
            st.write(f'Produit scalaire brut : {p@q:.3f} ; note finale bornée : {model.predict(user,selected):.3f}/5.')
        else:
            st.info('Profil ou lieu sans note : repli sur les moyennes observées, sans facteur appris.')
