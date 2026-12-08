"""Price data loading: FRED jet fuel + yfinance proxies, with CSV and synthetic fallbacks.

All loaders return a DataFrame indexed by date with columns in NATIVE units:
    jet          $/gal   (U.S. Gulf Coast kerosene-type jet fuel spot, FRED DJFUELUSGULF)
    brent        $/bbl   (ICE Brent front month, BZ=F)
    wti          $/bbl   (NYMEX WTI front month, CL=F)
    heating_oil  $/gal   (NYMEX ULSD / heating oil front month, HO=F)

Use `to_per_gallon` to convert everything to $/gal before mixing series.
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
import pandas as pd

GAL_PER_BBL = 42.0
SAMPLE_CSV = Path(__file__).parent / "data" / "sample_prices.csv"

COLUMNS = ["jet", "brent", "wti", "heating_oil"]
LABELS = {"jet": "Jet fuel (USGC)", "brent": "Brent", "wti": "WTI", "heating_oil": "Heating oil (ULSD)"}
NATIVE_UNITS = {"jet": "$/gal", "brent": "$/bbl", "wti": "$/bbl", "heating_oil": "$/gal"}
YF_TICKERS = {"brent": "BZ=F", "wti": "CL=F", "heating_oil": "HO=F"}
FRED_JET = "DJFUELUSGULF"
# Exchange contract sizes, in gallons (1,000 bbl for crude, 42,000 gal for HO).
CONTRACT_GAL = {"brent": 42_000.0, "wti": 42_000.0, "heating_oil": 42_000.0, "jet": 42_000.0}

# Stress / highlight windows used across the app.
EPISODES = {
    "2008 GFC crash": ("2008-07-03", "2008-12-24"),
    "2020 COVID crash": ("2020-01-06", "2020-04-21"),
    "2022 jet spike": ("2022-02-01", "2022-04-29"),
}


def per_gallon_factor(col: str) -> float:
    """Multiplier that converts a column's native unit to $/gal."""
    return 1.0 / GAL_PER_BBL if NATIVE_UNITS[col] == "$/bbl" else 1.0


