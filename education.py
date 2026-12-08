"""Plain-English teaching content for the Learn tab.

Text and small helper calculations only (no Streamlit), so app.py stays UI-only and the
numbers shown in worked examples are unit-tested.
"""
from __future__ import annotations

from dataclasses import dataclass

GAL_PER_BBL = 42.0


# ------------------------------------------------------------ worked examples
def fuel_bill(annual_gal: float, jet_gal: float) -> float:
    """Annual fuel bill in $ at a jet price in $/gal."""
    return annual_gal * jet_gal


def cost_of_bbl_move(annual_gal: float, move_bbl: float = 1.0) -> float:
    """Extra annual cost of a `move_bbl` $/bbl rise in jet fuel (42 gal = 1 bbl)."""
    return annual_gal / GAL_PER_BBL * move_bbl


def crack_context(crack_bbl) -> dict:
    """Where today's jet crack sits in its own history: median, 10th-90th pct range and percentile rank."""
    import numpy as np

    s = np.asarray(crack_bbl, float)
    s = s[np.isfinite(s)]
    now = s[-1]
    return {"now": float(now), "median": float(np.median(s)), "p10": float(np.percentile(s, 10)),
            "p90": float(np.percentile(s, 90)), "pct_rank": float((s <= now).mean())}


def describe_hedge(structure: str, strikes_gal: list[float], premium: float, hedge_ratio: float,
                   underlying_label: str, basis: float) -> str:
    """One-paragraph plain-English summary of the hedge currently set in the sidebar.

    strikes_gal are in $/gal of the hedge underlying; basis = jet - underlying ($/gal).
    Effective jet prices are strike + basis (+ premium for the protection).
    """
    jet = lambda k: k + basis  # noqa: E731 - strike translated to jet terms
    pct = f"{hedge_ratio:.0%}"
    prem = (f"pay **${premium:.3f}/gal** upfront" if premium > 1e-6
            else f"receive **${-premium:.3f}/gal** upfront" if premium < -1e-6 else "pay roughly nothing upfront")
    if structure == "Swap":
        body = (f"You lock in **${jet(strikes_gal[0]):.2f}/gal** (jet-equivalent). If fuel rises you are paid the "
                f"difference; if it falls you pay the difference. No upfront cost, but no benefit from falling prices.")
    elif structure == "Call (cap)":
        body = (f"You {prem} for insurance: you never pay more than about **${jet(strikes_gal[0]) + premium:.2f}/gal**, "
                f"but still enjoy any fall in prices. Like car insurance — you pay the premium even if nothing happens.")
    elif structure == "Collar":
        body = (f"You {prem}. Your fuel price is kept between about **${jet(strikes_gal[0]) + premium:.2f}** and "
                f"**${jet(strikes_gal[1]) + premium:.2f}/gal**. Selling the floor pays for the cap, so you give up savings "
                f"if prices crash.")
    elif structure == "Three-way collar":
        k1, k2, k3 = strikes_gal
        body = (f"You {prem}. Your price is capped at about **${jet(k2) + premium:.2f}/gal** while jet stays below "
                f"**${jet(k3):.2f}**; above that, protection stops growing and you pay the market price minus about "
                f"${k3 - k2 - premium:.2f} (the ${k3 - k2:.2f} spread less the premium). If jet falls below **${jet(k1):.2f}**, your price stops falling at about "
                f"**${jet(k1) + premium:.2f}/gal**. Cheaper than a collar — and it fails exactly in a price spike.")
    else:
        raise ValueError(f"unknown structure {structure!r}")
    proxy_note = ("" if abs(basis) < 1e-12 and underlying_label.startswith("Jet")
                  else f" The hedge is on **{underlying_label}**, not jet fuel, so these levels assume today's "
                       f"jet-minus-proxy spread of {basis * GAL_PER_BBL:+.1f} $/bbl holds — that's **basis risk**.")
    rest = "" if hedge_ratio >= 1 - 1e-9 else f" The other {1 - hedge_ratio:.0%} is unhedged and pays the market price."
    return (f"**Your current setup:** {pct} of fuel hedged with a {structure.lower()}. "
            f"On the hedged {pct}: {body}{rest}{proxy_note}")


