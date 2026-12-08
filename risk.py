"""Risk engine: VaR / ES (historical, parametric, Monte Carlo), stress tests,
margin / liquidity-at-risk, limits and VaR backtesting (Kupiec POF).

Position model
--------------
* The airline is short `exposure_gal` of jet fuel (it must buy it): P&L = -exposure * dJet.
* The hedge book holds `legs` on the hedge underlying (`underlying` column, $/gal) on
  `hedge_gal` gallons, revalued with Black-76 (full revaluation for historical/MC).
* "Net" = unhedged exposure + hedge book. Basis risk appears whenever the hedge
  underlying is not jet fuel itself.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import chi2, norm

import pricing
from data import EPISODES, log_returns

TRADING_DAYS = 252
VIEWS = ["Unhedged exposure", "Hedge book", "Net position"]


@dataclass
class Position:
    legs: list
    underlying: str  # column name of the hedge underlying
    hedge_gal: float
    exposure_gal: float
    T: float  # years to expiry of the hedge
    sigma: float
    r: float
    jet0: float  # current jet price $/gal
    und0: float  # current underlying price $/gal
    factors: list = field(init=False)

    def __post_init__(self):
        self.factors = ["jet"] if self.underlying == "jet" else ["jet", self.underlying]

    # ---- valuation
    def pnl(self, jet1, und1, dt_years: float = 0.0) -> dict:
        """P&L of each view when prices move to (jet1, und1) after dt_years."""
        jet1, und1 = np.asarray(jet1, float), np.asarray(und1, float)
        v0 = pricing.book_value(self.legs, self.und0, self.T, self.sigma, self.r)
        v1 = pricing.book_value(self.legs, und1, max(self.T - dt_years, 0.0), self.sigma, self.r)
        unhedged = -self.exposure_gal * (jet1 - self.jet0)
        hedge = self.hedge_gal * (v1 - v0)
        return {"Unhedged exposure": unhedged, "Hedge book": hedge, "Net position": unhedged + hedge}

    def mtm(self) -> float:
        return float(self.hedge_gal * pricing.book_value(self.legs, self.und0, self.T, self.sigma, self.r))

    def dollar_deltas(self) -> dict:
        """dP&L / d(log return) per factor, for each view (delta-normal VaR)."""
        hedge_delta = float(self.hedge_gal * pricing.book_greeks(self.legs, self.und0, self.T, self.sigma, self.r)["delta"])
        out = {}
        for view in VIEWS:
            d = {f: 0.0 for f in self.factors}
            if view in ("Unhedged exposure", "Net position"):
                d["jet"] += -self.exposure_gal * self.jet0
            if view in ("Hedge book", "Net position"):
                d[self.underlying] += hedge_delta * self.und0
            out[view] = np.array([d[f] for f in self.factors])
        return out

    def scenario_prices(self, rets: np.ndarray):
        """Map factor log returns (n x k) to (jet1, und1)."""
        jet1 = self.jet0 * np.exp(rets[:, 0])
        und1 = jet1 * self.und0 / self.jet0 if self.underlying == "jet" else self.und0 * np.exp(rets[:, 1])
        return jet1, und1


# ----------------------------------------------------------------- VaR / ES
def var_es(pnl: np.ndarray, alpha: float) -> tuple[float, float]:
    """Historical-style VaR and Expected Shortfall of a P&L sample (returned as positive losses)."""
    loss = -np.asarray(pnl, float)
    var = float(np.quantile(loss, alpha))
    tail = loss[loss >= var]
    return var, float(tail.mean()) if tail.size else var


def parametric_var_es(dollar_delta: np.ndarray, cov: np.ndarray, alpha: float) -> tuple[float, float]:
    """Delta-normal VaR and ES for a linear position with factor covariance `cov`."""
    sigma = float(np.sqrt(dollar_delta @ cov @ dollar_delta))
    z = norm.ppf(alpha)
    return z * sigma, sigma * norm.pdf(z) / (1 - alpha)


def correlated_normals(cov: np.ndarray, n: int, seed: int = 42) -> np.ndarray:
    """n draws of N(0, cov) via Cholesky decomposition."""
    L = np.linalg.cholesky(cov)
    z = np.random.default_rng(seed).standard_normal((n, cov.shape[0]))
    return z @ L.T


def compute_var(pos: Position, prices_gal: pd.DataFrame, alpha: float, horizon: int,
                n_sims: int = 20_000, seed: int = 42) -> tuple[pd.DataFrame, dict]:
    """VaR & ES for every (method, view). Returns (table, P&L samples for charts)."""
    px = prices_gal[pos.factors]
    dt = horizon / TRADING_DAYS
    daily = log_returns(px, 1)
    cov_h = daily.cov().values * horizon
    mean_h = np.zeros(len(pos.factors))  # zero drift over short horizons

    hist_rets = log_returns(px, horizon).values
    mc_rets = correlated_normals(cov_h, n_sims, seed) + mean_h

    samples = {
        "Historical": pos.pnl(*pos.scenario_prices(hist_rets), dt),
        "Monte Carlo": pos.pnl(*pos.scenario_prices(mc_rets), dt),
    }
    deltas = pos.dollar_deltas()
    rows = []
    for view in VIEWS:
        for method in ["Historical", "Parametric", "Monte Carlo"]:
            if method == "Parametric":
                v, es = parametric_var_es(deltas[view], cov_h, alpha)
            else:
                v, es = var_es(samples[method][view], alpha)
            rows.append({"View": view, "Method": method, "VaR": v, "ES": es})
    table = pd.DataFrame(rows)
    return table, samples


# ------------------------------------------------------------------- stress
def historical_episode_returns(prices_gal: pd.DataFrame, factors: list[str], episodes=EPISODES) -> dict:
    """Log return of each factor over each named window (skips windows outside the data)."""
    out = {}
    px = prices_gal[factors].where(prices_gal[factors] > 0)
    for name, (start, end) in episodes.items():
        window = px.loc[start:end].dropna()
        if len(window) < 2:
            continue
        out[name] = np.log(window.iloc[-1] / window.iloc[0]).values
    return out


def stress_table(pos: Position, prices_gal: pd.DataFrame, custom: list[dict], csa_threshold: float) -> pd.DataFrame:
    """Instantaneous stress P&L. `custom` items: {name, proxy_shock (fraction), crack_shock_bbl}."""
    scen = []
    for name, rets in historical_episode_returns(prices_gal, pos.factors).items():
        jet1, und1 = pos.scenario_prices(np.atleast_2d(rets))
        scen.append((f"Historical: {name}", float(jet1[0]), float(und1[0])))
    basis = pos.jet0 - pos.und0
    for c in custom:
        und1 = pos.und0 * (1 + c["proxy_shock"])
        jet1 = und1 + basis + c["crack_shock_bbl"] / 42.0
        if pos.underlying == "jet":
            und1 = jet1
        scen.append((c["name"], jet1, und1))

    rows = []
    for name, jet1, und1 in scen:
        p = pos.pnl(jet1, und1, 0.0)
        hedge = float(p["Hedge book"])
        rows.append({
            "Scenario": name,
            "Jet move": jet1 / pos.jet0 - 1,
            "Hedge underlying move": und1 / pos.und0 - 1,
            "Unhedged P&L": float(p["Unhedged exposure"]),
            "Hedge P&L": hedge,
            "Net P&L": float(p["Net position"]),
            "Collateral call": collateral_call(hedge, csa_threshold, pos.mtm()),
        })
    return pd.DataFrame(rows)


# ------------------------------------------------------ margin / liquidity
def collateral_call(hedge_pnl, threshold: float, mtm0: float = 0.0):
    """Variation margin the airline posts after a move: the amount by which the hedge book is a
    liability to the airline (MTM after the move = mtm0 + hedge_pnl, negative = the airline owes)
    beyond the CSA threshold.

    Margin follows the book's VALUE, not its P&L: a book of bought options is never worth less
    than zero, so its owner never posts collateral, however much the options lose.
    """
    mtm1 = mtm0 + np.asarray(hedge_pnl, float)
    return np.maximum(-mtm1 - threshold, 0.0)


def liquidity_at_risk(hedge_pnl_samples: np.ndarray, threshold: float, alpha: float, mtm0: float = 0.0) -> float:
    return float(np.quantile(collateral_call(hedge_pnl_samples, threshold, mtm0), alpha))


def has_obligation(legs) -> bool:
    """True if the airline can end up owing money on the book (a swap or a sold option)."""
    return any(l.kind == "swap" or l.position < 0 for l in legs)


def initial_margin(pos: Position, im_pct: float) -> float:
    """Initial margin as a share of hedge notional, charged only if the book has a swap or a sold
    option. A buyer of options pays the premium upfront and posts no margin."""
    if not has_obligation(pos.legs):
        return 0.0
    return float(im_pct * pos.hedge_gal * pos.und0)


def margin_curve(pos: Position, threshold: float, moves=np.linspace(-0.6, 0.6, 121)) -> pd.DataFrame:
    """Collateral call as the hedge underlying moves (jet keeps today's basis)."""
    und1 = pos.und0 * (1 + moves)
    jet1 = und1 + (pos.jet0 - pos.und0)
    hedge = pos.pnl(jet1, und1, 0.0)["Hedge book"]
    return pd.DataFrame({"move": moves, "hedge_pnl": hedge,
                         "collateral_call": collateral_call(hedge, threshold, pos.mtm())})


# ------------------------------------------------------------------- limits
def usage(current: float, limit: float) -> float:
    """Share of a limit used (current / limit). A zero limit is breached only if something is used."""
    if limit > 0:
        return current / limit
    return 0.0 if current <= 0 else np.inf


def rag(usage: float, amber: float = 0.8) -> str:
    """Red/amber/green for a limit utilisation ratio."""
    if usage >= 1.0:
        return "Red"
    return "Amber" if usage >= amber else "Green"


# ----------------------------------------------------------------- backtest
def kupiec_pof(exceptions: int, n: int, alpha: float) -> dict:
    """Kupiec proportion-of-failures likelihood-ratio test (chi-square, 1 dof)."""
    p = 1 - alpha
    x = exceptions
    phat = x / n if n else 0.0

    def ll(prob):
        # log-likelihood with 0*log(0) := 0
        a = (n - x) * np.log(1 - prob) if n - x > 0 else 0.0
        b = x * np.log(prob) if x > 0 else 0.0
        return a + b

    lr = -2 * (ll(p) - (ll(phat) if 0 < phat < 1 else 0.0))
    lr = max(lr, 0.0)
    return {"exceptions": x, "n": n, "expected": n * p, "LR": lr, "p_value": float(1 - chi2.cdf(lr, 1))}


BACKTEST_METHODS = ["Historical (250d)", "EWMA (λ = 0.94)"]


def var_forecast(pnl: pd.Series, alpha: float, method: str = BACKTEST_METHODS[0],
                 window: int = 250, lam: float = 0.94) -> pd.Series:
    """1-day VaR (positive loss) known at the START of each day, i.e. using data up to the day before.

    Historical: empirical quantile of the last `window` days (slow to react to a volatility jump).
    EWMA:       RiskMetrics sigma_t^2 = lam*sigma_{t-1}^2 + (1-lam)*pnl_{t-1}^2, VaR = z_alpha*sigma_t
                (recent days weigh most, so it adapts quickly when markets turn volatile).
    """
    if method == BACKTEST_METHODS[1]:
        sigma = np.sqrt(pnl.pow(2).ewm(alpha=1 - lam, adjust=False).mean())
        return (norm.ppf(alpha) * sigma).shift(1)
    if method == BACKTEST_METHODS[0]:
        return -pnl.rolling(window).quantile(1 - alpha).shift(1)
    raise ValueError(f"unknown backtest method {method!r}")


def backtest(pos: Position, prices_gal: pd.DataFrame, alpha: float, window: int = 250,
             test_days: int = 500, view: str = "Net position",
             method: str = BACKTEST_METHODS[0]) -> tuple[pd.DataFrame, dict]:
    """Rolling 1-day VaR on the current (delta-equivalent) position vs realised P&L."""
    rets = log_returns(prices_gal[pos.factors], 1)
    pnl = pd.Series(rets.values @ pos.dollar_deltas()[view], index=rets.index)
    var = var_forecast(pnl, alpha, method, window)
    df = pd.DataFrame({"pnl": pnl, "var": var}).dropna().iloc[-test_days:]
    df["exception"] = df["pnl"] < -df["var"]
    return df, kupiec_pof(int(df["exception"].sum()), len(df), alpha)
