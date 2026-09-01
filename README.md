# Avocado sales dashboard

An interactive Dash application over Hass Avocado Board weekly retail scan data:
32,433 observations, 53 US regions, January 2015 to November 2020.

pandas does the analysis, Plotly draws the charts, Dash handles the
interactivity. Hosted for free on Render.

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

One gotcha if you crib from older tutorials: `app.run_server()` was removed in
Dash 3.0. This app uses `app.run()`.

---

## Part 1 — Push to GitHub

**1. Create the repository on GitHub first, empty.**

Go to github.com → **New repository**. Give it a name (`avocado-dashboard` is
fine), leave it Public or Private as you prefer, and **do not tick** "Add a
README", ".gitignore" or "Choose a license". An empty repo is what you want —
if GitHub creates files, your first push is rejected as a non-fast-forward and
you have to merge unrelated histories to get out of it.

**2. Turn this folder into a git repository.**

```bash
cd avocado-dashboard
git init
git add .
git commit -m "Avocado sales dashboard"
```

A `.gitignore` is already included, so `.venv/` and `__pycache__/` stay out.

**3. Connect it and push.**

Copy the URL GitHub shows you, then:

```bash
git remote add origin https://github.com/YOUR-USERNAME/avocado-dashboard.git
git branch -M main
git push -u origin main
```

**On authentication.** GitHub stopped accepting account passwords over HTTPS in
2021. When it prompts for a password, it wants a **personal access token**:
GitHub → your avatar → Settings → Developer settings → Personal access tokens →
Tokens (classic) → Generate new token, tick the `repo` scope, and paste the
token as the password. On macOS the keychain will remember it after the first
push.

**4. Check the CSV actually uploaded.** `data/avocado-prices.csv` is 3.4 MB,
well under GitHub's 100 MB limit, so it commits normally. Open the repo in your
browser and confirm you can see it — if the data file is missing, Render will
build fine and then crash on first request.

---

## Part 2 — Deploy on Render

**1. Sign up at render.com and choose "Continue with GitHub."** Signing in this
way is what lets Render list your repositories. If you sign up with email you
will have to connect GitHub separately afterwards.

**2. New → Web Service**, then pick your repository. If it doesn't appear, click
"Configure account" and grant Render access to it.

**3. Fill in the settings:**

| Field | Value |
|---|---|
| Name | anything; it becomes your URL |
| Language / Runtime | Python 3 |
| Branch | `main` |
| Build command | `pip install -r requirements.txt` |
| Start command | `gunicorn app:server --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120` |
| Instance type | **Free** |

**4. Add one environment variable** under Advanced: `PYTHON_VERSION` = `3.12.7`.
Without it Render picks its own default, which may not match what the pinned
package versions expect.

**5. Click Create Web Service** and watch the log. The build takes two or three
minutes. When you see `Booting worker with pid`, open the `.onrender.com` URL at
the top of the page.

### Skipping the form

The repo includes `render.yaml`, so you can instead choose **New → Blueprint**,
point it at the repo, and click Apply. Render reads every setting above from
that file.

---

## Part 3 — The three things that actually go wrong

**`gunicorn app:app` fails.** It has to be `app:server`. Dash wraps a Flask
application, and gunicorn needs the Flask object, which `app.py` exposes as
`server = app.server`. Pointing gunicorn at the Dash object gives you a
`TypeError` about the object not being callable.

**No open ports detected.** Render assigns a port through the `PORT` environment
variable and kills the deploy if nothing is listening on it after about 90
seconds. Gunicorn defaults to 8000, so without `--bind 0.0.0.0:$PORT` the deploy
fails with a message that reads like a crash even though the app started fine.

**The first visit takes 30 seconds.** Free instances sleep after 15 minutes of
inactivity and cold-start on the next request. That's the plan, not your code.
Upgrading to a paid instance removes it; nothing in the app can.

---

## Part 4 — Updating the live site

```bash
git add .
git commit -m "Describe what changed"
git push
```

Render watches `main` and redeploys automatically. The Events tab shows progress,
and the previous version keeps serving until the new one is healthy.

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
├── Procfile
└── action_plan.md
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
