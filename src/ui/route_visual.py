"""Aperçu local du parcours : projection plane de coordonnées, sans fond distant."""
import numpy as np
import plotly.graph_objects as go


def route_preview(coords, labels, has_start=False):
    """Les axes en kilomètres conservent les proportions d'une petite zone urbaine."""
    lat = coords.latitude.to_numpy(float)
    lon = coords.longitude.to_numpy(float)
    reference_lat = float(lat.mean())
    x = 6371.0088 * np.radians(lon-lon.mean()) * np.cos(np.radians(reference_lat))
    y = 6371.0088 * np.radians(lat-reference_lat)
    numbers = list(range(0 if has_start else 1,len(coords)+(0 if has_start else 1)))
    # Listes Python : le navigateur reçoit des coordonnées directement inspectables.
    figure = go.Figure(go.Scatter(x=x.tolist(),y=y.tolist(),mode='lines+markers+text',
        text=[str(n) for n in numbers],textposition='middle center',
        textfont={'color':'#FFFFFF','size':14},customdata=list(labels),
        hovertemplate='%{customdata}<extra></extra>',
        marker={'size':32,'color':'#C7553B','line':{'color':'#FFFFFF','width':3}},
        line={'color':'#DDA28C','width':4},cliponaxis=False))
    # Flèches entre étapes, y compris lorsqu'un départ explicite est renseigné.
    for i in range(len(x)-1):
        if np.hypot(x[i+1]-x[i],y[i+1]-y[i])>1e-9:
            figure.add_annotation(x=float(.65*x[i+1]+.35*x[i]),y=float(.65*y[i+1]+.35*y[i]),
                ax=float(.4*x[i+1]+.6*x[i]),ay=float(.4*y[i+1]+.6*y[i]),
                xref='x',yref='y',axref='x',ayref='y',text='',showarrow=True,
                arrowhead=3,arrowsize=1.2,arrowwidth=2,arrowcolor='#A9553C')
    span = max(float(np.ptp(x)),float(np.ptp(y)),.2)
    padding = span*.25
    figure.update_layout(height=320,margin={'l':25,'r':25,'t':25,'b':25},showlegend=False,
        paper_bgcolor='#F3EFE7',plot_bgcolor='#F3EFE7',dragmode='pan',
        xaxis={'visible':False,'range':[float(x.min()-padding),float(x.max()+padding)],'fixedrange':False},
        yaxis={'visible':False,'range':[float(y.min()-padding),float(y.max()+padding)],
               'scaleanchor':'x','scaleratio':1,'fixedrange':False},
        hoverlabel={'bgcolor':'#FFFFFF','font':{'color':'#292C35','size':13}})
    return figure
