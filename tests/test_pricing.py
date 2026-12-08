import numpy as np
import pytest

import pricing
from pricing import Leg


def test_black76_known_value():
    # ATM, r=0: C = F * (2 N(sigma sqrt(T)/2) - 1)
    assert pricing.black76(100, 100, 1.0, 0.2, 0.0, "call") == pytest.approx(7.9656, abs=1e-4)


@pytest.mark.parametrize("K", [80.0, 100.0, 125.0])
def test_put_call_parity(K):
    F, T, s, r = 100.0, 0.75, 0.35, 0.04
    c = pricing.black76(F, K, T, s, r, "call")
    p = pricing.black76(F, K, T, s, r, "put")
    assert c - p == pytest.approx(np.exp(-r * T) * (F - K), abs=1e-10)


@pytest.mark.parametrize("kind", ["call", "put"])
def test_greeks_match_finite_differences(kind):
    F, K, T, s, r, h = 2.5, 2.6, 0.5, 0.4, 0.03, 1e-4
    g = pricing.black76_greeks(F, K, T, s, r, kind)
    price = lambda f=F, vol=s: pricing.black76(f, K, T, vol, r, kind)
    assert g["delta"] == pytest.approx((price(F + h) - price(F - h)) / (2 * h), rel=1e-5)
    assert g["gamma"] == pytest.approx((price(F + h) - 2 * price() + price(F - h)) / h**2, rel=1e-3)
    assert g["vega"] == pytest.approx((price(vol=s + h) - price(vol=s - h)) / (2 * h) / 100, rel=1e-5)


def test_expiry_is_intrinsic():
    assert pricing.black76(3.0, 2.5, 0.0, 0.3, 0.05, "call") == pytest.approx(0.5)
    assert pricing.black76(3.0, 2.5, 0.0, 0.3, 0.05, "put") == pytest.approx(0.0)


def test_swap_locks_price():
    legs = pricing.build_structure("Swap", 2.5)
    S = np.linspace(1, 5, 50)
    assert np.allclose(pricing.net_cost(legs, S, premium=0.0), 2.5)
    m = pricing.profile_metrics(legs, 0.0)
    assert m["cap"] == pytest.approx(2.5) and m["floor"] == pytest.approx(2.5)
    assert m["breakevens"][0][0] == pytest.approx(2.5, abs=1e-3)


def test_call_cap_and_breakeven():
    legs = pricing.build_structure("Call (cap)", 3.0)
    prem = pricing.upfront_premium(legs, 2.8, 0.5, 0.35, 0.04)
    m = pricing.profile_metrics(legs, prem)
    assert prem > 0
    assert m["cap"] == pytest.approx(3.0 + prem, abs=1e-6)
    assert m["floor"] is None
    assert m["breakevens"][0][0] == pytest.approx(3.0 + prem, abs=1e-3)


def test_collar_is_bounded_with_basis():
    legs = pricing.build_structure("Collar", 2.4, 3.0)
    basis, prem = 0.2, 0.01
    m = pricing.profile_metrics(legs, prem, basis)
    assert m["cap"] == pytest.approx(3.0 + basis + prem, abs=1e-6)
    assert m["floor"] == pytest.approx(2.4 + basis + prem, abs=1e-6)


def test_zero_cost_collar_breakeven_is_a_range():
    legs = pricing.build_structure("Collar", 2.4, 3.0)
    (lo, hi), = pricing.profile_metrics(legs, 0.0)["breakevens"]
    assert lo == pytest.approx(2.4, abs=1e-3) and hi == pytest.approx(3.0, abs=1e-3)


def test_three_way_collar_loses_protection():
    legs = pricing.build_structure("Three-way collar", 2.4, 3.0, 3.6)
    m = pricing.profile_metrics(legs, 0.0)
    assert m["cap"] is None
    assert m["max_payoff"] == pytest.approx(0.6, abs=1e-6)
    assert pricing.net_cost(legs, 5.0, 0.0) == pytest.approx(5.0 - 0.6)
    assert pricing.net_cost(legs, 3.3, 0.0) == pytest.approx(3.0)


def test_invalid_strikes_rejected():
    with pytest.raises(ValueError):
        pricing.build_structure("Collar", 3.0, 2.4)
    with pytest.raises(ValueError):
        Leg("digital", 1.0, 1)


