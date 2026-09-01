"""
Regions — the interactive map, selection, and A/B group comparison.

Interaction model
-----------------
The sidebar's region dropdown (`f-regions`) is the single source of truth for
"which regions am I looking at". The map, the preset dropdown and the clear
button all write into it; nothing keeps a second hidden copy of the selection.
That is what stops the map and the dropdown drifting apart.
"""

from __future__ import annotations

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from dash import (
    Input,
    Output,
    State,
    callback,
    callback_context,
    dash_table,
    dcc,
    html,
    no_update,
)

import data_prep as dp
import geo
from components import blocks as bk
from components import figures as fx

MAP_METRICS = {
    "total_volume": "Total volume",
    "vw_price": "Price paid ($)",
    "mean_price": "Mean price ($)",
    "median_price": "Median price ($)",
    "cv_price": "Price volatility (CV)",
    "organic_share": "Organic share (%)",
    "revenue": "Revenue ($)",
}

ALL_REGIONS = dp.all_regions()


def layout() -> html.Div:
    return html.Div(
        [
            bk.panel(
                "Map",
                "Markers are sized by volume. Click one to add or remove it from the "
                "selection; drag a box or lasso to take several at once. Everything "
                "below, and every other page, follows the selection.",
                html.Div(
                    style={"display": "flex", "gap": "18px", "flexWrap": "wrap",
                           "alignItems": "flex-end", "marginBottom": "10px"},
                    children=[
                        html.Div(
                            style={"flex": "1 1 240px"},
                            children=[
                                html.Label("Colour by", className="control-label"),
                                dcc.Dropdown(
                                    id="rg-metric",
                                    options=[{"label": v, "value": k}
                                             for k, v in MAP_METRICS.items()],
                                    value="total_volume", clearable=False,
                                ),
                            ],
                        ),
                        html.Div(
                            style={"flex": "1 1 240px"},
                            children=[
                                html.Label("Preset selection", className="control-label"),
                                dcc.Dropdown(
                                    id="rg-preset",
                                    options=[{"label": k, "value": k} for k in geo.PRESETS],
                                    placeholder="Load a group of regions…",
                                ),
                            ],
                        ),
                        html.Div(
                            children=[
                                html.Button("Clear selection", id="rg-clear",
                                            className="btn ghost", n_clicks=0),
                                html.Button("Send to Group A", id="rg-to-a",
                                            className="btn", n_clicks=0),
                                html.Button("Send to Group B", id="rg-to-b",
                                            className="btn b-btn", n_clicks=0),
                            ],
                        ),
                    ],
                ),
                dcc.Graph(id="rg-map", config=fx.MAP_CONFIG, style={"height": "520px"}),
                html.P(id="rg-selection-text", className="hint",
                       style={"marginTop": "10px", "marginBottom": "0"}),
            ),

            bk.panel(
                "Price by region over time",
                "One line per selected region. Above about a dozen regions this stops "
                "being readable, which is itself a reason to compare groups instead.",
                dcc.Graph(id="rg-lines", config=fx.GRAPH_CONFIG),
            ),

            bk.panel(
                "Descriptive statistics for the selection",
                "Every numeric variable in view, with the five-number summary plus "
                "dispersion and shape.",
                dash_table.DataTable(id="rg-describe", **fx.TABLE_STYLE),
                bk.subhead("Region by region"),
                dash_table.DataTable(id="rg-regions", sort_action="native",
                                     page_size=12, **fx.TABLE_STYLE),
            ),

            bk.panel(
                "Compare two groups",
                "Build a group from the map, send it to A or B, then change the "
                "selection and send the next one. The groups are independent of the "
                "current selection once set.",
                html.Div(
                    className="group-grid",
                    children=[
                        html.Div(
                            className="group-card a",
                            children=[
                                html.H4("Group A"),
                                dcc.Dropdown(
                                    id="rg-group-a",
                                    options=[{"label": r, "value": r} for r in ALL_REGIONS],
                                    value=["Los Angeles", "San Francisco", "San Diego",
                                           "Sacramento"],
                                    multi=True,
                                ),
                            ],
                        ),
                        html.Div(
                            className="group-card b",
                            children=[
                                html.H4("Group B"),
                                dcc.Dropdown(
                                    id="rg-group-b",
                                    options=[{"label": r, "value": r} for r in ALL_REGIONS],
                                    value=["New York", "Boston", "Philadelphia", "Albany"],
                                    multi=True,
                                ),
                            ],
                        ),
                    ],
                ),
                bk.subhead("Side by side"),
                dash_table.DataTable(id="rg-compare", **fx.TABLE_STYLE),
                html.Div(
                    className="two-col",
                    style={"marginTop": "18px"},
                    children=[
                        dcc.Graph(id="rg-group-lines", config=fx.GRAPH_CONFIG),
                        dcc.Graph(id="rg-group-box", config=fx.GRAPH_CONFIG),
                    ],
                ),
            ),
        ]
    )


