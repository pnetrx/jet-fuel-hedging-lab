"""Black-76 option pricing and hedge-structure payoffs.

Conventions
-----------
* All prices and strikes are in $/gal of the hedge underlying.
* `position` is +1 for bought legs, -1 for sold legs (from the airline's point of view).
* `T` is time to expiry in years, `sigma` annualised vol, `r` continuously-compounded rate.
* Greeks are per 1 gal of notional: delta per $1/gal, gamma per ($1/gal)^2, vega per 1 vol point (0.01).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import norm

STRUCTURES = ["Swap", "Call (cap)", "Collar", "Three-way collar"]


@dataclass(frozen=True)
class Leg:
    kind: str  # "swap" | "call" | "put"
    strike: float  # $/gal
    position: float  # +1 long, -1 short
    label: str = ""

    def __post_init__(self):
        if self.kind not in ("swap", "call", "put"):
            raise ValueError(f"unknown leg kind {self.kind!r}")
        if self.kind != "swap" and not self.strike > 0:
            raise ValueError(f"option strike must be positive, got {self.strike}")


# ------------------------------------------------------------------- Black-76
def _d1_d2(F, K, T, sigma):
    F, K = np.asarray(F, float), np.asarray(K, float)
    vol_t = sigma * np.sqrt(T)
    d1 = (np.log(F / K) + 0.5 * vol_t**2) / vol_t
    return d1, d1 - vol_t


def black76(F, K, T, sigma, r, kind: str = "call"):
    """Black-76 price of a European option on a forward/futures price."""
    if kind not in ("call", "put"):
        raise ValueError(kind)
    F = np.maximum(np.asarray(F, float), 1e-12)
    if T <= 0 or sigma <= 0:
        intrinsic = np.maximum(F - K, 0.0) if kind == "call" else np.maximum(K - F, 0.0)
        return intrinsic * np.exp(-r * max(T, 0.0))
    df = np.exp(-r * T)
    d1, d2 = _d1_d2(F, K, T, sigma)
    if kind == "call":
        return df * (F * norm.cdf(d1) - K * norm.cdf(d2))
    if kind == "put":
        return df * (K * norm.cdf(-d2) - F * norm.cdf(-d1))
    raise ValueError(kind)


def black76_greeks(F, K, T, sigma, r, kind: str = "call") -> dict:
    """Delta, gamma, vega (per vol point) under Black-76."""
    if kind not in ("call", "put"):
        raise ValueError(kind)
    F = np.maximum(np.asarray(F, float), 1e-12)
    if T <= 0 or sigma <= 0:
        itm = (F > K) if kind == "call" else (F < K)
        sign = 1.0 if kind == "call" else -1.0
        zero = np.zeros_like(F)
        # Price = discounted intrinsic, so its slope in F is +/- exp(-rT) in the money.
        return {"delta": sign * itm.astype(float) * np.exp(-r * max(T, 0.0)), "gamma": zero, "vega": zero}
    df = np.exp(-r * T)
    d1, _ = _d1_d2(F, K, T, sigma)
    delta = df * norm.cdf(d1) if kind == "call" else -df * norm.cdf(-d1)
    gamma = df * norm.pdf(d1) / (F * sigma * np.sqrt(T))
    vega = df * F * norm.pdf(d1) * np.sqrt(T) / 100.0
    return {"delta": delta, "gamma": gamma, "vega": vega}


# ---------------------------------------------------------------- legs / books
def leg_value(leg: Leg, F, T, sigma, r):
    """Mark-to-market value per gal of one leg (swap = discounted F - K)."""
    if leg.kind == "swap":
        v = (np.asarray(F, float) - leg.strike) * np.exp(-r * max(T, 0.0))
    else:
        v = black76(F, leg.strike, T, sigma, r, leg.kind)
    return leg.position * v


def leg_greeks(leg: Leg, F, T, sigma, r) -> dict:
    if leg.kind == "swap":
        F = np.asarray(F, float)
        g = {"delta": np.full_like(F, np.exp(-r * max(T, 0.0))), "gamma": np.zeros_like(F), "vega": np.zeros_like(F)}
    else:
        g = black76_greeks(F, leg.strike, T, sigma, r, leg.kind)
    return {k: leg.position * v for k, v in g.items()}


def leg_payoff(leg: Leg, S):
    S = np.asarray(S, float)
    if leg.kind == "swap":
        p = S - leg.strike
    elif leg.kind == "call":
        p = np.maximum(S - leg.strike, 0.0)
    else:
        p = np.maximum(leg.strike - S, 0.0)
    return leg.position * p


def book_value(legs, F, T, sigma, r):
    return sum(leg_value(l, F, T, sigma, r) for l in legs)


def book_greeks(legs, F, T, sigma, r) -> dict:
    out = {"delta": 0.0, "gamma": 0.0, "vega": 0.0}
    for l in legs:
        for k, v in leg_greeks(l, F, T, sigma, r).items():
            out[k] = out[k] + v
    return out


def book_payoff(legs, S):
    return sum(leg_payoff(l, S) for l in legs)


def upfront_premium(legs, F, T, sigma, r) -> float:
    """Net option premium paid per gal (positive = airline pays). Swaps carry no premium."""
    return float(sum(leg_value(l, F, T, sigma, r) for l in legs if l.kind != "swap"))


def build_structure(name: str, k1: float, k2: float | None = None, k3: float | None = None) -> list[Leg]:
    """Build an airline hedge structure. Strikes in $/gal.

    Swap:             k1 = fixed price
    Call (cap):       k1 = call strike
    Collar:           k1 = put strike (sold floor), k2 = call strike (bought cap)
    Three-way collar: k1 = put strike (sold), k2 = call strike (bought), k3 = upper call (sold)
    """
    if name == "Swap":
        return [Leg("swap", k1, +1, "Pay-fixed swap")]
    if name == "Call (cap)":
        return [Leg("call", k1, +1, "Long call")]
    if name == "Collar":
        if not k1 < k2:
            raise ValueError("Collar needs put strike < call strike")
        return [Leg("put", k1, -1, "Short put"), Leg("call", k2, +1, "Long call")]
    if name == "Three-way collar":
        if not k1 < k2 < k3:
            raise ValueError("Three-way collar needs put < call < upper call")
        return [Leg("put", k1, -1, "Short put"), Leg("call", k2, +1, "Long call"), Leg("call", k3, -1, "Short upper call")]
    raise ValueError(f"unknown structure {name!r}")


# ------------------------------------------------------------ payoff analytics
def net_cost(legs, S_jet, premium: float, basis: float = 0.0, hedge_ratio: float = 1.0):
    """Effective fuel cost per gal at expiry.

    S_jet       jet fuel spot ($/gal)
    basis       jet - hedge underlying ($/gal), assumed constant
    hedge_ratio share of fuel volume that is hedged
    """
    S_jet = np.asarray(S_jet, float)
    hedge_pnl = book_payoff(legs, S_jet - basis) - premium
    return S_jet - hedge_ratio * hedge_pnl


def _zero_regions(x, f, tol=1e-9):
    """(lo, hi) intervals where f crosses or sits on zero."""
    out = []
    sign = np.where(np.abs(f) < tol, 0, np.sign(f))
    i = 0
    while i < len(x) - 1:
        if sign[i] == 0:
            j = i
            while j + 1 < len(x) and sign[j + 1] == 0:
                j += 1
            out.append((x[i], x[j]))
            i = j + 1
        elif sign[i + 1] != 0 and sign[i] != sign[i + 1]:
            xi = x[i] - f[i] * (x[i + 1] - x[i]) / (f[i + 1] - f[i])
            out.append((xi, xi))
            i += 1
        else:
            i += 1
    return out


def profile_metrics(legs, premium: float, basis: float = 0.0) -> dict:
    """Breakevens, effective cap/floor (jet $/gal, on the hedged volume)."""
    strikes = [l.strike for l in legs]
    hi = 4.0 * max(strikes) + abs(basis) + 1.0
    S = np.linspace(1e-6, hi, 40_001)
    cost = net_cost(legs, S, premium, basis)
    hedge_pnl = book_payoff(legs, S - basis) - premium
    step = S[1] - S[0]
    slope_hi = (cost[-1] - cost[-2]) / step
    slope_lo = (cost[1] - cost[0]) / step
    # Only evaluate the floor where the underlying price is non-negative.
    lo_idx = np.searchsorted(S, max(basis, 0.0) + 1e-6)
    return {
        "breakevens": _zero_regions(S, hedge_pnl),
        "cap": float(cost[-1]) if abs(slope_hi) < 1e-6 else None,
        "floor": float(cost[lo_idx]) if abs(slope_lo) < 1e-6 else None,
        "max_payoff": float(hedge_pnl[-1] + premium) if abs(slope_hi - 1) < 1e-6 else None,
    }