def test_book_greeks_sum_legs():
    legs = pricing.build_structure("Collar", 2.4, 3.0)
    g = pricing.book_greeks(legs, 2.7, 0.5, 0.4, 0.03)
    put = pricing.black76_greeks(2.7, 2.4, 0.5, 0.4, 0.03, "put")
    call = pricing.black76_greeks(2.7, 3.0, 0.5, 0.4, 0.03, "call")
    assert g["delta"] == pytest.approx(call["delta"] - put["delta"])
    assert g["vega"] == pytest.approx(call["vega"] - put["vega"])


# ---------------------------------------------------------- independent numbers
def test_black76_matches_hull_textbook_example():
    # Hull, "Options, Futures, and Other Derivatives", 11th ed. (Pearson, 2021), Ch. 18 "Futures
    # Options and Black's Model", Example 18.6, p. 387: European put futures option on a commodity,
    # F0 = K = 20, T = 4/12, r = 0.09, sigma = 0.25; d1 = 0.07216, N(-d1) = 0.4712, put = 1.12.
    # Confirmed against the textbook by the team on 2026-12-08.
    put = pricing.black76(20.0, 20.0, 4 / 12, 0.25, 0.09, "put")
    assert round(float(put), 2) == 1.12
    # At the money (F = K), put-call parity for futures options makes call = put.
    assert pricing.black76(20.0, 20.0, 4 / 12, 0.25, 0.09, "call") == pytest.approx(put)


# Hand-worked collar, jet fuel hedged with jet (no basis): sell a 2.00 put, buy a 2.50 call,
# net premium 0.05 paid. Net cost = spot - (payoff - premium), all $/gal:
#   spot  payoff                net cost
#   1.50  -(2.00 - 1.50) = -0.50   1.50 + 0.50 + 0.05 = 2.05   (floor: savings given up)
#   2.20   0                       2.20 + 0.05        = 2.25   (inside the band)
#   3.00  +(3.00 - 2.50) = +0.50   3.00 - 0.50 + 0.05 = 2.55   (cap)
@pytest.mark.parametrize("spot, payoff, cost", [(1.50, -0.50, 2.05), (2.20, 0.0, 2.25), (3.00, 0.50, 2.55)])
def test_collar_hand_calculation(spot, payoff, cost):
    legs = pricing.build_structure("Collar", 2.00, 2.50)
    assert float(pricing.book_payoff(legs, spot)) == pytest.approx(payoff)
    assert float(pricing.net_cost(legs, spot, premium=0.05)) == pytest.approx(cost)


def test_collar_hand_calculation_cap_and_floor():
    m = pricing.profile_metrics(pricing.build_structure("Collar", 2.00, 2.50), premium=0.05)
    assert m["floor"] == pytest.approx(2.05, abs=1e-3)
    assert m["cap"] == pytest.approx(2.55, abs=1e-3)


# Critic review 2026-12-08 (commit 7d6ed10), findings 3 and 4.
def test_zero_vol_delta_is_discounted():
    # Identity: at sigma = 0 the price is exp(-rT) * intrinsic, so an in-the-money call's delta is exp(-rT).
    g = pricing.black76_greeks(5.0, 4.0, 1.0, 0.0, 0.10, "call")
    assert float(g["delta"]) == pytest.approx(np.exp(-0.10))
    g = pricing.black76_greeks(3.0, 4.0, 1.0, 0.0, 0.10, "put")
    assert float(g["delta"]) == pytest.approx(-np.exp(-0.10))
    # Finite-difference check of the same slope from the price function.
    h = 1e-4
    fd = (pricing.black76(5.0 + h, 4.0, 1.0, 0.0, 0.10) - pricing.black76(5.0 - h, 4.0, 1.0, 0.0, 0.10)) / (2 * h)
    assert float(fd) == pytest.approx(np.exp(-0.10))


@pytest.mark.parametrize("T, sigma", [(0.0, 0.3), (0.5, 0.0), (0.5, 0.3)])
def test_unknown_option_kind_rejected(T, sigma):
    with pytest.raises(ValueError):
        pricing.black76(4.0, 4.0, T, sigma, 0.04, "banana")
    with pytest.raises(ValueError):
        pricing.black76_greeks(4.0, 4.0, T, sigma, 0.04, "banana")


@pytest.mark.parametrize("strike", [0.0, -1.0])
def test_non_positive_option_strike_rejected(strike):
    with pytest.raises(ValueError):
        pricing.build_structure("Call (cap)", strike)
    with pytest.raises(ValueError):
        pricing.build_structure("Collar", strike, 4.0)
