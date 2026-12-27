# Avocado sales dashboard

**Live: [avocado-dashboard-fsqu.onrender.com](https://avocado-dashboard-fsqu.onrender.com/)** (the free instance sleeps, so the first load can take about 30 seconds)

An interactive Dash application over Hass Avocado Board weekly retail scan data:
32,433 observations, 53 US regions, January 2015 to November 2020.

pandas does the analysis, Plotly draws the charts, Dash handles the
interactivity. Hosted on Render's free plan.

---

## What it shows

**Markets** — biggest regions by volume, revenue, price or organic share, with
a slider for how many to show. Conventional against organic on share of volume
and price actually paid. Region size plotted against price, so you can see
whether the big markets are the cheap ones.

**Prices** — price over time by type with volume behind it, the organic premium
matched region-by-region and week-by-week, the seasonal pattern by calendar
month, year-on-year paths, and the spread between the cheapest and dearest
region.

**Regions** — a US map where clicking a marker adds or removes a region and a
lasso takes several at once. Price lines per selected region, full descriptive
statistics, and an A/B group builder that compares two sets of regions across 25
statistics, a price series and distribution boxes.

**Data** — the filtered rows, sortable and filterable, with a CSV download and
notes on the dataset's two traps.

The sidebar filters — dates, type, region level, regions, time grain — apply to
every section.

---

## Running it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:8050.

With `uv`:

```bash
uv venv
uv pip install -r requirements.txt
uv run python app.py
```

Note that `app.run_server()` was removed in Dash 3.0. This app uses `app.run()`.

---

## Deployment

The app runs on Render's free plan. `render.yaml` holds every setting, so a new
deployment is New → Blueprint, pick this repository, Apply. Render redeploys on
each push to `main`.

Two details matter if you set it up by hand. Gunicorn has to be pointed at
`app:server`, the Flask object that Dash wraps, not at the Dash app itself. And
it has to bind to the `$PORT` that Render assigns, or the deploy is killed for
having no open port.

Free instances sleep after 15 minutes without traffic, so the first visit after
a quiet spell takes about 30 seconds to load.

---

## Project structure

```
avocado-dashboard/
├── app.py                  # shell layout, tab wiring, gunicorn entry point
├── data_prep.py            # every pandas operation
├── geo.py                  # coordinates, metro vs aggregate classification
├── components/
│   ├── sidebar.py          # global filters
│   ├── figures.py          # shared Plotly theme, empty-state figure
│   └── blocks.py           # stat, panel, callout
├── pages/
│   ├── markets.py          # each page owns its own callbacks
│   ├── prices.py
│   ├── regions.py
│   └── data_page.py
├── assets/
│   ├── style.css           # Dash serves /assets automatically
│   └── topojson/           # vendored US map geometry
├── data/avocado-prices.csv
├── requirements.txt
├── render.yaml
└── Procfile
```

Pages use Dash's module-level `@callback` decorator, so importing a page module
is enough to register its callbacks. There is no central registry to keep in
sync, and a change to one page cannot break another.

The four sections live inside `dcc.Tabs` rather than Dash's multi-page router.
Tabs keep every component mounted, so switching sections preserves your filters
and your map selection instead of resetting them.

`data_prep.py` imports cleanly on its own, so any number the dashboard shows can
be reproduced in a notebook:

```python
import data_prep as dp

df = dp.load_data()
dp.summary_stats(df[df.region == "Los Angeles"])
dp.region_summary(df).head()
```

---

## Data notes

**Five columns.** The dashboard uses `date`, `average_price`, `total_volume`,
`type` and `region` (renamed from `geography` in the source file). `revenue` is
derived as price × volume. The source also carries volume split by PLU size code
and by bag size; those are excluded at load time by design. To bring them back,
widen `KEEP_COLUMNS` in `data_prep.py`.

**There is no Total U.S. row** in this file — that appears in the shorter
2015–2018 Kaggle export, not this one. The equivalent hazard here is that eleven
of the 53 regions are aggregates rather than metros:

> California, Great Lakes, Midsouth, Northeast, Northern New England, Plains,
> South Carolina, South Central, Southeast, West, West Tex/New Mexico

`West` contains Los Angeles, `Northeast` contains New York. Include both levels
and you count the same avocados twice, and the aggregates top every ranking by
construction. The sidebar excludes them by default; the classification lives in
`geo.AGGREGATE_REGIONS`.

**`average_price` is a unit value, not a list price.** It is revenue over units,
so it already reflects promotions and the size mix that sold. A fall can mean
discounting or a shift to cheaper fruit. This is why the dashboard reports a
volume-weighted price alongside the plain mean — averaging prices across regions
treats a week in Albany like a week in Los Angeles. On the full dataset the two
differ by around 25 cents.

**The elasticity figure is descriptive.** It is the median within-region OLS
slope of log volume on log price. Price and volume are jointly determined by
supply and demand, so it is co-movement, not the effect of changing a price.
