"""
The global filter rail.

Every control here feeds every page. Page-specific controls live on their own
page instead, so it is always clear which knobs have global reach.
"""

from __future__ import annotations

from dash import dcc, html

import data_prep as dp

DATE_MIN, DATE_MAX = dp.date_bounds()
ALL_REGIONS = dp.all_regions()


def layout() -> html.Div:
    return html.Div(
        className="sidebar",
        children=[
            html.Div(
                className="panel",
                children=[
                    html.H2("Filters"),
                    html.P("These apply to every section.", className="hint"),

                    html.Label("Date range", className="control-label"),
                    dcc.DatePickerRange(
                        id="f-dates",
                        min_date_allowed=DATE_MIN,
                        max_date_allowed=DATE_MAX,
                        start_date=DATE_MIN,
                        end_date=DATE_MAX,
                        display_format="MMM YYYY",
                    ),

                    html.Label("Avocado type", className="control-label"),
                    dcc.Checklist(
                        id="f-types",
                        options=[
                            {"label": " Conventional", "value": "conventional"},
                            {"label": " Organic", "value": "organic"},
                        ],
                        value=["conventional", "organic"],
                        labelStyle={"display": "block", "marginBottom": "4px"},
                    ),

                    html.Label("Region level", className="control-label"),
                    dcc.Checklist(
                        id="f-levels",
                        options=[
                            {"label": " Metro markets", "value": "Metro market"},
                            {"label": " Aggregate regions", "value": "Aggregate region"},
                        ],
                        value=["Metro market"],
                        labelStyle={"display": "block", "marginBottom": "4px"},
                    ),

                    html.Div(
                        className="note",
                        style={"marginTop": "12px", "marginBottom": "0"},
                        children=[
                            html.Strong("Why metros only by default. "),
                            "Eleven of the 53 regions are aggregates: West, Northeast, "
                            "California and so on. They already contain the metros inside "
                            "them, so including both double-counts volume and puts the "
                            "aggregates at the top of every ranking by construction.",
                        ],
                    ),

                    html.Label("Regions", className="control-label"),
                    dcc.Dropdown(
                        id="f-regions",
                        options=[{"label": r, "value": r} for r in ALL_REGIONS],
                        value=[],
                        multi=True,
                        placeholder="All regions",
                    ),
                    html.P(
                        "Leave empty for all. The map on the Regions page writes here too.",
                        className="hint",
                        style={"marginTop": "6px", "marginBottom": "0"},
                    ),

                    html.Label("Time grain", className="control-label"),
                    dcc.RadioItems(
                        id="f-freq",
                        options=[
                            {"label": " Weekly", "value": "W"},
                            {"label": " Monthly", "value": "ME"},
                            {"label": " Quarterly", "value": "QE"},
                        ],
                        value="ME",
                        labelStyle={"display": "block", "marginBottom": "4px"},
                    ),
                    html.P(
                        "Weekly over six years is noisy; monthly reads better.",
                        className="hint",
                        style={"marginTop": "6px", "marginBottom": "0"},
                    ),
                ],
            )
        ],
    )
