"""
Data loading, filtering and descriptive statistics.

Scope note
----------
The source CSV carries thirteen columns, but this dashboard uses only the five
agreed in the action plan:

    date, average_price, total_volume, type, region

The PLU size columns (4046 / 4225 / 4770) and the bag columns are dropped at
load time. If you later want them back, widen KEEP_COLUMNS and the rest of this
module will carry them through untouched.

`geography` is renamed to `region` on load, so the column name matches the
language used in the brief and in the interface.

Everything here returns plain DataFrames or dicts, so it can be imported into a
notebook and checked independently of Dash:

    import data_prep as dp
    df = dp.load_data()
    dp.summary_stats(df[df.region == "Los Angeles"])
"""

from __future__ import annotations

import functools
import os

import numpy as np
import pandas as pd

import geo

DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "avocado-prices.csv")

KEEP_COLUMNS = ["date", "average_price", "total_volume", "type", "geography"]

TYPE_LABELS = {"conventional": "Conventional", "organic": "Organic"}


@functools.lru_cache(maxsize=1)
def load_data() -> pd.DataFrame:
    """Read the CSV once and cache the parsed frame.

    Dates in the raw file are day-first (04/01/2015 is 4 January), so the format
    is stated explicitly rather than left to pandas to infer. Inferring would
    silently read the first twelve days of each month as months.
    """
    df = pd.read_csv(DATA_PATH, usecols=KEEP_COLUMNS)

    df = (
        df.rename(columns={"geography": "region"})
        .assign(date=lambda d: pd.to_datetime(d["date"], format="%d/%m/%Y"))
        .assign(
            year=lambda d: d["date"].dt.year,
            month=lambda d: d["date"].dt.month,
            # revenue is derived, not a sixth source column: average_price is a
            # unit value, so price x units recovers the week's takings and lets
            # us weight prices by how much actually sold.
            revenue=lambda d: d["average_price"] * d["total_volume"],
            level=lambda d: d["region"].map(geo.level_of),
            lat=lambda d: d["region"].map(lambda g: geo.COORDS.get(g, (np.nan, np.nan))[0]),
            lon=lambda d: d["region"].map(lambda g: geo.COORDS.get(g, (np.nan, np.nan))[1]),
        )
        .sort_values(["region", "type", "date"])
        .reset_index(drop=True)
    )
    return df


def all_regions() -> list[str]:
    return sorted(load_data()["region"].unique())


def metro_regions() -> list[str]:
    df = load_data()
    return sorted(df.loc[df["level"] == "Metro market", "region"].unique())


def date_bounds() -> tuple[pd.Timestamp, pd.Timestamp]:
    df = load_data()
    return df["date"].min(), df["date"].max()


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------
def filter_df(
    df: pd.DataFrame,
    start=None,
    end=None,
    types: list[str] | None = None,
    regions: list[str] | None = None,
    levels: list[str] | None = None,
) -> pd.DataFrame:
    """Apply the dashboard's global filters.

    Two different empty-value conventions, deliberately:

    - `types` and `levels` come from checklists. An empty list means the user
      unticked everything, so it returns no rows. `None` means "not filtering".
    - `regions` comes from the region picker, where an empty selection reads
      naturally as "all regions" rather than "none".
    """
    mask = pd.Series(True, index=df.index)

    if start is not None:
        mask &= df["date"] >= pd.Timestamp(start)
    if end is not None:
        mask &= df["date"] <= pd.Timestamp(end)
    if types is not None:
        mask &= df["type"].isin(types)
    if levels is not None:
        mask &= df["level"].isin(levels)
    if regions:
        mask &= df["region"].isin(regions)

    return df.loc[mask]


# ---------------------------------------------------------------------------
# Statistics
# ---------------------------------------------------------------------------
def volume_weighted_price(df: pd.DataFrame) -> float:
    """Revenue divided by units.

    A plain mean of `average_price` treats a week in Albany the same as a week
    in Los Angeles. Weighting by volume answers "what did the average avocado
    actually sell for", which is usually the question being asked.
    """
    vol = df["total_volume"].sum()
    return float(df["revenue"].sum() / vol) if vol > 0 else np.nan


def price_elasticity(df: pd.DataFrame) -> float:
    """Median within-region OLS slope of log(volume) on log(price).

    Roughly, how many percent volume moves for a one percent move in price.
    Negative is the expected direction.

    The slope is fitted separately within each (region, type) pair and the
    median taken. Pooling every row instead would mostly measure the fact that
    big regions sell more AND price differently from small ones, which is a
    cross-sectional artefact rather than a demand response.

    Descriptive co-movement, not a causal estimate: price and volume are jointly
    determined by supply and demand.
    """
    sub = df.loc[(df["average_price"] > 0) & (df["total_volume"] > 0)]
    if sub.empty:
        return np.nan

    slopes = []
    for _, grp in sub.groupby(["region", "type"], observed=True):
        if len(grp) < 20:
            continue
        x = np.log(grp["average_price"].to_numpy())
        y = np.log(grp["total_volume"].to_numpy())
        if x.std() == 0:
            continue
        slope, _ = np.polyfit(x, y, 1)
        slopes.append(slope)

    return float(np.median(slopes)) if slopes else np.nan


