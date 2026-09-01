"""
Avocado sales dashboard — Dash + pandas.

Run locally:       python app.py
Run in production: gunicorn app:server --bind 0.0.0.0:$PORT

Structure
---------
    data_prep.py     all pandas logic, importable and testable on its own
    geo.py           coordinates and the metro / aggregate classification
    components/      sidebar, shared Plotly theme, small layout blocks
    pages/           one module per section, each owning its own callbacks

Pages register their callbacks with Dash's module-level `@callback` decorator,
so importing a page module is enough to wire it up — there is no central
registry to keep in sync.

All four sections are mounted at once inside `dcc.Tabs`, rather than routed with
`dash.page_registry`. That is deliberate: tabs keep every component in the
layout, so switching sections preserves your filters and your map selection
instead of resetting them.
"""

from __future__ import annotations

import os

from dash import Dash, dcc, html

from components import sidebar
from pages import data_page, markets, prices, regions

app = Dash(
    __name__,
    title="Avocado sales dashboard",
    suppress_callback_exceptions=True,
    update_title=None,
)
server = app.server  # gunicorn binds to this


def tab(label: str, value: str, content) -> dcc.Tab:
    return dcc.Tab(
        label=label,
        value=value,
        className="custom-tab",
        selected_className="custom-tab--selected",
        children=content,
    )


app.layout = html.Div(
    [
        html.Div(
            className="masthead",
            children=[
                html.H1("Avocado sales"),
                html.P("Hass Avocado Board weekly retail scan data · "
                       "53 US regions · January 2015 to November 2020"),
            ],
        ),
        html.Div(
            className="shell",
            children=[
                sidebar.layout(),
                html.Div(
                    className="main",
                    children=[
                        dcc.Tabs(
                            id="tabs",
                            value="markets",
                            parent_className="custom-tabs",
                            className="custom-tabs",
                            children=[
                                tab("Markets", "markets", markets.layout()),
                                tab("Prices", "prices", prices.layout()),
                                tab("Regions", "regions", regions.layout()),
                                tab("Data", "data", data_page.layout()),
                            ],
                        )
                    ],
                ),
            ],
        ),
        html.Div(
            className="footer",
            children=[
                "Built with Dash, Plotly and pandas. Source: Hass Avocado Board. ",
                "The price/volume slope is descriptive co-movement, not a causal "
                "estimate of demand.",
            ],
        ),
    ]
)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8050)), debug=False)
