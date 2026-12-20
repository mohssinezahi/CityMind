from dataclasses import dataclass, replace
from itertools import combinations, permutations

import numpy as np

from src.group.diversity import diversity
from src.group.group_satisfaction import group_satisfaction


def haversine(a, b):
    coords = np.asarray([a,b],dtype=float)
    if coords.shape != (2,2) or not np.isfinite(coords).all():
        raise ValueError('Coordonnées géographiques manquantes ou invalides.')
    if np.any(np.abs(coords[:,0]) > 90) or np.any(np.abs(coords[:,1]) > 180):
        raise ValueError('Coordonnées hors limites géographiques.')
    lat1, lon1, lat2, lon2 = np.radians(coords).ravel()
    h = np.sin((lat2-lat1)/2)**2 + np.cos(lat1)*np.cos(lat2)*np.sin((lon2-lon1)/2)**2
    return float(6371.0088 * 2 * np.arcsin(np.sqrt(np.clip(h,0,1))))


@dataclass(frozen=True)
class RouteConfig:
    stops: int = 3
    max_distance: float = 6.
    max_leg: float = 3.
    time_budget: float | None = 300.
    start: tuple | None = None
    speed_kmh: float = 4.5
    fairness: float = .5
    w_sat: float = 1.
    w_div: float = .25
    w_dist: float = .2
    candidate_limit: int = 12

    def validate(self):
        if self.stops not in (3,4) or not self.stops <= self.candidate_limit <= 18:
            raise ValueError('3 ou 4 étapes ; nombre de candidats compris entre le nombre d’étapes et 18.')
        positive = [self.max_distance,self.max_leg,self.speed_kmh]
        if not all(np.isfinite(x) and x > 0 for x in positive):
            raise ValueError('Distance, distance par tronçon et vitesse doivent être positives et finies.')
        if self.time_budget is not None and (not np.isfinite(self.time_budget) or self.time_budget <= 0):
            raise ValueError('Le budget temps doit être positif.')
        if not 0 <= self.fairness <= 1 or any(not np.isfinite(x) or x < 0 for x in [self.w_sat,self.w_div,self.w_dist]):
            raise ValueError('Équité ou poids invalides.')
        if self.start is not None:
            haversine(self.start,self.start)


def prune_candidates(places, preferences, config):
    """Union équilibrée : favoris des membres, catégories, proximité, score collectif."""
    valid = places.dropna(subset=['latitude','longitude'])
    valid = valid.loc[valid.index.intersection(preferences.columns)]
    if len(valid) <= config.candidate_limit:
        return list(valid.index)
    aggregate = preferences[valid.index].mean(axis=0)*(1-config.fairness) + preferences[valid.index].min(axis=0)*config.fairness
    group_order = sorted(valid.index, key=lambda i: (-aggregate[i],i))
    member_lists = [list(row.sort_values(ascending=False,kind='stable').index)
                    for _,row in preferences[valid.index].iterrows()]
    selected = []
    def add(item):
        if item not in selected and len(selected) < config.candidate_limit:
            selected.append(item)
    for rank in range(2):
        for order in member_lists:
            add(order[rank])
    if config.start is not None:
        nearest = sorted(valid.index,key=lambda i: haversine(config.start,valid.loc[i,['latitude','longitude']]))
        for i in nearest[:config.stops]:
            add(i)
    for _, subset in valid.groupby('category',sort=True):
        add(max(subset.index,key=lambda i: (aggregate[i],i)))
    for i in group_order:
        add(i)
    return selected


def _search(places, preferences, content, config, pool):
    coords = places.loc[pool,['latitude','longitude']].to_numpy(float)
    distances = np.array([[haversine(a,b) for b in coords] for a in coords])
    start_distances = np.array([haversine(config.start,c) for c in coords]) if config.start else np.zeros(len(pool))
    ordering = np.array(list(permutations(range(config.stops))))
    candidates = []
    rejected = {'distance':0,'time':0,'leg':0}
    for combo in combinations(range(len(pool)),config.stops):
        ordered = np.asarray(combo)[ordering]
        legs = distances[ordered[:,:-1],ordered[:,1:]]
        if config.start:
            legs = np.column_stack([start_distances[ordered[:,0]],legs])
        leg_valid = (legs <= config.max_leg+1e-10).all(axis=1)
        if not leg_valid.any():
            rejected['leg'] += 1
            continue
        totals = legs.sum(axis=1)
        best = int(np.argmin(np.where(leg_valid,totals,np.inf)))
        total = float(totals[best])
        if total > config.max_distance+1e-10:
            rejected['distance'] += 1
            continue
        items = [pool[i] for i in ordered[best]]
        visit_minutes = float(places.loc[items,'average_duration'].sum())
        travel_minutes = total / config.speed_kmh * 60
        if config.time_budget is not None and visit_minutes+travel_minutes > config.time_budget+1e-10:
            rejected['time'] += 1
            continue
        satisfaction = group_satisfaction(preferences[items].to_numpy(),config.fairness)
        div = diversity(items,places,content)
        penalty = total/config.max_distance
        score = config.w_sat*satisfaction['group']+config.w_div*div-config.w_dist*penalty
        candidates.append({'items':items,'distance':total,'legs':legs[best].tolist(),
            'travel_minutes':travel_minutes,'visit_minutes':visit_minutes,'total_minutes':visit_minutes+travel_minutes,
            'satisfaction':satisfaction,'diversity':div,'travel_penalty':penalty,'score':score})
    candidates.sort(key=lambda r: (-r['score'],r['distance'],r['items']))
    return candidates[:3],rejected,len(candidates)


def optimize_routes(places, preferences, content, config=RouteConfig(), offer_relaxed=True):
    config.validate()
    group_satisfaction(preferences.to_numpy(),config.fairness)
    if not places.index.is_unique or not preferences.columns.is_unique or not preferences.index.is_unique:
        raise ValueError('Identifiants de lieux et membres distincts requis.')
    pool = prune_candidates(places,preferences,config)
    result = {'routes':[],'relaxed_routes':[],'pool':pool,'excluded_coordinates':int(places.latitude.isna().sum()),
        'pruned':len(pool)<len(places.dropna(subset=['latitude','longitude']))}
    if len(pool) < config.stops:
        result['reason'] = 'Pas assez de lieux possédant des coordonnées pour ce nombre d’étapes.'
        return result
    routes,rejected,count = _search(places,preferences,content,config,pool)
    result.update(routes=routes,rejected=rejected,feasible_count=count)
    if not routes:
        result['reason'] = ('Aucune combinaison faisable dans le pool exploré. Rejets : '
            f'{rejected["leg"]} par tronçon, {rejected["distance"]} par distance totale, {rejected["time"]} par temps. '
            'Augmenter le pool peut aussi révéler d’autres solutions.')
        if offer_relaxed:
            relaxed = replace(config,max_distance=config.max_distance*2,max_leg=config.max_leg*2,
                              time_budget=config.time_budget*1.5 if config.time_budget else None)
            result['relaxed_routes'] = _search(places,preferences,content,relaxed,pool)[0]
            result['relaxed_limits'] = {'distance':relaxed.max_distance,'leg':relaxed.max_leg,'time':relaxed.time_budget}
    return result