def summary_stats(df: pd.DataFrame) -> dict:
    """Headline numbers for a set of rows, as a flat dict."""
    if df.empty:
        return {}

    price = df["average_price"]
    vol = df["total_volume"]

    yearly = df.groupby("year")["average_price"].mean()
    if len(yearly) >= 2:
        first, last = yearly.iloc[0], yearly.iloc[-1]
        span = yearly.index[-1] - yearly.index[0]
        total_change = (last / first - 1) * 100
        cagr = ((last / first) ** (1 / span) - 1) * 100 if span > 0 else np.nan
    else:
        total_change, cagr = np.nan, np.nan

    organic_share = (
        df.loc[df["type"] == "organic", "total_volume"].sum() / vol.sum() * 100
        if vol.sum() > 0
        else np.nan
    )

    return {
        "Observations": int(len(df)),
        "Regions": int(df["region"].nunique()),
        "Weeks covered": int(df["date"].nunique()),
        "Date range": f"{df['date'].min():%b %Y} – {df['date'].max():%b %Y}",
        "Mean price": price.mean(),
        "Volume-weighted price": volume_weighted_price(df),
        "Median price": price.median(),
        "Std dev (price)": price.std(),
        "CV (price)": price.std() / price.mean() if price.mean() else np.nan,
        "Min price": price.min(),
        "Q1 price": price.quantile(0.25),
        "Q3 price": price.quantile(0.75),
        "IQR (price)": price.quantile(0.75) - price.quantile(0.25),
        "Max price": price.max(),
        "Skew (price)": price.skew(),
        "Kurtosis (price)": price.kurtosis(),
        "Total volume": vol.sum(),
        "Mean weekly volume": vol.mean(),
        "Median weekly volume": vol.median(),
        "CV (volume)": vol.std() / vol.mean() if vol.mean() else np.nan,
        "Total revenue": df["revenue"].sum(),
        "Organic share of volume %": organic_share,
        "Price change over period %": total_change,
        "Price CAGR %": cagr,
        "Log-log price/volume slope": price_elasticity(df),
    }


NUMERIC_FOR_DESCRIBE = ["average_price", "total_volume", "revenue"]

FRIENDLY_NAMES = {
    "average_price": "Average price ($)",
    "total_volume": "Total volume (units)",
    "revenue": "Revenue ($)",
}


def describe_table(df: pd.DataFrame) -> pd.DataFrame:
    """`.describe()` plus CV, skew, kurtosis and sum, one row per variable."""
    if df.empty:
        return pd.DataFrame()

    sub = df[NUMERIC_FOR_DESCRIBE]
    desc = sub.describe(percentiles=[0.05, 0.25, 0.5, 0.75, 0.95]).T

    desc["cv"] = desc["std"] / desc["mean"]
    desc["skew"] = sub.skew()
    desc["kurtosis"] = sub.kurtosis()
    desc["sum"] = sub.sum()

    desc = desc.rename(
        columns={
            "count": "N", "mean": "Mean", "std": "Std", "min": "Min",
            "5%": "P5", "25%": "Q1", "50%": "Median", "75%": "Q3",
            "95%": "P95", "max": "Max", "cv": "CV", "skew": "Skew",
            "kurtosis": "Kurtosis", "sum": "Sum",
        }
    )
    desc.index = desc.index.map(FRIENDLY_NAMES)
    desc = desc.reset_index().rename(columns={"index": "Variable"})

    order = ["Variable", "N", "Mean", "Std", "CV", "Min", "P5", "Q1",
             "Median", "Q3", "P95", "Max", "Skew", "Kurtosis", "Sum"]
    return desc[order]


def region_summary(df: pd.DataFrame) -> pd.DataFrame:
    """One row per region. This is the table behind the map and the rankings."""
    if df.empty:
        return pd.DataFrame()

    out = (
        df.groupby("region")
        .agg(
            mean_price=("average_price", "mean"),
            median_price=("average_price", "median"),
            std_price=("average_price", "std"),
            min_price=("average_price", "min"),
            max_price=("average_price", "max"),
            total_volume=("total_volume", "sum"),
            mean_weekly_volume=("total_volume", "mean"),
            revenue=("revenue", "sum"),
            observations=("average_price", "size"),
        )
        .reset_index()
    )

    vw = (
        df.groupby("region")
        .apply(volume_weighted_price, include_groups=False)
        .rename("vw_price")
        .reset_index()
    )
    out = out.merge(vw, on="region", how="left")

    organic = (
        df.loc[df["type"] == "organic"].groupby("region")["total_volume"].sum()
        .rename("organic_volume")
        .reset_index()
    )
    out = out.merge(organic, on="region", how="left")
    out["organic_volume"] = out["organic_volume"].fillna(0)
    out["organic_share"] = out["organic_volume"] / out["total_volume"] * 100

    out["cv_price"] = out["std_price"] / out["mean_price"]
    out["level"] = out["region"].map(geo.level_of)
    out["lat"] = out["region"].map(lambda g: geo.COORDS.get(g, (np.nan, np.nan))[0])
    out["lon"] = out["region"].map(lambda g: geo.COORDS.get(g, (np.nan, np.nan))[1])

    return out.sort_values("total_volume", ascending=False).reset_index(drop=True)


