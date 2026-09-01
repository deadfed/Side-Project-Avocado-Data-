"""
Markets — where is the volume, and what sells?

Answers the first half of the brief: biggest markets, best-selling type, and
the price levels that go with them.
"""

from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go
from dash import Input, Output, callback, dash_table, dcc, html

import data_prep as dp
from components import blocks as bk
from components import figures as fx

RANK_LABELS = {
    "total_volume": "Total volume (units)",
    "revenue": "Total revenue ($)",
    "vw_price": "Volume-weighted price ($)",
    "mean_price": "Mean price ($)",
    "organic_share": "Organic share of volume (%)",
    "cv_price": "Price volatility (CV)",
}


def layout() -> html.Div:
    return html.Div(
        [
            html.Div(id="mk-stats", className="kpi-row"),

            bk.panel(
                "Biggest markets",
                "Ranked on whichever measure you pick. Volume and revenue give "
                "different orders, because the pricier regions are not the largest.",
                html.Div(
                    style={"display": "flex", "gap": "24px", "flexWrap": "wrap",
                           "alignItems": "flex-start", "marginBottom": "6px"},
                    children=[
                        html.Div(
                            style={"flex": "2 1 320px"},
                            children=[
                                html.Label("Rank by", className="control-label"),
                                dcc.RadioItems(
                                    id="mk-metric",
                                    options=[{"label": f" {v}", "value": k}
                                             for k, v in RANK_LABELS.items()],
                                    value="total_volume",
                                    labelStyle={"marginRight": "18px"},
                                    inline=True,
                                ),
                            ],
                        ),
                        html.Div(
                            style={"flex": "1 1 220px"},
                            children=[
                                html.Label("How many regions", className="control-label"),
                                dcc.Slider(
                                    id="mk-topn", min=5, max=53, step=1, value=15,
                                    marks={5: "5", 15: "15", 30: "30", 53: "All"},
                                    tooltip={"placement": "bottom", "always_visible": False},
                                ),
                            ],
                        ),
                    ],
                ),
                dcc.Graph(id="mk-ranking", config=fx.GRAPH_CONFIG),
            ),

            html.Div(
                className="two-col",
                children=[
                    bk.panel(
                        "Conventional against organic",
                        "Share of units sold, and what each type actually sold for.",
                        dcc.Graph(id="mk-typesplit", config=fx.GRAPH_CONFIG),
                    ),
                    bk.panel(
                        "Price against size",
                        "Each point is a region. Larger markets sit to the right; "
                        "whether they are also cheaper is the question.",
                        dcc.Graph(id="mk-scatter", config=fx.GRAPH_CONFIG),
                    ),
                ],
            ),

            bk.panel(
                "Region detail",
                "The numbers behind the chart. Sortable.",
                dash_table.DataTable(
                    id="mk-table", sort_action="native", page_size=15, **fx.TABLE_STYLE
                ),
            ),
        ]
    )


@callback(
    Output("mk-stats", "children"),
    Output("mk-typesplit", "figure"),
    Output("mk-scatter", "figure"),
    Output("mk-table", "data"),
    Output("mk-table", "columns"),
    Input("f-dates", "start_date"),
    Input("f-dates", "end_date"),
    Input("f-types", "value"),
    Input("f-levels", "value"),
    Input("f-regions", "value"),
)
def update_markets(start, end, types, levels, regions):
    df = dp.filter_df(dp.load_data(), start, end, types, regions, levels)

    if df.empty:
        return [bk.stat("No data", "–")], fx.empty_fig(), fx.empty_fig(), [], []

    stats = dp.summary_stats(df)
    cards = [
        bk.stat("Total volume", dp.format_value("Total volume", stats["Total volume"]), "units"),
        bk.stat("Total revenue", dp.format_value("Total revenue", stats["Total revenue"])),
        bk.stat("Avg price paid",
                dp.format_value("Volume-weighted price", stats["Volume-weighted price"]),
                "revenue ÷ units"),
        bk.stat("Regions in view", dp.format_value("Regions", stats["Regions"])),
        bk.stat("Organic share",
                dp.format_value("Organic share of volume %", stats["Organic share of volume %"]),
                "of units"),
        bk.stat("Period", stats["Date range"]),
    ]

    # --- Type split: share of volume, and price for each ---
    tsum = dp.type_summary(df)
    split = go.Figure()
    split.add_trace(
        go.Bar(
            x=tsum["label"], y=tsum["volume_share"],
            marker_color=[fx.TYPE_COLOURS[t] for t in tsum["type"]],
            text=[f"{v:.1f}%" for v in tsum["volume_share"]],
            textposition="outside", name="Share of volume",
        )
    )
    split.add_trace(
        go.Scatter(
            x=tsum["label"], y=tsum["vw_price"], yaxis="y2", mode="markers+text",
            marker=dict(size=14, color=fx.INK, symbol="diamond"),
            text=[f"${v:.2f}" for v in tsum["vw_price"]],
            textposition="middle right", name="Price paid",
        )
    )
    split.update_layout(
        **fx.layout(hovermode=None),
        yaxis=dict(title="Share of volume (%)", range=[0, 110]),
        yaxis2=dict(title="Price ($)", overlaying="y", side="right", showgrid=False,
                    rangemode="tozero"),
        height=360,
    )

    # --- Size against price ---
    rsum = dp.region_summary(df)
    scatter = px.scatter(
        rsum, x="total_volume", y="vw_price", color="level", size="revenue",
        hover_name="region", log_x=True, size_max=30,
        color_discrete_map=fx.LEVEL_COLOURS,
        labels={"total_volume": "Total volume (log scale)",
                "vw_price": "Volume-weighted price ($)", "level": ""},
    )
    scatter.update_layout(**fx.layout(hovermode="closest"), height=360)

    # --- Table ---
    table = rsum[["region", "level", "total_volume", "revenue", "vw_price",
                  "mean_price", "median_price", "cv_price", "organic_share",
                  "observations"]].copy()
    table.columns = ["Region", "Level", "Total volume", "Revenue", "Price paid",
                     "Mean price", "Median price", "Price CV", "Organic %", "N"]
    table = table.round(3)
    cols = [{"name": c, "id": c} for c in table.columns]

    return cards, split, scatter, table.to_dict("records"), cols


@callback(
    Output("mk-ranking", "figure"),
    Input("f-dates", "start_date"),
    Input("f-dates", "end_date"),
    Input("f-types", "value"),
    Input("f-levels", "value"),
    Input("f-regions", "value"),
    Input("mk-metric", "value"),
    Input("mk-topn", "value"),
)
def update_ranking(start, end, types, levels, regions, metric, top_n):
    df = dp.filter_df(dp.load_data(), start, end, types, regions, levels)
    rsum = dp.region_summary(df)

    if rsum.empty:
        return fx.empty_fig()

    # Largest first conceptually, but plotly draws the y axis bottom-up, so the
    # frame is sorted ascending to put the biggest bar at the top.
    ranked = rsum.nlargest(int(top_n), metric).sort_values(metric, ascending=True)

    fig = px.bar(
        ranked, x=metric, y="region", orientation="h", color="level",
        color_discrete_map=fx.LEVEL_COLOURS,
        labels={metric: RANK_LABELS[metric], "region": "", "level": ""},
        hover_data={"total_volume": ":,.0f", "vw_price": ":$.2f"},
    )
    fig.update_layout(
        **fx.layout(hovermode="closest"),
        height=max(340, 22 * len(ranked)),
    )
    return fig