# ---------------------------------------------------------------------------
# Selection: map, presets and clear all write into the sidebar dropdown
# ---------------------------------------------------------------------------
@callback(
    Output("f-regions", "value"),
    Input("rg-map", "clickData"),
    Input("rg-map", "selectedData"),
    Input("rg-preset", "value"),
    Input("rg-clear", "n_clicks"),
    State("f-regions", "value"),
    prevent_initial_call=True,
)
def sync_selection(click, selected, preset, _clear, current):
    trigger = callback_context.triggered_id
    current = list(current or [])

    if trigger == "rg-clear":
        return []

    if trigger == "rg-preset" and preset:
        return geo.PRESETS[preset]

    if trigger == "rg-map":
        # A lasso or box drag replaces the selection outright.
        if selected and selected.get("points"):
            names = [p["customdata"][0] for p in selected["points"] if "customdata" in p]
            if names:
                return sorted(set(names))
        # A plain click toggles one region.
        if click and click.get("points"):
            name = click["points"][0].get("customdata", [None])[0]
            if name:
                if name in current:
                    current.remove(name)
                else:
                    current.append(name)
                return sorted(current)

    return no_update


@callback(
    Output("rg-group-a", "value"),
    Input("rg-to-a", "n_clicks"),
    State("f-regions", "value"),
    prevent_initial_call=True,
)
def to_group_a(_, selection):
    return sorted(selection or [])


@callback(
    Output("rg-group-b", "value"),
    Input("rg-to-b", "n_clicks"),
    State("f-regions", "value"),
    prevent_initial_call=True,
)
def to_group_b(_, selection):
    return sorted(selection or [])


# ---------------------------------------------------------------------------
# Map
# ---------------------------------------------------------------------------
@callback(
    Output("rg-map", "figure"),
    Output("rg-selection-text", "children"),
    Input("f-dates", "start_date"),
    Input("f-dates", "end_date"),
    Input("f-types", "value"),
    Input("f-levels", "value"),
    Input("f-regions", "value"),
    Input("rg-metric", "value"),
)
def update_map(start, end, types, levels, selected, metric):
    # Deliberately not filtered by region: the map has to keep showing the
    # regions you have not picked, otherwise you cannot pick them.
    df = dp.filter_df(dp.load_data(), start, end, types, None, levels)
    rsum = dp.region_summary(df)

    if rsum.empty:
        return fx.empty_fig(), ""

    selected = selected or []
    rsum["marker_size"] = np.sqrt(rsum["total_volume"].clip(lower=1))

    fig = px.scatter_geo(
        rsum, lat="lat", lon="lon", color=metric, size="marker_size",
        hover_name="region", custom_data=["region"], scope="usa",
        color_continuous_scale="Viridis", size_max=34,
        labels={metric: MAP_METRICS[metric]},
    )
    fig.update_traces(
        marker=dict(line=dict(width=1, color="rgba(255,255,255,0.85)")),
        hovertemplate="<b>%{hovertext}</b><br>" + MAP_METRICS[metric]
                      + ": %{marker.color:,.2f}<extra></extra>",
        selected=dict(marker=dict(opacity=1.0)),
        unselected=dict(marker=dict(opacity=0.3)),
    )

    chosen = rsum.loc[rsum["region"].isin(selected)]
    if not chosen.empty:
        fig.add_trace(
            go.Scattergeo(
                lat=chosen["lat"], lon=chosen["lon"], mode="markers",
                marker=dict(size=20, color="rgba(0,0,0,0)",
                            line=dict(width=2.5, color="#d1495b")),
                hoverinfo="skip", showlegend=False, name="Selected",
            )
        )

    fig.update_layout(
        **fx.layout(hovermode=None),
        dragmode="select", clickmode="event+select", height=520,
        geo=fx.GEO_STYLE,
        coloraxis_colorbar=dict(title=MAP_METRICS[metric], thickness=12),
    )

    if not selected:
        note = f"Nothing selected, so all {len(rsum)} regions in view are included."
    elif len(selected) <= 6:
        note = "Selected: " + ", ".join(selected)
    else:
        note = f"{len(selected)} regions selected."

    return fig, note