def to_per_gallon(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if col in NATIVE_UNITS:
            out[col] = out[col] * per_gallon_factor(col)
    return out


# --------------------------------------------------------------------------- live
def fetch_fred(series_id: str, timeout: float = 20.0) -> pd.Series:
    import urllib.request

    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        raw = resp.read().decode()
    df = pd.read_csv(io.StringIO(raw))
    s = pd.to_numeric(df.iloc[:, 1], errors="coerce")
    s.index = pd.to_datetime(df.iloc[:, 0])
    return s.dropna().rename(series_id)


def fetch_live(start: str = "2005-01-01") -> pd.DataFrame:
    import yfinance as yf

    jet = fetch_fred(FRED_JET).rename("jet")
    raw = yf.download(list(YF_TICKERS.values()), start=start, progress=False, auto_adjust=False)
    closes = raw["Close"].rename(columns={v: k for k, v in YF_TICKERS.items()})
    closes.index = pd.to_datetime(closes.index).tz_localize(None)
    df = pd.concat([jet, closes], axis=1, join="inner")[COLUMNS]
    df = df[df.index >= start].dropna()
    if len(df) < 500:
        raise ValueError(f"Too little live data ({len(df)} rows)")
    return df


# --------------------------------------------------------------------- synthetic
# Approximate historical anchor levels so the synthetic series has the right shape
# (2008 spike/crash, 2014-16 slump, 2020 COVID crash, 2022 crack spike).
_BRENT_ANCHORS = [
    ("2007-08-01", 71), ("2008-07-03", 145), ("2008-12-24", 36), ("2009-06-15", 70),
    ("2010-06-15", 76), ("2011-04-08", 126), ("2012-03-13", 125), ("2012-06-21", 90),
    ("2013-08-28", 116), ("2014-06-19", 115), ("2015-01-13", 46), ("2015-05-06", 67),
    ("2016-01-20", 27), ("2016-12-30", 56), ("2018-10-03", 86), ("2018-12-24", 50),
    ("2019-04-25", 75), ("2020-01-06", 69), ("2020-04-21", 19), ("2020-08-31", 45),
    ("2021-10-26", 86), ("2022-03-08", 128), ("2022-06-08", 123), ("2022-12-09", 76),
    ("2023-09-27", 96), ("2023-12-12", 73), ("2024-04-05", 91), ("2024-09-10", 69),
    ("2025-01-15", 82), ("2025-05-05", 60), ("2025-12-15", 64), ("2026-11-20", 72),
]
# Jet crack spread over Brent, $/bbl.
_CRACK_ANCHORS = [
    ("2007-08-01", 17), ("2008-05-30", 38), ("2008-12-24", 14), ("2010-06-15", 12),
    ("2012-03-13", 20), ("2014-06-19", 16), ("2016-01-20", 12), ("2019-04-25", 16),
    ("2020-01-06", 15), ("2020-04-21", -1), ("2020-08-31", 4), ("2021-10-26", 12),
    ("2022-02-01", 20), ("2022-04-29", 58), ("2022-06-08", 45), ("2022-10-25", 52),
    ("2023-06-15", 22), ("2024-06-15", 18), ("2025-06-15", 20), ("2026-11-20", 24),
]
# WTI minus Brent, $/bbl.
_WTI_SPREAD_ANCHORS = [
    ("2007-08-01", 1), ("2010-10-01", 0), ("2011-09-06", -24), ("2013-02-08", -22),
    ("2013-07-19", -1), ("2014-06-19", -8), ("2016-01-20", 0), ("2018-06-01", -10),
    ("2020-01-06", -6), ("2022-06-08", -3), ("2026-11-20", -4),
]


def _interp_anchors(anchors, index: pd.DatetimeIndex) -> np.ndarray:
    t = pd.to_datetime([a[0] for a in anchors]).values.astype("int64")
    v = np.array([a[1] for a in anchors], dtype=float)
    return np.interp(index.values.astype("int64"), t, v)


def _ou(n: int, kappa: float, sigma: float, rng: np.random.Generator) -> np.ndarray:
    x = np.zeros(n)
    eps = rng.standard_normal(n)
    for i in range(1, n):
        x[i] = x[i - 1] * (1 - kappa) + sigma * eps[i]
    return x


def synthetic_prices(start: str = "2007-08-01", end: str = "2026-11-20", seed: int = 7) -> pd.DataFrame:
    """Deterministic synthetic prices that mimic the shape of 2007-2026 history."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, end)
    n = len(idx)
    brent = _interp_anchors(_BRENT_ANCHORS, idx) * np.exp(_ou(n, 0.04, 0.019, rng))
    crack = _interp_anchors(_CRACK_ANCHORS, idx) + _ou(n, 0.08, 1.2, rng)
    wti = brent + _interp_anchors(_WTI_SPREAD_ANCHORS, idx) + _ou(n, 0.15, 0.6, rng)
    jet_bbl = brent + crack
    ho_bbl = jet_bbl + 2.0 + _ou(n, 0.1, 1.0, rng)  # ULSD trades a little over jet
    return pd.DataFrame(
        {"jet": jet_bbl / GAL_PER_BBL, "brent": brent, "wti": np.maximum(wti, 5.0), "heating_oil": ho_bbl / GAL_PER_BBL},
        index=idx,
    ).round(4)


# ------------------------------------------------------------------------ public
def load_prices(prefer_live: bool = True, csv_path: Path = SAMPLE_CSV) -> tuple[pd.DataFrame, str]:
    """Return (prices, source_label). Tries live (if asked) -> bundled CSV -> synthetic."""
    errors = []
    if prefer_live:
        try:
            return fetch_live(), "Live: FRED (jet) + yfinance (BZ=F, CL=F, HO=F)"
        except Exception as exc:  # network, schema or rate-limit failures
            errors.append(f"live: {exc}")
    if csv_path.exists():
        try:
            df = pd.read_csv(csv_path, index_col=0, parse_dates=True)[COLUMNS].dropna()
            return df, f"Bundled sample CSV (snapshot to {df.index[-1]:%Y-%m-%d})"
        except Exception as exc:
            errors.append(f"csv: {exc}")
    why = "live download and bundled CSV both unavailable" if prefer_live else "bundled CSV missing or unreadable"
    return synthetic_prices(), f"Synthetic data ({why})"


def non_positive_prices(prices: pd.DataFrame) -> list[tuple[pd.Timestamp, str, float]]:
    """(date, column, price) for every price <= 0. Log returns drop these days (see log_returns)."""
    bad = prices.where(prices <= 0).stack().dropna()
    return [(d, c, float(v)) for (d, c), v in bad.items()]


def snapshot_to_csv(path: Path = SAMPLE_CSV) -> Path:
    """Save the current live data as the bundled fallback CSV."""
    df = fetch_live()
    path.parent.mkdir(parents=True, exist_ok=True)
    df.round(4).to_csv(path)
    return path


def log_returns(prices: pd.DataFrame, horizon: int = 1) -> pd.DataFrame:
    """Overlapping `horizon`-day log returns; non-positive prices (e.g. WTI Apr-2020) are dropped."""
    p = prices.where(prices > 0)
    return np.log(p / p.shift(horizon)).replace([np.inf, -np.inf], np.nan).dropna()


if __name__ == "__main__":
    print("Saved", snapshot_to_csv())
