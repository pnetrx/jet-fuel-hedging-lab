import numpy as np
import pandas as pd
import pytest
from scipy.stats import norm

import pricing
import risk
from data import synthetic_prices, to_per_gallon


@pytest.fixture(scope="module")
def prices_gal():
    return to_per_gallon(synthetic_prices())


def make_pos(prices_gal, structure="Collar", underlying="heating_oil", ratio=0.5, r=0.04):
    jet0 = float(prices_gal["jet"].iloc[-1])
    und0 = float(prices_gal[underlying].iloc[-1])
    strikes = {"Swap": [und0], "Collar": [und0 * 0.85, und0 * 1.1], "Call (cap)": [und0 * 1.1]}[structure]
    legs = pricing.build_structure(structure, *strikes)
    return risk.Position(legs=legs, underlying=underlying, hedge_gal=30e6 * ratio, exposure_gal=30e6,
                         T=0.5, sigma=0.35, r=r, jet0=jet0, und0=und0)


def test_var_es_normal_sample():
    pnl = np.random.default_rng(0).standard_normal(400_000)
    var, es = risk.var_es(pnl, 0.99)
    assert var == pytest.approx(norm.ppf(0.99), abs=0.02)
    assert es == pytest.approx(norm.pdf(norm.ppf(0.99)) / 0.01, abs=0.03)


def test_parametric_var_two_factor():
    w = np.array([1.0, -2.0])
    cov = np.array([[0.04, 0.01], [0.01, 0.09]])
    var, es = risk.parametric_var_es(w, cov, 0.95)
    sigma = np.sqrt(0.04 + 4 * 0.09 - 4 * 0.01)
    assert var == pytest.approx(1.6449 * sigma, rel=1e-4)
    assert es > var


def test_cholesky_recovers_covariance():
    cov = np.array([[0.04, 0.018], [0.018, 0.09]])
    draws = risk.correlated_normals(cov, 300_000, seed=1)
    assert np.allclose(np.cov(draws.T), cov, atol=2e-3)


def test_perfect_jet_swap_hedge_has_no_risk(prices_gal):
    pos = make_pos(prices_gal, "Swap", underlying="jet", ratio=1.0, r=0.0)
    jet1 = pos.jet0 * np.array([0.5, 1.0, 1.7])
    p = pos.pnl(jet1, jet1)
    assert np.allclose(p["Net position"], 0.0, atol=1e-6)


def test_hedge_reduces_var(prices_gal):
    pos = make_pos(prices_gal, "Swap", underlying="heating_oil", ratio=0.8)
    table, _ = risk.compute_var(pos, prices_gal.iloc[-800:], 0.95, 10, n_sims=5000)
    t = table.set_index(["View", "Method"])["VaR"]
    for m in ["Historical", "Parametric", "Monte Carlo"]:
        assert t[("Net position", m)] < t[("Unhedged exposure", m)]


def test_methods_roughly_agree_for_linear_book(prices_gal):
    pos = make_pos(prices_gal, "Swap", underlying="brent", ratio=0.5)
    table, _ = risk.compute_var(pos, prices_gal.iloc[-800:], 0.95, 1, n_sims=50_000)
    t = table.set_index(["View", "Method"])["VaR"]
    assert t[("Net position", "Monte Carlo")] == pytest.approx(t[("Net position", "Parametric")], rel=0.1)


def test_stress_table_and_collateral(prices_gal):
    pos = make_pos(prices_gal, "Swap")
    custom = [{"name": "down", "proxy_shock": -0.4, "crack_shock_bbl": 0.0}]
    st = risk.stress_table(pos, prices_gal, custom, csa_threshold=1e6)
    assert {"Historical: 2008 GFC crash", "Historical: 2020 COVID crash", "down"} <= set(st["Scenario"])
    down = st.set_index("Scenario").loc["down"]
    assert down["Hedge P&L"] < 0  # swap loses when prices fall
    assert down["Collateral call"] == pytest.approx(-down["Hedge P&L"] - 1e6)


def test_collateral_call_and_rag():
    assert np.allclose(risk.collateral_call([-10, -3, 5], 4), [6, 0, 0])
    assert risk.rag(0.5) == "Green" and risk.rag(0.85) == "Amber" and risk.rag(1.2) == "Red"


