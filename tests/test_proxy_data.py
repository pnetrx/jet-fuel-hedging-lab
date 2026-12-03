import numpy as np
import pandas as pd
import pytest

import proxy
from data import COLUMNS, log_returns, synthetic_prices, to_per_gallon


def test_synthetic_prices_shape():
    df = synthetic_prices()
    assert list(df.columns) == COLUMNS
    assert (df > 0).all().all()
    assert df.loc["2008-07"].brent.max() > 2 * df.loc["2008-12"].brent.min()  # 2008 crash present


def test_to_per_gallon_converts_crude_only():
    df = pd.DataFrame({"jet": [2.0], "brent": [84.0], "wti": [42.0], "heating_oil": [2.5]})
    g = to_per_gallon(df)
    assert g.iloc[0].tolist() == pytest.approx([2.0, 2.0, 1.0, 2.5])


def test_log_returns_drop_negative_prices():
    df = pd.DataFrame({"wti": [20.0, 18.0, -37.0, 10.0, 12.0]}, index=pd.bdate_range("2020-04-16", periods=5))
    r = log_returns(df)
    assert np.isfinite(r.values).all()
    assert len(r) == 2


def test_min_variance_hedge_recovers_beta():
    rng = np.random.default_rng(3)
    dF = pd.Series(rng.normal(0, 0.1, 20_000))
    dS = 0.8 * dF + pd.Series(rng.normal(0, 0.05, 20_000))
    st = proxy.min_variance_hedge(dS, dF)
    assert st["h_star"] == pytest.approx(0.8, abs=0.01)
    assert st["h_star"] == pytest.approx(st["beta_ols"])  # h* equals the OLS slope
    expected_r2 = 0.64 * 0.01 / (0.64 * 0.01 + 0.0025)
    assert st["r2"] == pytest.approx(expected_r2, abs=0.01)


def test_hedge_table_contracts():
    g = to_per_gallon(synthetic_prices()).iloc[-1000:]
    t = proxy.hedge_table(g, ["brent", "heating_oil"], hedged_gal=42_000_000)
    assert t.loc["brent", "Contracts needed"] == pytest.approx(t.loc["brent", "Hedge ratio h*"] * 1000)


def test_basis_in_bbl():
    g = pd.DataFrame({"jet": [3.0], "brent": [2.5]})
    assert proxy.basis_bbl(g, ["brent"]).iloc[0, 0] == pytest.approx(21.0)


def test_effectiveness_test_rule():
    assert proxy.effectiveness_test(0.90, 1.00) == "Pass"
    assert proxy.effectiveness_test(0.80, 0.80) == "Pass"  # boundaries included
    assert proxy.effectiveness_test(0.64, 1.00).startswith("Fail: R²")
    assert "slope" in proxy.effectiveness_test(0.95, 1.40)


def test_hedge_table_has_effectiveness_column():
    g = to_per_gallon(synthetic_prices()).iloc[-1000:]
    t = proxy.hedge_table(g, ["brent", "heating_oil"], hedged_gal=42_000_000)
    assert t["80–125% test (1:1 hedge)"].str.match(r"^(Pass|Fail: )").all()
