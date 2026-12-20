import numpy as np

from src.group.fairness import jain_index


def group_satisfaction(preferences, fairness=.5):
    values = np.asarray(preferences, dtype=float)
    if values.ndim != 2 or not all(values.shape) or not np.isfinite(values).all():
        raise ValueError('Une matrice non vide de préférences finies est requise.')
    if np.any((values < 0) | (values > 1)) or not 0 <= fairness <= 1:
        raise ValueError('Préférences et coefficient d’équité doivent appartenir à [0,1].')
    individual = values.mean(axis=1)
    mean, minimum = float(individual.mean()), float(individual.min())
    return {'individual': individual.tolist(), 'mean': mean, 'minimum': minimum,
        'std': float(individual.std()), 'gap': float(np.ptp(individual)),
        'jain': jain_index(individual), 'group': (1-fairness)*mean + fairness*minimum}
