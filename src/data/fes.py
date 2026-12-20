"""Catalogue local de lieux réels ; les profils et notes restent synthétiques.

Le benchmark entièrement synthétique de data/demo est conservé séparément pour
la reproductibilité des rapports académiques historiques.
"""
import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.data.demo import generate_demo

ROOT = Path(__file__).resolve().parents[2]


def load_fes_places():
    return pd.DataFrame(json.loads((ROOT/'data/fes/places.json').read_text(encoding='utf-8')))


def generate_fes_demo():
    users, _, ratings = generate_demo()
    # Les identifiants et les notes de démonstration sont stables : ce ne sont
    # jamais des avis collectés auprès des établissements ou de leurs visiteurs.
    return users, load_fes_places(), ratings


def migrate_fictional_catalog(db):
    """Remplace uniquement les lieux d'origine intacts, avec sauvegarde SQLite.

    Aucun lieu importé, édité ou lié à un avis réel n'est réattribué. Une seconde
    exécution ne fait rien. Les profils, groupes et notes sont conservés.
    """
    users, places, ratings = db.load()
    _, originals, _ = generate_demo()
    originals = originals.set_index('place_id')
    replacements = load_fes_places().set_index('place_id')
    real_reviews = set(ratings.loc[~ratings.demo_data, 'place_id'])
    eligible = []
    for _, row in places.iterrows():
        item = row.place_id
        if item not in originals.index or item in real_reviews:
            continue
        original = originals.loc[item]
        # Comparaison des champs éditables, en tolérant l'arrondi JSON de SQLite.
        same = all(pd.notna(row.get(k)) and abs(float(row[k])-float(original[k])) < 1e-8 if k in ('latitude','longitude')
                   else row.get(k) == original[k] for k in original.index)
        if same:
            eligible.append(item)
    if not eligible:
        return 0
    backup = db.path.with_name(db.path.stem+'.before-fes.sqlite')
    if not backup.exists():
        with db.connect() as source, sqlite3.connect(backup) as dest:
            source.backup(dest)
    updated = pd.DataFrame([replacements.loc[row.place_id].to_dict() | {'place_id':row.place_id}
                            if row.place_id in eligible else row.to_dict() for _,row in places.iterrows()])
    db.replace(users, updated, ratings)
    return len(eligible)
