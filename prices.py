"""
Prices — how prices have moved, and how organic differs from conventional.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dcc, html

import data_prep as dp
from components import blocks as bk
from components import figures as fx

MONTH_ORDER = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
               "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def layout() -> html.Div:
    return html.Div(
        [
            bk.panel(
                "Price and volume over time",
                "Lines are volume-weighted prices, one per type. The shaded area "
                "behind them is total volume on the right-hand axis.",
                dcc.Graph(id="pr-timeseries", config=fx.GRAPH_CONFIG),
            ),

            bk.panel(
                "The organic premium",
                "Organic price minus conventional price, matched on the same region "
                "and the same week, then averaged. The band is ±1 standard deviation "
                "across regions.",
                dcc.Graph(id="pr-premium", config=fx.GRAPH_CONFIG),
                bk.callout(
                    html.Strong("Why matched rather than averaged. "),
                    "Taking the two overall averages and subtracting would confound "
                    "the premium with the fact that organic sells in a different mix "
                    "of regions from conventional. Matching on region and week removes "
                    "that.",
                ),
            ),

            html.Div(
                className="two-col",
                children=[
                    bk.panel(
                        "Seasonal pattern",
                        "Average price by calendar month, pooled across all years.",
                        dcc.Graph(id="pr-season", config=fx.GRAPH_CONFIG),
                    ),
                    bk.panel(
                        "Year by year",
                        "One line per year, so the seasonal shape separates from the "
                        "level shift between years.",
                        dcc.Graph(id="pr-yoy", config=fx.GRAPH_CONFIG),
                    ),
                ],
            ),

            bk.panel(
                "Spread between regions",
                "The range covers the cheapest and dearest region in each period; "
                "the line is the cross-region mean. A widening band means regions "
                "are diverging, not that prices are rising.",
                dcc.Graph(id="pr-spread", config=fx.GRAPH_CONFIG),
            ),
        ]
    )


@callback(
    Output("pr-timeseries", "figure"),
    Output("pr-premium", "figure"),
    Output("pr-season", "figure"),
    Output("pr-yoy", "figure"),
    Output("pr-spread", "figure"),
    Input("f-dates", "start_date"),
    Input("f-dates", "end_date"),
    Input("f-types", "value"),
    Input("f-levels", "value"),
    Input("f-regions", "value"),
    Input("f-freq", "value"),
)
def update_prices(start, end, types, levels, regions, freq):
    df = dp.filter_df(dp.load_data(), start, end, types, regions, levels)

    if df.empty:
        return (fx.empty_fig(),) * 5

    # --- Price lines with volume behind ---
    ts = dp.time_series(df, freq=freq, split_type=True)
    fig = go.Figure()

    totals = ts.groupby("date", as_index=False)["total_volume"].sum()
    fig.add_trace(
        go.Scatter(
            x=totals["date"], y=totals["total_volume"], name="Total volume",
            fill="tozeroy", yaxis="y2", mode="none",
            fillcolor="rgba(79,121,66,0.13)", hoverinfo="skip",
        )
    )
    for t in sorted(ts["type"].unique()):
        sub = ts.loc[ts["type"] == t]
        fig.add_trace(
            go.Scatter(
                x=sub["date"], y=sub["price"], name=dp.TYPE_LABELS.get(t, t),
                mode="lines", line=dict(color=fx.TYPE_COLOURS.get(t, fx.MUTED), width=2),
            )
        )
    fig.update_layout(
        **fx.layout(),
        yaxis=dict(title="Price ($)"),
        yaxis2=dict(title="Volume (units)", overlaying="y", side="right",
                    showgrid=False, rangemode="tozero"),
        height=430,
    )

    # --- Organic premium ---
    prem = dp.organic_premium(df, freq=freq)
    if prem.empty:
        prem_fig = fx.empty_fig("Tick both types in the sidebar to see the premium")
    else:
        prem_fig = go.Figure()
        prem_fig.add_trace(
            go.Scatter(
                x=pd.concat([prem["date"], prem["date"][::-1]]),
                y=pd.concat([prem["mean"] + prem["std"], (prem["mean"] - prem["std"])[::-1]]),
                fill="toself", fillcolor="rgba(181,101,29,0.15)", line=dict(width=0),
                hoverinfo="skip", name="±1 sd",
            )
        )
        prem_fig.add_trace(
            go.Scatter(
                x=prem["date"], y=prem["mean"], mode="lines",
                line=dict(color=fx.ORANGE, width=2), name="Mean premium",
            )
        )
        prem_fig.update_layout(
            **fx.layout(), yaxis_title="Organic − conventional ($)", height=380
        )

    # --- Seasonality ---
    seas = dp.seasonality(df)
    season_fig = px.line(
        seas, x="month_name", y="price", color="label", markers=True,
        color_discrete_map={dp.TYPE_LABELS[k]: v for k, v in fx.TYPE_COLOURS.items()},
        category_orders={"month_name": MONTH_ORDER},
        labels={"price": "Mean price ($)", "month_name": "", "label": ""},
    )
    season_fig.update_layout(**fx.layout(), height=360)

    # --- Year on year ---
    yoy = (
        df.groupby(["year", "month"])
        .agg(revenue=("revenue", "sum"), volume=("total_volume", "sum"))
        .reset_index()
    )
    yoy["price"] = yoy["revenue"] / yoy["volume"]
    yoy["month_name"] = pd.to_datetime(yoy["month"], format="%m").dt.strftime("%b")
    yoy["year"] = yoy["year"].astype(str)
    yoy_fig = px.line(
        yoy, x="month_name", y="price", color="year", markers=True,
        category_orders={"month_name": MONTH_ORDER},
        color_discrete_sequence=px.colors.sequential.Viridis,
        labels={"price": "Price paid ($)", "month_name": "", "year": ""},
    )
    yoy_fig.update_layout(**fx.layout(), height=360)

    # --- Cross-region spread ---
    # Collapse to one price per region per period FIRST. Taking min and max
    # straight off the raw rows would spread across weeks within the period and
    # across types too, which is not what the caption promises.
    per_region = dp.region_time_series(df, freq=freq)
    spread = (
        per_region.groupby("date")["price"]
        .agg(["mean", "min", "max", "count"])
        .reset_index()
    )
    spread = spread.loc[spread["count"] > 1]
    spread_fig = go.Figure()
    if spread.empty:
        spread_fig = fx.empty_fig("Select more than one region to see a spread")
    else:
        spread_fig.add_trace(
            go.Scatter(
                x=pd.concat([spread["date"], spread["date"][::-1]]),
                y=pd.concat([spread["max"], spread["min"][::-1]]),
                fill="toself", fillcolor="rgba(79,121,66,0.12)", line=dict(width=0),
                hoverinfo="skip", name="Cheapest to dearest region",
            )
        )
        spread_fig.add_trace(
            go.Scatter(
                x=spread["date"], y=spread["mean"], mode="lines",
                line=dict(color=fx.GREEN, width=2), name="Mean across regions",
            )
        )
        spread_fig.update_layout(**fx.layout(), yaxis_title="Price ($)", height=380)

    return fig, prem_fig, season_fig, yoy_fig, spread_fig
