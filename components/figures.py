"""
Shared Plotly styling.

Every figure in the app pulls its layout from here so the charts stay visually
consistent without each page repeating a layout dict.
"""

from __future__ import annotations

import plotly.graph_objects as go

# Palette. Green reads as the subject; the second colour has to be
# distinguishable from it for colour-blind viewers, so it is a violet rather
# than the usual red.
GREEN = "#4f7942"
GREEN_DARK = "#35522c"
ORANGE = "#b5651d"
VIOLET = "#7a5c9e"
INK = "#1f2a20"
MUTED = "#5c6b5e"

TYPE_COLOURS = {"conventional": GREEN, "organic": ORANGE}
GROUP_COLOURS = {"Group A": GREEN, "Group B": VIOLET}
LEVEL_COLOURS = {"Metro market": GREEN, "Aggregate region": VIOLET}

FONT = "-apple-system, BlinkMacSystemFont, Segoe UI, Roboto, Helvetica, Arial, sans-serif"

PLOT_LAYOUT = dict(
    template="plotly_white",
    font=dict(family=FONT, size=12, color=INK),
    margin=dict(l=55, r=25, t=45, b=40),
    hovermode="x unified",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    paper_bgcolor="white",
    plot_bgcolor="white",
)


def layout(**overrides) -> dict:
    """PLOT_LAYOUT with overrides applied, and hovermode removable.

    Pass hovermode=None to drop it entirely, which is what categorical and
    distribution charts want - unified hover on a box plot is nonsense.
    """
    out = dict(PLOT_LAYOUT)
    for key, value in overrides.items():
        if value is None:
            out.pop(key, None)
        else:
            out[key] = value
    return out


# Plotly fetches map geometry from its CDN by default. The USA topojson is
# vendored into assets/topojson/ so the map renders even if the CDN is blocked
# or slow, which matters on a cold Render free-tier start.
GRAPH_CONFIG = {"displaylogo": False, "topojsonURL": "/assets/topojson/"}
MAP_CONFIG = {**GRAPH_CONFIG, "scrollZoom": True}

GEO_STYLE = dict(
    bgcolor="white",
    landcolor="#f2f4f0",
    lakecolor="white",
    subunitcolor="#cfd6ca",
    countrycolor="#b9c2b4",
    showsubunits=True,
    showcountries=True,
)

TABLE_STYLE = dict(
    style_table={"overflowX": "auto"},
    style_cell={
        "fontFamily": FONT,
        "fontSize": "12.5px",
        "padding": "7px 10px",
        "textAlign": "right",
        "border": "1px solid #eceee9",
    },
    style_header={
        "backgroundColor": "#e8efe4",
        "fontWeight": "600",
        "textAlign": "right",
        "border": "1px solid #dfe4dc",
    },
    style_data_conditional=[
        {"if": {"row_index": "odd"}, "backgroundColor": "#fafbf9"},
        {"if": {"column_id": "Variable"}, "textAlign": "left", "fontWeight": "500"},
        {"if": {"column_id": "Statistic"}, "textAlign": "left", "fontWeight": "500"},
        {"if": {"column_id": "Region"}, "textAlign": "left", "fontWeight": "500"},
        {"if": {"column_id": "Level"}, "textAlign": "left"},
        {"if": {"column_id": "Type"}, "textAlign": "left"},
        {"if": {"column_id": "Date"}, "textAlign": "left"},
    ],
)


def empty_fig(message: str = "No data for the current filters") -> go.Figure:
    """Placeholder figure.

    An empty chart with no explanation looks like a bug. This says which lever
    to pull instead.
    """
    fig = go.Figure()
    fig.update_layout(
        **layout(hovermode=None),
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        annotations=[
            dict(
                text=message, xref="paper", yref="paper", x=0.5, y=0.5,
                showarrow=False, font=dict(size=13.5, color=MUTED),
            )
        ],
    )
    return fig
