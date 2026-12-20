import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from src.recommender.base import interaction_matrix
from src.recommender.hybrid import STRATEGIES
from src.recommender.similarity import jaccard
from src.ui.common import models,user_picker,table
from src.ui.recommendation_lab import controls,factor_model,DESCRIPTIONS


def heatmap(frame,title):
    st.plotly_chart(px.imshow(frame,aspect='auto',color_continuous_scale='Teal',title=title),width='stretch')


def render(users,places,ratings):
    st.title('Laboratoire des algorithmes')
    st.write('Inspectez les données et les calculs intermédiaires. Les matrices ci-dessous utilisent toutes les notes '
        'disponibles pour la démonstration ; seul le protocole de la page Évaluation mesure la généralisation.')
    k,metric,threshold,alpha = controls()
    cf,item,cb,hybrid = models(users,places,ratings,k,metric,threshold,alpha)
    user = user_picker(users,key='lab_user')
    tab = st.radio('Expérience',['Matrice et voisinage','Représentation du contenu','Facteurs latents','Sept hybrides'],horizontal=True)
    if tab == 'Matrice et voisinage':
        matrix = interaction_matrix(ratings,list(users.user_id),list(places.place_id))
        st.subheader('Matrice utilisateur × lieu')
        st.caption('Cases vides / NaN = absence de note. Une absence ne vaut jamais zéro.')
        st.dataframe(matrix,width='stretch')
        heatmap(cf.similarities,'Similarités entre utilisateurs')
        st.write('Cosinus et distances utilisent les notes communes (au moins deux). Pearson utilise les notes communes '
            'centrées par la moyenne de toutes les notes observées de chaque utilisateur. Une norme nulle donne une similarité nulle.')
        st.latex(r's_{cos}(x,y)=\frac{x^Ty}{\|x\|\|y\|},\quad s_d(x,y)=\frac{1}{1+d(x,y)}')
        table(pd.DataFrame(cf.neighbors(user),columns=['neighbor','similarity']))
        heatmap(item.similarities,'Similarités cosinus entre lieux')
        comparison = user_picker(users,'Deuxième profil pour Jaccard',key='jaccard_user')
        liked_a = set(ratings.loc[(ratings.user_id==user)&(ratings.rating>=4),'place_id'])
        liked_b = set(ratings.loc[(ratings.user_id==comparison)&(ratings.rating>=4),'place_id'])
        st.metric('Jaccard des lieux appréciés (note ≥ 4)',f'{jaccard(liked_a,liked_b):.3f}')
        st.caption('Jaccard est une démonstration optionnelle sur ensembles implicites ; il n’est pas utilisé pour pondérer les notes explicites.')
    elif tab == 'Représentation du contenu':
        terms = cb.vectorizer.get_feature_names_out()
        st.write('TF-IDF sur noms, catégories, descriptions, mots-clés, expérience et niveau de prix ; '
            'normalisation L2, unigrammes et bigrammes. Les préférences déclarées et les notes observées composent le profil signé.')
        st.dataframe(pd.DataFrame(cb.features,index=cb.ids,columns=terms),width='stretch')
        if user in cb.profiles:
            profile = cb.profiles[user]
            strongest = np.argsort(-np.abs(profile))[:20]
            table(pd.DataFrame({'Terme':terms[strongest],'Poids du profil':profile[strongest]}))
        heatmap(pd.DataFrame(cb.item_similarities,index=cb.ids,columns=cb.ids),'Proximité textuelle des lieux')
        st.caption('Les poids négatifs représentent les aversions. Cosinus tronqué à [0,1] ou distance euclidienne '
            'entre vecteurs normalisés (1 − distance/2). Les préférences de catégories complètent le signal textuel.')
    elif tab == 'Facteurs latents':
        factors = st.slider('Dimensions latentes',2,16,6)
        epochs = st.slider('Itérations',10,150,60,10)
        svd = factor_model(ratings,'svd',factors,epochs,.01,.03)
        nmf = factor_model(ratings,'nmf',factors,epochs,.01,.03)
        st.latex(r'\min_{P,Q}\sum_{(u,i)\in\Omega}(r_{ui}-p_u^Tq_i)^2+\beta(\|P\|_F^2+\|Q\|_F^2)')
        st.write('Ω contient seulement les notes observées. FunkSVD utilise SGD avec pénalité par interaction ; '
            'NMF utilise une pénalité globale et des mises à jour multiplicatives avec masque. Leurs pertes affichées sont les MSE observées, hors pénalité.')
        loss = pd.DataFrame({'Époque':range(1,epochs+1),'FunkSVD':svd.loss_history,'NMF':nmf.loss_history})
        st.plotly_chart(px.line(loss,x='Époque',y=['FunkSVD','NMF'],labels={'value':'MSE observée','variable':'Modèle'}),width='stretch')
        for label,model,reconstruction in [('FunkSVD',svd,svd.P@svd.Q.T),('NMF',nmf,nmf.P@nmf.Q)]:
            with st.expander(f'{label} · facteurs et reconstruction',expanded=True):
                st.write('Facteurs utilisateurs P')
                st.dataframe(pd.DataFrame(model.P,index=model.matrix.index),width='stretch')
                st.write('Facteurs lieux Q (une ligne par lieu)')
                st.dataframe(pd.DataFrame(model.Q if label=='FunkSVD' else model.Q.T,index=model.matrix.columns),width='stretch')
                heatmap(pd.DataFrame(np.clip(reconstruction,1,5),index=model.matrix.index,columns=model.matrix.columns),
                        f'{label} · reconstruction bornée à [1,5]')
    else:
        strategy = st.selectbox('Stratégie hybride',list(STRATEGIES),format_func=STRATEGIES.get)
        st.info(DESCRIPTIONS[strategy])
        ranking = hybrid.rank(user,list(places.place_id),strategy,n=8)
        if strategy == 'cascade':
            st.write('Candidats du premier étage : '+', '.join(hybrid.last_candidates))
        table(ranking.merge(places[['place_id','name']],on='place_id'))
        if strategy == 'weighted':
            st.latex(r'S=\alpha S_{CF}+(1-\alpha)S_{CB}')
            rows = []
            for i in ranking.place_id:
                c = hybrid.components(user,i)
                rows.append({'place_id':i,'collaborative':c['collaborative'],'content':c['content'],
                    'weighted':c['weighted'],'hybrid':hybrid.score(user,i),'reliable':c['reliable']})
            table(pd.DataFrame(rows))
        if strategy == 'meta':
            table(pd.DataFrame(hybrid.meta_neighbors(user),columns=['neighbor','similarity']))
        if strategy == 'augmentation':
            stage = hybrid._stage(strategy)
            table(pd.DataFrame({'Prédiction hors pli':stage.oof_predictions,'Note cible':ratings.rating.to_numpy()}))
