import pandas as pd
import streamlit as st

from src.data.loader import read_upload
from src.ui.common import table


def render(db,users,places,ratings):
    st.title('Catalogue des lieux')
    st.caption('Catalogue initial : lieux réels de Fès et photos sourcées. Les niveaux de prix et durées sont indicatifs. '
               '« Donnée de démonstration » reste réservé aux lieux fictifs importés.')
    a,b = st.columns(2)
    categories = a.multiselect('Catégories',sorted(places.category.unique()))
    price = b.slider('Niveau de prix maximal',1,4,4)
    query = st.text_input('Rechercher dans les noms, descriptions et mots-clés')
    filtered = places[places.price_level<=price]
    if categories:
        filtered = filtered[filtered.category.isin(categories)]
    if query:
        mask = filtered[['name','description','tags']].fillna('').agg(' '.join,axis=1).str.contains(query,case=False,regex=False)
        filtered = filtered[mask]
    averages = ratings.groupby('place_id').rating.agg(['mean','count']).rename(columns={'mean':'Note moyenne','count':'Nombre de notes'})
    table(filtered.join(averages,on='place_id'))
    if not filtered.dropna(subset=['latitude','longitude']).empty:
        st.map(filtered.dropna(subset=['latitude','longitude']),latitude='latitude',longitude='longitude')
        st.caption('Fond de carte en ligne ; catalogue, photos et calculs disponibles hors ligne.')
    st.subheader('Importer des CSV validés')
    st.write('Import par fusion des identifiants : les lignes importées remplacent les mêmes identifiants, '
        'les autres lignes sont conservées. Tous les fichiers sont validés ensemble avant une écriture atomique.')
    with st.expander('Format attendu et exemples téléchargeables'):
        st.write('CSV UTF-8 avec en-têtes techniques, séparateur virgule. Notes de 1 à 5, prix de 1 à 4, '
            'durées positives en minutes. demo_data : true ou false. Les références utilisateur/lieu doivent exister. '
            'Les deux coordonnées peuvent être vides : le lieu restera recommandable mais sera exclu des itinéraires.')
        for kind,frame,label in [('users',users,'Profils'),('places',places,'Lieux'),('ratings',ratings,'Notes')]:
            st.download_button(f'Télécharger le CSV — {label}',frame.to_csv(index=False).encode('utf-8-sig'),
                               file_name=f'{kind}.csv',mime='text/csv')
    uploads = [st.file_uploader(label,type='csv',key=f'import_{kind}') for kind,label in
               [('users','Profils CSV (facultatif)'),('places','Lieux CSV (facultatif)'),('ratings','Notes CSV (facultatif)')]]
    if st.button('Valider et importer',disabled=not any(f is not None for f in uploads)):
        try:
            merged = []
            for kind,current,file in zip(['users','places','ratings'],[users,places,ratings],uploads):
                if file is None:
                    merged.append(current)
                    continue
                incoming = read_upload(file,kind)
                keys = ['user_id','place_id'] if kind == 'ratings' else ['user_id' if kind == 'users' else 'place_id']
                merged.append(pd.concat([current,incoming],ignore_index=True).drop_duplicates(keys,keep='last'))
            db.replace(*merged)
            st.success('Import validé et enregistré. Rechargez le catalogue pour voir les nouvelles données.')
            st.rerun()
        except (ValueError,TypeError,pd.errors.ParserError,UnicodeError) as exc:
            st.error(f'Import refusé : {exc}')
