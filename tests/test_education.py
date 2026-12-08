import pytest

import education
import pricing


def test_fuel_math():
    assert education.fuel_bill(1e9, 2.5) == pytest.approx(2.5e9)
    assert education.cost_of_bbl_move(42e6, 1.0) == pytest.approx(1e6)  # 1M bbl x $1


@pytest.mark.parametrize("structure", pricing.STRUCTURES)
def test_describe_every_structure(structure):
    strikes = {"Swap": [2.5], "Call (cap)": [2.8], "Collar": [2.2, 2.8], "Three-way collar": [2.2, 2.8, 3.4]}[structure]
    text = education.describe_hedge(structure, strikes, 0.05, 0.5, "Heating oil (ULSD)", 0.1)
    assert "50%" in text and "basis risk" in text
    # Hand-worked levels in jet terms (basis +0.10, premium +0.05): swap = K + basis; cap/collar top =
    # K + basis + premium; three-way collar: cap 2.80 + 0.10 + 0.05 = 2.95, protection ends at 3.40 + 0.10 = 3.50.
    expected = {"Swap": ["$2.60"], "Call (cap)": ["$2.95"], "Collar": ["$2.35", "$2.95"],
                "Three-way collar": ["$2.95", "$3.50", "$2.35"]}[structure]
    for level in expected:
        assert level in text
    assert "On the hedged 50%" in text and "other 50% is unhedged" in text


def test_no_basis_note_for_jet_hedge():
    text = education.describe_hedge("Swap", [2.5], 0.0, 1.0, "Jet fuel", 0.0)
    assert "basis risk" not in text and "$2.50/gal" in text


def test_unknown_structure_rejected():
    with pytest.raises(ValueError):
        education.describe_hedge("Butterfly", [1.0], 0.0, 0.5, "Jet fuel", 0.0)


def test_lessons_cover_every_tab():
    tabs = {lesson.tab for lesson in education.LESSONS}
    assert {"Payoff Builder", "Proxy Analyzer", "Risk & VaR"} <= tabs
    assert all(lesson.body.strip() for lesson in education.LESSONS)


def test_crack_context():
    c = education.crack_context([10, 20, 30, float("nan"), 40])
    assert c["now"] == 40 and c["median"] == 25 and c["pct_rank"] == 1.0
    assert education.crack_context([30, 10, 20])["pct_rank"] == pytest.approx(2 / 3)


def test_three_way_collar_text_includes_premium_above_top_strike():
    # Critic F11 (2026-12-08, 883fd86). Hand calculation, jet hedge, strikes 3.45 / 4.25 / 5.25,
    # premium 0.05: above 5.25 the hedge pays 5.25 - 4.25 = 1.00, so cost = spot - 1.00 + 0.05,
    # i.e. market price minus 0.95 (at spot 6.00: 5.05).
    text = education.describe_hedge("Three-way collar", [3.45, 4.25, 5.25], 0.05, 0.5, "Jet fuel", 0.0)
    assert "minus about $0.95" in text
    legs = pricing.build_structure("Three-way collar", 3.45, 4.25, 5.25)
    assert float(pricing.net_cost(legs, 6.0, 0.05)) == pytest.approx(6.0 - 0.95)
