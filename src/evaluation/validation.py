import numpy as np
import pandas as pd


def split_ratings(ratings, seed=354, validation_fraction=.15, test_fraction=.15):
    """Partition aléatoire par utilisateur ; les profils très rares restent en train."""
    if validation_fraction <= 0 or test_fraction <= 0 or validation_fraction+test_fraction >= 1:
        raise ValueError('Fractions de partition invalides.')
    rng = np.random.default_rng(seed)
    positions = {'train':[], 'validation':[], 'test':[]}
    frame = ratings.reset_index(drop=True)
    for _, group in frame.groupby('user_id',sort=True):
        idx = rng.permutation(group.index.to_numpy())
        if len(idx) < 4:
            positions['train'].extend(idx)
            continue
        ntest = max(1,int(len(idx)*test_fraction))
        nval = max(1,int(len(idx)*validation_fraction))
        positions['test'].extend(idx[:ntest])
        positions['validation'].extend(idx[ntest:ntest+nval])
        positions['train'].extend(idx[ntest+nval:])
    return tuple(frame.iloc[positions[key]].reset_index(drop=True) for key in ['train','validation','test'])
