"""Générateur déterministe : aucune enseigne ni coordonnée réelle vérifiée."""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pandas as pd

CATEGORIES = ['Café', 'Restaurant', 'Librairie', 'Musée', 'Culture', 'Insolite', 'Parc']
TAGS = {
    'Café': 'calme lecture convivial', 'Restaurant': 'gastronomie convivial découverte',
    'Librairie': 'lecture calme création', 'Musée': 'histoire art découverte',
    'Culture': 'art création spectacle', 'Insolite': 'original découverte création',
    'Parc': 'nature calme promenade',
}


def generate_demo(seed=354):
    rng = np.random.default_rng(seed)
    archetypes = np.array([[1, .25, 1, .3, .35, .45, .7],
                           [.35, 1, .3, 1, .95, .5, .35],
                           [.55, .5, .45, .55, .7, 1, .7]])
    users, places, ratings = [], [], []
    for n in range(35):
        category = CATEGORIES[n % 7]
        places.append(dict(place_id=f'p{n+1:02}', name=f'Lieu fictif {n+1:02} · {category}',
            category=category, description=f'Espace de démonstration : {TAGS[category]}. '
            f'Ambiance {"intimiste" if n % 2 else "animée"}, expérience entièrement fictive.',
            tags=TAGS[category], price_level=int(rng.integers(1, 5)),
            experience_type='intimiste' if n % 2 else 'animée',
            average_duration=int(rng.choice([30, 40, 50, 60])),
            latitude=33.58 + float(rng.uniform(-.018, .018)),
            longitude=-7.62 + float(rng.uniform(-.018, .018)), demo_data=True))
    for n in range(30):
        weights = archetypes[n % 3].copy() if n < 3 else np.clip(
            archetypes[n % 3] + rng.normal(0, .18, 7), 0, 1)
        preferred = CATEGORIES[int(weights.argmax())]
        users.append(dict(user_id=f'u{n+1:02}', name=['Camille (démo)', 'Samir (démo)',
            'Noa (démo)'][n] if n < 3 else f'Profil fictif {n+1:02}',
            category_weights=json.dumps(dict(zip(CATEGORIES, weights.tolist())), ensure_ascii=False),
            preferred_tags=TAGS[preferred], disliked_categories='|'.join(
                c for c, w in zip(CATEGORIES, weights) if w < .3), demo_data=True))
        for j, item in enumerate(rng.choice(35, size=16, replace=False)):
            rating = int(np.clip(np.rint(1.4 + 3.3 * weights[item % 7] + rng.normal(0, .55)), 1, 5))
            ratings.append(dict(user_id=f'u{n+1:02}', place_id=f'p{item+1:02}', rating=rating,
                timestamp=(datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=int(n*16+j))).isoformat(),
                demo_data=True))
    return pd.DataFrame(users), pd.DataFrame(places), pd.DataFrame(ratings)


def write_demo(directory='data/demo'):
    path = Path(directory)
    path.mkdir(parents=True, exist_ok=True)
    for name, frame in zip(['users', 'places', 'ratings'], generate_demo()):
        frame.to_csv(path / f'{name}.csv', index=False, encoding='utf-8')


if __name__ == '__main__':
    write_demo()