def type_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Conventional versus organic, side by side."""
    if df.empty:
        return pd.DataFrame()

    out = (
        df.groupby("type")
        .agg(
            volume=("total_volume", "sum"),
            revenue=("revenue", "sum"),
            mean_price=("average_price", "mean"),
            observations=("average_price", "size"),
        )
        .reset_index()
    )
    out["vw_price"] = out["revenue"] / out["volume"]
    out["volume_share"] = out["volume"] / out["volume"].sum() * 100
    out["label"] = out["type"].map(TYPE_LABELS)
    return out


def time_series(df: pd.DataFrame, freq: str = "ME", split_type: bool = True) -> pd.DataFrame:
    """Aggregate to a time series. Price is volume-weighted, volume summed."""
    if df.empty:
        return pd.DataFrame()

    keys = [pd.Grouper(key="date", freq=freq)]
    if split_type:
        keys.append("type")

    out = (
        df.groupby(keys)
        .agg(revenue=("revenue", "sum"), total_volume=("total_volume", "sum"))
        .reset_index()
    )
    out["price"] = np.where(
        out["total_volume"] > 0, out["revenue"] / out["total_volume"], np.nan
    )
    return out


def region_time_series(df: pd.DataFrame, freq: str = "ME") -> pd.DataFrame:
    """Volume-weighted price per region per period, for multi-line charts."""
    if df.empty:
        return pd.DataFrame()

    out = (
        df.groupby([pd.Grouper(key="date", freq=freq), "region"])
        .agg(revenue=("revenue", "sum"), total_volume=("total_volume", "sum"))
        .reset_index()
    )
    out["price"] = np.where(
        out["total_volume"] > 0, out["revenue"] / out["total_volume"], np.nan
    )
    return out


def seasonality(df: pd.DataFrame) -> pd.DataFrame:
    """Average price and mean weekly volume by calendar month, pooled over years."""
    if df.empty:
        return pd.DataFrame()

    out = (
        df.groupby(["month", "type"])
        .agg(price=("average_price", "mean"), volume=("total_volume", "mean"))
        .reset_index()
    )
    out["month_name"] = pd.to_datetime(out["month"], format="%m").dt.strftime("%b")
    out["label"] = out["type"].map(TYPE_LABELS)
    return out.sort_values("month")


def organic_premium(df: pd.DataFrame, freq: str = "ME") -> pd.DataFrame:
    """Organic price minus conventional price, matched on region and week.

    Matching matters. Taking the two overall averages instead would confound the
    premium with the fact that organic sells in a different mix of regions.
    """
    if df.empty:
        return pd.DataFrame()

    wide = df.pivot_table(
        index=["date", "region"], columns="type", values="average_price",
        aggfunc="mean", observed=True,
    ).reset_index()

    if not {"organic", "conventional"}.issubset(wide.columns):
        return pd.DataFrame()

    wide = wide.dropna(subset=["organic", "conventional"])
    wide["premium"] = wide["organic"] - wide["conventional"]

    return (
        wide.groupby(pd.Grouper(key="date", freq=freq))["premium"]
        .agg(["mean", "std"])
        .reset_index()
        .dropna(subset=["mean"])
    )


def compare_groups(df: pd.DataFrame, groups: dict[str, list[str]]) -> pd.DataFrame:
    """Side-by-side summary_stats for named groups of regions."""
    frames = {}
    for name, regions in groups.items():
        if not regions:
            continue
        sub = df.loc[df["region"].isin(regions)]
        if sub.empty:
            continue
        frames[name] = summary_stats(sub)

    if not frames:
        return pd.DataFrame()

    out = pd.DataFrame(frames)
    out.index.name = "Statistic"
    return out.reset_index()


def format_value(key: str, value) -> str:
    """Human-readable formatting, driven by what the key is called."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return "–"
    if isinstance(value, str):
        return value

    k = key.lower()

    # Order matters: several keys contain more than one of these words.
    # "Organic share of volume %" is a percentage, not a volume; the elasticity
    # slope mentions both price and volume but is neither.
    if "%" in key or "share" in k:
        return f"{value:,.1f}%"
    if "slope" in k:
        return f"{value:,.2f}"
    if "cv" in k or "skew" in k or "kurtosis" in k:
        return f"{value:,.3f}"
    if "price" in k:
        return f"${value:,.2f}"
    if "volume" in k or "revenue" in k:
        return f"{value:,.0f}"
    if isinstance(value, (int, np.integer)):
        return f"{value:,}"
    return f"{value:,.3f}"
