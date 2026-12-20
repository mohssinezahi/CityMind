import numpy as np
import pytest

from src.data.demo import generate_demo
from src.recommender.funk_svd import FunkSVD
from src.recommender.nmf import MaskedNMF


@pytest.mark.parametrize('factory', [FunkSVD, MaskedNMF])
def test_training_reproducibility_and_cold_start(factory):
    r = generate_demo()[2]
    a = factory(factors=4, epochs=30).fit(r)
    b = factory(factors=4, epochs=30).fit(r)
    assert a.loss_history[-1] < a.loss_history[0]
    np.testing.assert_allclose(a.P, b.P)
    assert 1 <= a.predict('u01','p01') <= 5
    assert 1 <= a.predict('unknown','unknown') <= 5
    if isinstance(a, MaskedNMF):
        assert np.all(a.P >= 0) and np.all(a.Q >= 0)
        assert a.mask.sum() == len(r)
        assert a.mask.sum() < a.mask.size


def test_missing_cells_not_optimized_as_zero():
    import pandas as pd
    r = pd.DataFrame([('a','x',4),('b','y',4)], columns=['user_id','place_id','rating'])
    for factory in [FunkSVD, MaskedNMF]:
        model = factory(factors=1, epochs=100, regularization=0).fit(r)
        assert model.predict('a','x') == pytest.approx(4, abs=.02)
        assert model.predict('a','y') > 3