# ---------------------------------------------------------------------------
# Selection detail
# ---------------------------------------------------------------------------
@callback(
    Output("rg-lines", "figure"),
    Output("rg-describe", "data"),
    Output("rg-describe", "columns"),
    Output("rg-regions", "data"),
    Output("rg-regions", "columns"),
    Input("f-dates", "start_date"),
    Input("f-dates", "end_date"),
    Input("f-types", "value"),
    Input("f-levels", "value"),
    Input("f-regions", "value"),
    Input("f-freq", "value"),
)
def update_selection(start, end, types, levels, regions, freq):
    df = dp.filter_df(dp.load_data(), start, end, types, regions, levels)

    if df.empty:
        return fx.empty_fig(), [], [], [], []

    rts = dp.region_time_series(df, freq=freq)
    n_regions = rts["region"].nunique()
    if n_regions > 15:
        lines = fx.empty_fig(
            f"{n_regions} regions selected — too many to read as lines. "
            "Narrow the selection, or use the group comparison below."
        )
    else:
        lines = px.line(
            rts, x="date", y="price", color="region",
            labels={"price": "Price paid ($)", "date": "", "region": ""},
        )
        lines.update_layout(**fx.layout(hovermode="closest"), height=420)

    desc = dp.describe_table(df).round(3)
    desc_cols = [{"name": c, "id": c} for c in desc.columns]

    rsum = dp.region_summary(df)[
        ["region", "level", "mean_price", "vw_price", "median_price", "std_price",
         "cv_price", "min_price", "max_price", "total_volume", "organic_share"]
    ].round(3)
    rsum.columns = ["Region", "Level", "Mean price", "Price paid", "Median", "Std",
                    "CV", "Min", "Max", "Total volume", "Organic %"]
    rsum_cols = [{"name": c, "id": c} for c in rsum.columns]

    return lines, desc.to_dict("records"), desc_cols, rsum.to_dict("records"), rsum_cols


# ---------------------------------------------------------------------------
# Group comparison
# ---------------------------------------------------------------------------
@callback(
    Output("rg-compare", "data"),
    Output("rg-compare", "columns"),
    Output("rg-group-lines", "figure"),
    Output("rg-group-box", "figure"),
    Input("f-dates", "start_date"),
    Input("f-dates", "end_date"),
    Input("f-types", "value"),
    Input("f-levels", "value"),
    Input("f-freq", "value"),
    Input("rg-group-a", "value"),
    Input("rg-group-b", "value"),
)
def update_groups(start, end, types, levels, freq, group_a, group_b):
    # Groups ignore the region filter on purpose: they are their own selections,
    # and it would be confusing for a group to empty itself when you change the
    # sidebar picker.
    base = dp.filter_df(dp.load_data(), start, end, types, None, levels)
    groups = {"Group A": group_a or [], "Group B": group_b or []}

    table = dp.compare_groups(base, groups)
    if table.empty:
        msg = "Add regions to a group"
        return [], [], fx.empty_fig(msg), fx.empty_fig(msg)

    formatted = table.copy()
    for col in formatted.columns:
        if col == "Statistic":
            continue
        formatted[col] = [
            dp.format_value(stat, val)
            for stat, val in zip(formatted["Statistic"], formatted[col])
        ]
    cols = [{"name": c, "id": c} for c in formatted.columns]

    lines = go.Figure()
    box = go.Figure()
    for name, members in groups.items():
        if not members:
            continue
        sub = base.loc[base["region"].isin(members)]
        if sub.empty:
            continue
        colour = fx.GROUP_COLOURS[name]

        ts = dp.time_series(sub, freq=freq, split_type=False)
        lines.add_trace(
            go.Scatter(x=ts["date"], y=ts["price"], name=name, mode="lines",
                       line=dict(color=colour, width=2))
        )
        box.add_trace(
            go.Box(y=sub["average_price"], name=name, marker_color=colour,
                   boxmean="sd", boxpoints=False)
        )

    lines.update_layout(**fx.layout(), title="Price paid over time",
                        yaxis_title="Price ($)", height=380)
    box.update_layout(**fx.layout(hovermode=None),
                      title="Price distribution (box, median, IQR, ±1 sd)",
                      yaxis_title="Price ($)", height=380, showlegend=False)

    return formatted.to_dict("records"), cols, lines, box
