import numpy as np
import pandas as pd
import pytest

from src.ui.route_visual import route_preview


def test_local_route_preview_order_and_projection():
    coords=pd.DataFrame({'latitude':[33.58,33.58,33.59],'longitude':[-7.62,-7.61,-7.61]})
    figure=route_preview(coords,['Départ','Café','Parc'],has_start=True)
    trace=figure.data[0]
    assert list(trace.text)==['0','1','2']
    assert list(trace.customdata)==['Départ','Café','Parc']
    assert trace.y[0]==pytest.approx(trace.y[1])
    assert trace.x[1]==pytest.approx(trace.x[2])
    assert trace.x[1]>trace.x[0] and trace.y[2]>trace.y[1]
    assert figure.layout.yaxis.scaleanchor=='x'
    assert len(figure.layout.annotations)==2
    assert not figure.layout.images


def test_local_preview_coincident_coordinates_stays_finite():
    coords=pd.DataFrame({'latitude':[33.58]*3,'longitude':[-7.62]*3})
    figure=route_preview(coords,['A','B','C'])
    assert np.isfinite(figure.data[0].x).all()
    assert figure.layout.xaxis.range[0]<figure.layout.xaxis.range[1]
    assert len(figure.layout.annotations)==0
