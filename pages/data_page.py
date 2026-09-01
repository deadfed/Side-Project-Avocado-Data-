"""
Data — the rows behind everything else, plus the caveats worth knowing.
"""

from __future__ import annotations

from dash import Input, Output, State, callback, dash_table, dcc, html

import data_prep as dp
from components import blocks as bk
from components import figures as fx


def layout() -> html.Div:
    return html.Div(
        [
            bk.panel(
                "Filtered rows",
                "The data behind every chart, after the sidebar filters. Sort by "
                "clicking a header; filter by typing in the row beneath it.",
                html.Button("Download CSV", id="dt-download-btn", className="btn",
                            n_clicks=0),
                dcc.Download(id="dt-download"),
                html.P(id="dt-count", className="hint",
                       style={"marginTop": "10px", "marginBottom": "10px"}),
                dash_table.DataTable(
                    id="dt-table", page_size=25, sort_action="native",
                    filter_action="native", **fx.TABLE_STYLE
                ),
            ),

            bk.panel(
                "About this data",
                "",
                dcc.Markdown(
                    """
Weekly retail scan data published by the Hass Avocado Board, covering
**January 2015 to November 2020** across **53 US regions**.

The dashboard uses five columns:

| Column | Meaning |
|---|---|
| `date` | Week beginning |
| `average_price` | Average price of a single avocado that week |
| `total_volume` | Avocados sold |
| `type` | Conventional or organic |
| `region` | Metro market, state, or multi-state region |

`revenue` is derived as price × volume. The source file also carries volume
broken out by PLU size code and by bag size; those columns are excluded here by
design.
                    """
                ),

                bk.subhead("Two things to know before drawing conclusions"),

                bk.callout(
                    html.Strong("Regions overlap. "),
                    "The region column mixes two kinds of place. Los Angeles is a "
                    "metro; West is a multi-state region that contains it. Adding "
                    "volume across both counts the same avocados twice, and the "
                    "aggregates top every ranking by construction. Eleven of the 53 "
                    "are aggregates: California, Great Lakes, Midsouth, Northeast, "
                    "Northern New England, Plains, South Carolina, South Central, "
                    "Southeast, West, and West Tex/New Mexico. The sidebar excludes "
                    "them by default.",
                ),

                bk.callout(
                    html.Strong("Average price is a unit value, not a list price. "),
                    "It is revenue divided by units for that week, so it already "
                    "reflects whatever was on promotion and whatever size mix sold. "
                    "A fall can mean discounting, or it can mean shoppers shifted to "
                    "cheaper fruit. This is also why the dashboard reports a "
                    "volume-weighted price alongside the plain mean: averaging prices "
                    "across regions treats a week in Albany the same as a week in Los "
                    "Angeles. Across the full dataset the two differ by roughly 25 "
                    "cents, which is not a rounding difference.",
                ),

                bk.subhead("Reproducing any number"),
                dcc.Markdown(
                    """
All the pandas logic sits in `data_prep.py` and returns plain DataFrames, so
anything shown here can be checked outside the app:

```python
import data_prep as dp

df = dp.load_data()
dp.summary_stats(df[df.region == "Los Angeles"])
dp.region_summary(df).head()
```
                    """
                ),
            ),
        ]
    )


@callback(
    Output("dt-table", "data"),
    Output("dt-table", "columns"),
    Output("dt-count", "children"),
    Input("f-dates", "start_date"),
    Input("f-dates", "end_date"),
    Input("f-types", "value"),
    Input("f-levels", "value"),
    Input("f-regions", "value"),
)
def update_table(start, end, types, levels, regions):
    df = dp.filter_df(dp.load_data(), start, end, types, regions, levels)

    if df.empty:
        return [], [], "No rows match the current filters. Widen the date range, or "\
                       "tick a type in the sidebar."

    show = df[["date", "region", "level", "type", "average_price", "total_volume",
               "revenue"]].copy()
    show["date"] = show["date"].dt.strftime("%Y-%m-%d")
    show["type"] = show["type"].map(dp.TYPE_LABELS)
    show = show.round(2)
    show.columns = ["Date", "Region", "Level", "Type", "Average price",
                    "Total volume", "Revenue"]

    cols = [{"name": c, "id": c} for c in show.columns]
    note = (
        f"{len(show):,} rows across {df['region'].nunique()} regions. "
        "The table shows the first 5,000; the download gives you all of them."
    )
    # Sending 30,000 rows to the browser makes the page crawl, so the table is
    # capped and the download button covers the full set.
    return show.head(5000).to_dict("records"), cols, note


@callback(
    Output("dt-download", "data"),
    Input("dt-download-btn", "n_clicks"),
    State("f-dates", "start_date"),
    State("f-dates", "end_date"),
    State("f-types", "value"),
    State("f-levels", "value"),
    State("f-regions", "value"),
    prevent_initial_call=True,
)
def download(_, start, end, types, levels, regions):
    df = dp.filter_df(dp.load_data(), start, end, types, regions, levels)
    out = df[["date", "region", "level", "type", "average_price", "total_volume",
              "revenue"]]
    return dcc.send_data_frame(out.to_csv, "avocado_filtered.csv", index=False)
