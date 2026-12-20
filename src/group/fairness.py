import numpy as np


def jain_index(values):
    values = np.asarray(values, dtype=float)
    if not len(values) or not np.isfinite(values).all() or np.any(values < 0):
        raise ValueError('Satisfactions finies, positives ou nulles requises.')
    denominator = len(values) * np.square(values).sum()
    # Convention : égalité parfaite à zéro, sans prétendre à une bonne satisfaction.
    return float(values.sum()**2 / denominator) if denominator else 1.
