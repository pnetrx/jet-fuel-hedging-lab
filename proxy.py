"""Proxy hedge analytics: correlation, regression, minimum-variance hedge ratio.

Inputs are prices already converted to $/gal (see data.to_per_gallon), so the hedge
ratio h* = rho * sigma_jet / sigma_proxy is in gal of proxy per gal of jet fuel.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm

from data import CONTRACT_GAL, LABELS

FREQ_RULES = {"Daily": None, "Weekly": "W-FRI", "Monthly": "ME"}


def resample(prices: pd.DataFrame, freq: str) -> pd.DataFrame:
    rule = FREQ_RULES[freq]
    return prices if rule is None else prices.resample(rule).last().dropna()


def price_changes(prices: pd.DataFrame) -> pd.DataFrame:
    """Price differences in $/gal (robust to WTI's negative print, unlike log returns)."""
    return prices.diff().dropna()


def min_variance_hedge(dS: pd.Series, dF: pd.Series) -> dict:
    """Minimum-variance hedge ratio and OLS fit of jet changes on proxy changes."""
    df = pd.concat([dS, dF], axis=1).dropna()
    y, x = df.iloc[:, 0], df.iloc[:, 1]
    rho = float(np.corrcoef(y, x)[0, 1])
    sig_s, sig_f = float(y.std()), float(x.std())
    ols = sm.OLS(y, sm.add_constant(x)).fit()
    return {
        "rho": rho,
        "sigma_jet": sig_s,
        "sigma_proxy": sig_f,
        "h_star": rho * sig_s / sig_f,
        "beta_ols": float(ols.params.iloc[1]),
        "r2": float(ols.rsquared),
        "n_obs": int(len(df)),
    }


def hedge_table(prices_gal: pd.DataFrame, proxies: list[str], hedged_gal: float) -> pd.DataFrame:
    """One row per proxy: correlation, R², h*, contracts needed for `hedged_gal`."""
    ch = price_changes(prices_gal)
    rows = []
    for p in proxies:
        st = min_variance_hedge(ch["jet"], ch[p])
        contracts = st["h_star"] * hedged_gal / CONTRACT_GAL[p]
        rows.append({
            "Proxy": LABELS[p],
            "Correlation ρ": st["rho"],
            "R² (hedge effectiveness)": st["r2"],
            "σ jet ($/gal)": st["sigma_jet"],
            "σ proxy ($/gal)": st["sigma_proxy"],
            "Hedge ratio h*": st["h_star"],
            "Contracts needed": contracts,
            "Obs": st["n_obs"],
            "key": p,
        })
    return pd.DataFrame(rows).set_index("key")


def rolling_correlation(prices_gal: pd.DataFrame, proxies: list[str], window: int) -> pd.DataFrame:
    ch = price_changes(prices_gal)
    return pd.DataFrame({p: ch["jet"].rolling(window).corr(ch[p]) for p in proxies}).dropna(how="all")


def rolling_hedge_ratio(prices_gal: pd.DataFrame, proxy: str, window: int) -> pd.Series:
    ch = price_changes(prices_gal)
    cov = ch["jet"].rolling(window).cov(ch[proxy])
    return (cov / ch[proxy].rolling(window).var()).dropna()


def basis_bbl(prices_gal: pd.DataFrame, proxies: list[str]) -> pd.DataFrame:
    """Jet minus proxy, in $/bbl (the familiar crack/basis quote)."""
    return pd.DataFrame({p: (prices_gal["jet"] - prices_gal[p]) * 42.0 for p in proxies})
