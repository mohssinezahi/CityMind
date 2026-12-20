import json

import numpy as np
import pandas as pd

REQUIRED = {
    'users': ['user_id', 'name', 'category_weights', 'preferred_tags', 'disliked_categories', 'demo_data'],
    'places': ['place_id', 'name', 'category', 'description', 'tags', 'price_level',
               'average_duration', 'latitude', 'longitude', 'demo_data'],
    'ratings': ['user_id', 'place_id', 'rating', 'timestamp', 'demo_data'],
}


def validate_frame(frame, kind):
    missing = set(REQUIRED[kind]) - set(frame.columns)
    if missing:
        raise ValueError(f'{kind} : colonnes absentes : {sorted(missing)}')
    df = frame.copy()
    for col in [c for c in df if c.endswith('_id')] + (['name'] if kind != 'ratings' else []):
        if df[col].isna().any() or df[col].astype(str).str.strip().eq('').any():
            raise ValueError(f'{kind} : {col} ne peut pas être vide.')
        df[col] = df[col].astype(str).str.strip()
    keys = ['user_id', 'place_id'] if kind == 'ratings' else ['user_id' if kind == 'users' else 'place_id']
    if df.duplicated(keys).any():
        raise ValueError(f'{kind} : identifiants dupliqués.')
    flags = df.demo_data.astype(str).str.lower().map({'true': True, 'false': False, '1': True, '0': False})
    if flags.isna().any():
        raise ValueError('demo_data doit être true ou false.')
    df['demo_data'] = flags.astype(bool)
    bounds = {'ratings': {'rating': (1, 5)}, 'places': {'price_level': (1, 4),
        'average_duration': (1, 1440), 'latitude': (-90, 90), 'longitude': (-180, 180)}}
    for col, (low, high) in bounds.get(kind, {}).items():
        values = pd.to_numeric(df[col], errors='coerce')
        nullable = col in ('latitude', 'longitude')
        original_missing = df[col].isna() | df[col].astype(str).str.strip().eq('')
        invalid = (~np.isfinite(values) | ~values.between(low, high))
        if (invalid & ~original_missing if nullable else invalid).any():
            raise ValueError(f'{col} : valeur invalide, intervalle [{low}, {high}].')
        df[col] = values
    if kind == 'places':
        if (df.latitude.isna() != df.longitude.isna()).any():
            raise ValueError('Fournir les deux coordonnées ou laisser les deux vides.')
        for col in ['category', 'description', 'tags']:
            if df[col].isna().any() or df[col].astype(str).str.strip().eq('').any():
                raise ValueError(f'{col} doit contenir du texte.')
        if 'experience_type' not in df:
            df['experience_type'] = 'non précisée'
        df['experience_type'] = df.experience_type.fillna('non précisée')
    if kind == 'ratings':
        # Les avis saisis ont des microsecondes, contrairement aux notes de démo.
        # Le format ISO8601 accepte ces deux précisions dans la même colonne.
        stamps = pd.to_datetime(df.timestamp, format='ISO8601', errors='coerce', utc=True)
        if stamps.isna().any():
            raise ValueError('Horodatage invalide (format ISO 8601 attendu).')
        df['timestamp'] = stamps.map(lambda x: x.isoformat())
    if kind == 'users':
        for raw in df.category_weights:
            try:
                weights = json.loads(raw)
                valid = isinstance(weights, dict) and all(isinstance(k, str) and
                    isinstance(v, (float, int)) and np.isfinite(v) and 0 <= v <= 1 for k, v in weights.items())
            except (ValueError, TypeError):
                valid = False
            if not valid:
                raise ValueError('category_weights : objet JSON de poids entre 0 et 1 requis.')
        for col in ['preferred_tags', 'disliked_categories']:
            df[col] = df[col].fillna('').astype(str)
    return df


def validate_dataset(users, places, ratings):
    users, places, ratings = [validate_frame(f, k) for f, k in
        zip([users, places, ratings], ['users', 'places', 'ratings'])]
    if not set(ratings.user_id) <= set(users.user_id) or not set(ratings.place_id) <= set(places.place_id):
        raise ValueError('Une note référence un utilisateur ou un lieu inconnu.')
    return users, places, ratings