# ------------------------------------------------------------------- content
@dataclass(frozen=True)
class Lesson:
    title: str
    tab: str  # which app tab it explains
    body: str  # markdown
    case: str = ""  # real-world business example (markdown)


LESSONS: list[Lesson] = [
    Lesson(
        "1 · Why airlines hedge fuel at all",
        "All tabs",
        """
Fuel is typically an airline's **first or second biggest cost**, often 20–35% of operating expenses. Ticket prices
are set months ahead and competition makes it hard to pass sudden cost jumps on to passengers.

So an airline is naturally **"short" fuel**: it must buy it in the future, and it loses when prices rise.
Hedging means taking an offsetting financial position that **gains when fuel rises**. The goal is
*predictability* (budgeting, pricing, protecting cash and credit ratings), **not** making a profit or beating the market.

> **Key idea:** a good hedge can lose money. If fuel gets cheaper, the hedge loses but the airline buys
> cheaper fuel. Judge the **net** result, not the hedge on its own.
""",
        """
**Southwest Airlines (1999–2008)** is the classic success story. It hedged a large share of its fuel years ahead
at prices far below where oil ended up, and is widely credited with saving **billions of dollars**. That helped it
stay profitable while rivals lost money as crude climbed toward $147/bbl in 2008.
The flip side: when oil collapsed in late 2008, the same hedges turned into large mark-to-market losses.
""",
    ),
    Lesson(
        "2 · Units: barrels vs gallons",
        "All tabs",
        """
* Crude (Brent, WTI) is quoted in **$ per barrel**. Jet fuel and heating oil are quoted in **$ per gallon**.
* **1 barrel = 42 gallons**, so $/gal = $/bbl ÷ 42 (e.g. $84/bbl crude = $2.00/gal).
* The app converts everything to $/gal internally. Mixing units is the #1 beginner mistake. It makes a hedge
  look 42× too big or too small.
* The **crack spread** is refined product minus crude (e.g. jet − Brent, in $/bbl): the refiner's margin for
  "cracking" crude into fuel.
""",
    ),
    Lesson(
        "3 · The four hedge structures",
        "Payoff Builder",
        """
| Structure | Plain-English analogy | Upfront cost | If fuel ↑ | If fuel ↓ |
|---|---|---|---|---|
| **Swap** | Fixed-rate mortgage: lock one price | None | Protected | Miss out on savings |
| **Call (cap)** | Insurance policy | Premium paid | Protected above the cap | Keep full savings |
| **Collar** | Buy a cap, pay for it by selling a floor | Low / zero | Protected above the cap | Savings stop at the floor |
| **Three-way collar** | Collar plus selling a "super-high" call to cut costs further | Very low | Protected **only up to** the upper strike | Savings stop at the floor |

**How to read the Payoff Builder charts:** the x-axis is the jet price at expiry.
*Net fuel cost* is what you really pay per gallon after the hedge. A flat line means you are protected.
*Breakeven* is the jet price at which the hedge pays back its premium.
""",
        """
**Three-way collars** were popular before 2008 and again before 2022 because they cost almost nothing. When prices
spiked far past the upper strike, airlines found their protection had **run out exactly when they needed it**.
Cheap hedges are cheap because they leave out the scenario you fear most.
""",
    ),
    Lesson(
        "4 · Pricing options: Black-76 and the Greeks",
        "Payoff Builder",
        """
**Black-76** is the standard model for pricing options on futures and forwards. Its key inputs are the futures
price, the strike, time to expiry, interest rates and **volatility** (how much prices swing). More volatility or
more time means a pricier option, just as insurance costs more for riskier drivers and longer policies.

The **Greeks** say how the hedge's value reacts to changes in the market:
* **Delta:** how many gallons the hedge "acts like" right now. A delta of 0.6 means it moves like 60% of a
  swap. Traders use it to know how much they are really hedged today.
* **Gamma:** how fast delta changes. High gamma means the hedge's coverage shifts quickly as prices move.
* **Vega:** the gain or loss if volatility rises by 1 point. Buying protection = long vega, so it gets pricier in a crisis.
""",
        """
Treasury teams use delta to report a **"hedged percentage"** to the CFO. A 50%-hedged airline holding only
out-of-the-money calls might be just 15% hedged on a delta basis today. That matters if prices start rising.
""",
    ),
    Lesson(
        "5 · Proxy hedging and basis risk",
        "Proxy Analyzer",
        """
There is little liquid **jet fuel futures** market, so airlines often hedge with **proxies** that trade heavily:
Brent, WTI, or heating oil (ULSD), which is chemically close to jet. The leftover mismatch is **basis risk**:
jet can move differently from what you hedged.

What the Proxy Analyzer measures:
* **Correlation (ρ):** do the two move together? +1 = perfectly; 0 = unrelated.
* **R² (hedge effectiveness):** the share of jet price variation the proxy explains. R² = 0.85 means 15% of
  the risk is left unhedged. The long-standing accounting rule of thumb (IAS 39 / US GAAP practice) called a hedge
  "highly effective" if it offset 80–125% of the exposure; IFRS 9 dropped the bright line but the idea remains.
* **Minimum-variance hedge ratio h\\* = ρ × σ_jet / σ_proxy:** gallons of proxy per gallon of jet that minimise
  risk. If jet is more volatile than the proxy, you need *more* than 1:1.
* **Contracts needed** = h\\* × gallons hedged ÷ 42,000 gal per contract.
* **Rolling correlation & basis charts:** the relationship is *not stable*. Watch it break in the shaded
  2008, 2020 and 2022 windows.
""",
        """
**2022:** after Russia invaded Ukraine, refined-product supply tightened and the jet crack spread blew out to
record levels (well above $50/bbl at points, versus a typical $15–25). An airline that hedged with **Brent**
was protected against crude rising but **not** against the crack spike, so its "hedged" fuel bill still soared.
Hedging with heating oil would have tracked jet much more closely. That is why the R² comparison matters.
""",
    ),
    Lesson(
        "6 · Value-at-Risk (VaR) and Expected Shortfall",
        "Risk & VaR",
        """
**VaR** answers: *"How much could we lose over a given horizon, in all but the worst X% of cases?"*
A **10-day 95% VaR of $12M** means: in 95 out of 100 ten-day periods, losses should not exceed $12M.
It says **nothing** about how bad the other 5 are.

**Expected Shortfall (ES / CVaR)** fills that gap. It is the *average* loss in that worst 5%, so it is always ≥ VaR.
Regulators (Basel's FRTB rules for banks) moved toward ES for exactly this reason.

Three ways to compute it, all shown side by side:

| Method | How | Strength | Weakness |
|---|---|---|---|
| **Historical** | Replay actual past price moves on today's position | No distribution assumptions; real fat tails | Only knows what already happened |
| **Parametric** | Assume normal returns; VaR = z × σ × position | Fast, easy to explain | Underestimates crashes; ignores option curvature |
| **Monte Carlo** | Simulate thousands of correlated paths (via Cholesky) and fully reprice | Handles options and correlations | Only as good as its assumptions; slower |

If the three methods disagree a lot, that itself is information: usually fat tails or option curvature.
""",
    ),
    Lesson(
        "7 · Three views: unhedged, hedge book, net",
        "Risk & VaR",
        """
* **Unhedged exposure:** risk from future fuel purchases alone.
* **Hedge book MTM:** the current market value of the derivatives (positive = they are an asset).
* **Net position:** the two combined. **This is what actually matters.** A hedge book showing large losses
  alongside a much smaller net risk means the hedge is doing its job.

The gap between unhedged and net VaR is the **risk reduction** the hedge buys you.
""",
    ),
    Lesson(
        "8 · Stress tests: what VaR doesn't see",
        "Risk & VaR",
        """
VaR is built from "normal-ish" days. **Stress tests** ask *"what if a known disaster happened again tomorrow?"*
The app replays the actual 2008, 2020 and 2022 moves and lets you add custom shocks (e.g. proxy −40%,
crack +$20/bbl) to test basis risk separately from price risk.
""",
        """
* **2008:** Brent fell from about $145 to under $40 in roughly six months. Airlines that had locked in high prices
  (e.g. **Cathay Pacific**, which reported multi-billion HK$ fuel-hedge losses that year) suffered huge hedge losses.
* **2020 COVID:** flights were grounded, so many airlines held hedges on **fuel they would never burn**
  (*over-hedging*). The hedge losses were no longer offset by cheaper fuel. Lesson: **volume risk** matters as much
  as price risk, which is why policies cap the hedge ratio (the policy band in the sidebar).
""",
    ),
    Lesson(
        "9 · Margin and liquidity: the cash problem",
        "Risk & VaR",
        """
Derivative counterparties require **collateral** when a hedge is losing money. For an airline that happens when
**fuel prices fall**: the swaps and sold puts lose value, and the airline must post cash (a **margin call**)
*now*, even though the cheaper fuel only saves money *later* as it is burned.

* **CSA threshold:** the loss allowed before collateral is called.
* **Initial margin:** a deposit required up front for exchange-traded hedges.
* **Liquidity-at-Risk (LaR):** a VaR-style estimate of how much cash may be called.
* **Margin headroom** = available liquidity − initial margin − LaR. If it goes negative, a "good" hedge can still
  cause a cash crisis.
""",
        """
**Metallgesellschaft (1993)** is the textbook example. Its US unit hedged long-term fixed-price oil sales with
short-term futures. When oil prices fell, the futures required massive cash margin. The parent company panicked,
unwound the positions, and locked in losses of over $1 billion. The hedge logic was defensible; the **funding
plan was not**. In 2020 airlines faced a milder version: collateral calls just as revenue vanished.
""",
    ),
    Lesson(
        "10 · Limits and backtesting: keeping the model honest",
        "Risk & VaR",
        """
* **Limit monitor (RAG):** risk appetite set by the board, e.g. "net VaR ≤ $15M". 🟢 under 80% used,
  🟡 80–100% (prepare to act), 🔴 breached (must act or escalate).
* **Backtesting:** a 95% VaR *should* be exceeded on about 5% of days. Too many exceptions means the model
  underestimates risk; far too few means it is overly conservative and ties up capital.
* **Kupiec test:** a statistical check on whether the exception count is plausibly 5%. A **p-value below 0.05**
  means "reject the model". With 500 days you'd expect about 25 exceptions; 40 would fail.
""",
    ),
]

