"""Similarités calculées exclusivement sur les coordonnées observées en commun."""
import numpy as np
import pandas as pd


def similarity(a, b, metric='cosine', min_common=2, means=None):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    mask = np.isfinite(a) & np.isfinite(b)
    if mask.sum() < min_common:
        return 0.
    x, y = a[mask], b[mask]
    if metric == 'pearson':
        # Moyennes propres à chaque utilisateur sur toutes ses notes observées.
        ma, mb = means if means is not None else (np.nanmean(a), np.nanmean(b))
        x, y = x - ma, y - mb
    if metric in ('cosine', 'pearson'):
        denominator = np.linalg.norm(x) * np.linalg.norm(y)
        return float(np.clip(x @ y / denominator, -1, 1)) if denominator > 1e-12 else 0.
    if metric == 'euclidean':
        return float(1 / (1 + np.linalg.norm(x - y)))
    if metric == 'manhattan':
        return float(1 / (1 + np.abs(x - y).sum()))
    raise ValueError(f'Mesure inconnue : {metric}')


def jaccard(a, b):
    """Ensembles de feedback positifs ; absence = non observé, pas une note nulle."""
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0.


def similarity_matrix(matrix, metric='cosine', min_common=2):
    values = matrix.to_numpy(float)
    result = np.zeros((len(values), len(values)))
    for i in range(len(values)):
        for j in range(i, len(values)):
            result[i, j] = result[j, i] = similarity(values[i], values[j], metric, min_common)
    return pd.DataFrame(result, index=matrix.index, columns=matrix.index)
