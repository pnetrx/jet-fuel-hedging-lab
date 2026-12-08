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


# Examiner practice 2026-12-08 (commit 09a6e71) next steps for criteria 1 and 4.
def test_min_variance_hedge_recovers_intercept():
    # Another method: simulated data with a known intercept 0.02 and slope 0.8.
    rng = np.random.default_rng(5)
    dF = pd.Series(rng.normal(0, 0.1, 20_000))
    dS = 0.02 + 0.8 * dF + pd.Series(rng.normal(0, 0.05, 20_000))
    st = proxy.min_variance_hedge(dS, dF)
    assert st["alpha_ols"] == pytest.approx(0.02, abs=0.002)
    assert st["beta_ols"] == pytest.approx(0.8, abs=0.01)


def test_non_positive_prices_finds_negative_wti_in_snapshot():
    # The data itself: the bundled EIA snapshot holds one non-positive price, WTI spot -36.98 on 2020-04-20.
    from data import SAMPLE_CSV, non_positive_prices
    df = pd.read_csv(SAMPLE_CSV, index_col=0, parse_dates=True)
    found = non_positive_prices(df)
    assert [(d.strftime("%Y-%m-%d"), c, v) for d, c, v in found] == [("2020-04-20", "wti", -36.98)]


def test_fallback_label_says_why(tmp_path):
    from data import load_prices
    missing = tmp_path / "missing.csv"
    _, label = load_prices(prefer_live=False, csv_path=missing)
    assert label == "Synthetic data (bundled CSV missing or unreadable)"


def test_heating_oil_hedge_stats_match_plain_formulas():
    # Another method: h* = cov/var, R² = rho², rho = cov/(sd*sd) with plain numpy, against the app's
    # statsmodels regression, on the real weekly data (last price of each week ending Friday, $/gal changes).
    # Team's Excel check of the same weekly data is in test_heating_oil_hedge_stats_match_team_excel_check.
    from data import SAMPLE_CSV
    df = pd.read_csv(SAMPLE_CSV, index_col=0, parse_dates=True)
    d = proxy.price_changes(proxy.resample(df, "Weekly"))
    s = proxy.min_variance_hedge(d["jet"], d["heating_oil"])
    y, x = d["jet"].to_numpy(), d["heating_oil"].to_numpy()
    cov = np.mean((y - y.mean()) * (x - x.mean()))
    rho = cov / (y.std() * x.std())
    assert s["n_obs"] == len(d) == 1008
    assert s["h_star"] == pytest.approx(cov / x.var(), rel=1e-10)
    assert s["beta_ols"] == pytest.approx(cov / x.var(), rel=1e-10)
    assert s["rho"] == pytest.approx(rho, rel=1e-10)
    assert s["r2"] == pytest.approx(rho**2, rel=1e-10)


def test_heating_oil_hedge_stats_match_team_excel_check():
    # Independent reference: the team recomputed these in Excel on 2026-12-08 from data/fred_2026-12-08.csv.
    # Weekly prices = last trading day of each week ending Friday (1,009 weeks); weekly changes in $/gal
    # (1,008); =SLOPE(jet, heating oil) = 0.805505131, =RSQ = 0.52958164, =CORREL = 0.727723601.
    from data import SAMPLE_CSV
    df = pd.read_csv(SAMPLE_CSV, index_col=0, parse_dates=True)
    d = proxy.price_changes(proxy.resample(df, "Weekly"))
    s = proxy.min_variance_hedge(d["jet"], d["heating_oil"])
    assert s["n_obs"] == 1008
    assert s["h_star"] == pytest.approx(0.805505131, abs=1e-8)
    assert s["beta_ols"] == pytest.approx(0.805505131, abs=1e-8)  # h* equals the OLS slope
    assert s["r2"] == pytest.approx(0.52958164, abs=1e-8)
    assert s["rho"] == pytest.approx(0.727723601, abs=1e-8)


@pytest.mark.parametrize("date, col, source_value", [
    # Jet fuel, FRED DJFUELUSGULF ($/gal). The team downloaded FRED's file on 2026-12-08 (data updated
    # 2026-12-02); all 1,239 dates from 2021-12-01 to 2026-11-17 matched the earlier snapshot exactly, and
    # the jet column of this EIA snapshot equals the earlier one on every shared date. A sample:
    ("2021-12-01", "jet", 1.88), ("2022-02-04", "jet", 2.681), ("2022-03-08", "jet", 4.1),
    ("2026-03-20", "jet", 4.454), ("2026-11-17", "jet", 3.763),
])
def test_snapshot_matches_source(date, col, source_value):
    from data import SAMPLE_CSV
    df = pd.read_csv(SAMPLE_CSV, index_col=0, parse_dates=True)
    assert df.loc[date, col] == pytest.approx(source_value, abs=5e-4)