GLOSSARY = {
    "Basis": "Jet price minus the hedge instrument's price. Basis risk = that gap changing.",
    "Collar": "Buy a call (cap) and sell a put (floor). Bounds your fuel price in a range.",
    "Crack spread": "Refined product price minus crude price; the refining margin.",
    "Delta": "Sensitivity of hedge value to a $1 move in the underlying; the 'effective' hedged amount.",
    "Expected Shortfall": "Average loss in the worst (1 − confidence) share of outcomes.",
    "Futures": "Exchange-traded contract to buy/sell at a set price on a future date; marked to market daily.",
    "Hedge ratio": "Share of expected fuel use that is hedged (policy), or gallons of proxy per gallon of jet (h*).",
    "Mark-to-market (MTM)": "Valuing a position at today's market prices.",
    "Premium": "Upfront price paid for an option.",
    "Strike": "The price level at which an option starts paying.",
    "Swap": "Exchange a floating fuel price for a fixed one; no upfront cost.",
    "VaR": "Loss not expected to be exceeded at a given confidence over a given horizon.",
    "Volatility": "How much prices swing, annualised; the key driver of option prices.",
}

HOW_TO_USE = """
1. **Sidebar, Steps 1–2:** say how much fuel you need, then pick what to hedge with, the structure, the strikes and
   the share hedged. Step 3 (pricing, risk, limits) is optional. Every tab updates live.
2. **📈 Payoff Builder:** see what you pay per gallon at different jet prices, and what the hedge costs.
3. **🔗 Proxy Analyzer:** check how well your chosen proxy actually tracks jet fuel (basis risk).
4. **🛡️ Risk & VaR:** see how much the hedge cuts risk, what a crisis would do, and whether you can fund the margin calls.
5. **🎓 Learn:** plain-English explanations and real airline stories for every concept.

Hover over any **ⓘ** icon for a short explanation.
"""