def test_kupiec():
    assert risk.kupiec_pof(5, 500, 0.99)["LR"] == pytest.approx(0.0, abs=1e-9)
    res = risk.kupiec_pof(15, 250, 0.99)
    # Reference: LR = -2 ln[(0.99^235 0.01^15) / ((235/250)^235 (15/250)^15)]
    ref = -2 * (235 * np.log(0.99) + 15 * np.log(0.01) - 235 * np.log(235 / 250) - 15 * np.log(15 / 250))
    assert res["LR"] == pytest.approx(ref)
    assert res["p_value"] < 0.01
    assert risk.kupiec_pof(0, 250, 0.99)["LR"] == pytest.approx(-2 * 250 * np.log(0.99))


def test_backtest_runs(prices_gal):
    pos = make_pos(prices_gal)
    df, kp = risk.backtest(pos, prices_gal, 0.95)
    assert len(df) == 500 and kp["n"] == 500
    assert 0 <= kp["p_value"] <= 1
    assert isinstance(df.index, pd.DatetimeIndex)


def test_ewma_adapts_faster_than_historical_after_vol_jump():
    rng = np.random.default_rng(5)
    idx = pd.bdate_range("2020-01-01", periods=1500)
    pnl = pd.Series(np.r_[rng.normal(0, 1, 1000), rng.normal(0, 3, 500)], index=idx)
    exc = {}
    for m in risk.BACKTEST_METHODS:
        var = risk.var_forecast(pnl, 0.95, m)
        exc[m] = int((pnl < -var).iloc[-500:].sum())
    hist, ewma = exc[risk.BACKTEST_METHODS[0]], exc[risk.BACKTEST_METHODS[1]]
    assert hist > ewma and ewma < 50  # expected 25 at 95%


def test_var_forecast_uses_only_past_data():
    pnl = pd.Series(np.arange(300, dtype=float), index=pd.bdate_range("2021-01-01", periods=300))
    for m in risk.BACKTEST_METHODS:
        v1 = risk.var_forecast(pnl, 0.95, m)
        bumped = pnl.copy(); bumped.iloc[-1] = -1e9  # a shock on the last day must not change that day's VaR
        assert risk.var_forecast(bumped, 0.95, m).iloc[-1] == pytest.approx(v1.iloc[-1])
    with pytest.raises(ValueError):
        risk.var_forecast(pnl, 0.95, "GARCH")


def test_backtest_methods_run(prices_gal):
    pos = make_pos(prices_gal)
    for m in risk.BACKTEST_METHODS:
        df, kp = risk.backtest(pos, prices_gal, 0.99, method=m)
        assert len(df) == 500 and 0 <= kp["p_value"] <= 1


def test_bought_cap_never_posts_margin(prices_gal):
    # An option buyer pays the premium upfront; the book is never a liability, so no margin.
    pos = make_pos(prices_gal, "Call (cap)")
    assert risk.initial_margin(pos, 0.05) == 0.0
    assert risk.margin_curve(pos, threshold=0.0)["collateral_call"].max() == 0.0
    custom = [{"name": "crash", "proxy_shock": -0.6, "crack_shock_bbl": 0.0}]
    assert risk.stress_table(pos, prices_gal, custom, csa_threshold=0.0)["Collateral call"].max() == 0.0


def test_collar_posts_margin_when_prices_fall(prices_gal):
    pos = make_pos(prices_gal, "Collar")  # the sold put is an obligation
    assert risk.initial_margin(pos, 0.05) == pytest.approx(0.05 * pos.hedge_gal * pos.und0)
    mc = risk.margin_curve(pos, threshold=0.0).set_index("move")
    assert mc["collateral_call"].iloc[0] > 0  # 60% fall: the put is deep in the money
    assert mc["collateral_call"].iloc[-1] == 0  # 60% rise: the airline is owed money


def test_collateral_follows_book_value_not_pnl():
    # Book worth +8 to the airline loses 10: it is now a liability of 2, below a threshold of 4.
    assert risk.collateral_call(-10, 4, mtm0=8) == pytest.approx(0.0)
    assert risk.collateral_call(-15, 4, mtm0=8) == pytest.approx(3.0)


def test_zero_limit_is_breached_only_when_used():
    # Critic F12 (2026-12-08, 883fd86): a zero limit with zero usage is not a breach.
    assert risk.usage(0.0, 0.0) == 0.0 and risk.rag(risk.usage(0.0, 0.0)) == "Green"
    assert risk.rag(risk.usage(1.0, 0.0)) == "Red"
    assert risk.usage(5.0, 10.0) == pytest.approx(0.5)
