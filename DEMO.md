# Demo script: Jet Fuel Hedging Lab

About 8–10 minutes. All numbers are the app's **defaults** on the bundled EIA snapshot `data/fred_2026-12-08.csv`
(prices to 2026-12-01). If you change a setting during the demo, the numbers change. The airline is
**hypothetical**. Backup screenshots are in `screenshots/`.

The three demo questions:
- **Q1:** What problem does the app help with?
- **Q2:** Show the app's functionality through an example or story.
- **Q3:** How do you know the main numbers are right?

| # | Part | Presenter | Answers |
|---|---|---|---|
| 1 | Intro and hedge setup | Daniel | Q1 |
| 2 | Payoff Builder | Tori | Q2 |
| 3 | Proxy Analyzer | Veronica | Q2 |
| 4 | Risk & VaR | Daniel | Q2 |
| 5 | Learn tab | Veronica | Q2 |
| 6 | Conclusion | Daniel | Q3 |

---

## 1. Intro and hedge setup (Daniel, ~1.5 min) · Q1

**The question:**
> "If jet fuel prices spike, how much does a hedge on heating oil, Brent or WTI save an airline, and what risk
> is left: basis, tail and margin?"

- **The problem:** an airline must buy fuel it cannot price in advance. Every \$1/bbl move in jet fuel changes
  the bill for 30M gallons by about \$0.71M.
- **Why it's hard:** there is almost no liquid jet fuel futures market, so airlines hedge with a **proxy**:
  heating oil, Brent or WTI. The hedge moves with the proxy, but the bill moves with jet fuel. That gap is
  **basis risk**.
- **The story** (point at the top cards):
  - a hypothetical airline must buy **30M gallons** over the next **6 months**;
  - jet fuel is **\$3.34/gal** today;
  - jet is **\$20.41/bbl below** heating oil today (the basis card), and that gap can move.
- **Hedge setup** (walk the sidebar, steps 1–3):
  1. Fuel to buy: **30M gal**, over **6 months**.
  2. Hedge with **heating oil**, structure **collar**, **50%** hedged. Put strike **\$3.25**, call strike
     **\$4.20** (\$/gal of heating oil).
  3. Fine-tune is optional: option pricing, risk settings, limits. Leave these closed.
- Data: U.S. EIA daily spot prices via FRED, public domain, 2007 to 2026.

## 2. Payoff Builder (Tori, ~1.5 min) · Q2

- **Read the blue summary box first:** it says the whole result in plain English.
- **Premium:** Black-76 prices the collar at **\$0.145/gal, \$2.18M upfront**.
- **The band:** translated into jet fuel, the price on the hedged 50% stays between **\$2.91 and \$3.86/gal**.
  These are the "Lowest price you pay" and "Highest price you pay" cards.
- **Left chart:** the flat parts of the blue line are the floor and the cap. Below the dashed line, the hedge is
  saving money. Selling the floor pays for part of the cap, so the airline gives up savings if prices crash.
- **Right chart:** the hedge's payoff after the premium. Above zero the hedge pays the airline; below zero the
  airline pays.
- **Hand-off:** "We hedged with heating oil, not jet fuel. Veronica will show why."

## 3. Proxy Analyzer (Veronica, ~1.5 min) · Q2

| Proxy | R² (weekly changes) |
|---|---|
| **Heating oil (ULSD)** | **0.53** |
| Brent | 0.36 |
| WTI | 0.33 |

- **Heating oil wins:** jet fuel and diesel are both middle distillates.
- **Hedge ratio:** minimum-variance **h\* = 0.81**, i.e. 0.81 gal of heating oil per gallon of jet. For the
  hedged 15M gal: 0.81 × 15M ÷ 42,000 gal per contract ≈ **288 contracts**.
- **Basis risk:** even the best proxy leaves **47%** of jet's price variance unhedged, and none passes the
  hedge-accounting test (R² ≥ 0.80). **That is basis risk, in numbers.**
- **Rolling correlation chart:** the relationship broke down in 2008, 2020 and 2022 (shaded).

## 4. Risk & VaR (Daniel, ~2 min) · Q2

- **Net VaR (95%, 10-day): \$11.77M**, 31% lower than unhedged.
  - Say it as: "the loss we won't exceed with 95% confidence over 10 days". It is **not** the maximum loss.
  - Expected Shortfall is **\$15.12M**: the average loss in the worst 5%.
- **2022 jet spike** (stress table):
  - the unhedged bill rises **\$75.8M**;
  - the hedge pays back **\$32.6M**;
  - the net loss is **\$43.2M**.

  Half the fuel was hedged, but the hedge recovered only about 43% of the loss. Protection stops at the cap, and
  jet rose more than heating oil.
- **The twist, the 2008 crash** (red box):
  - prices fall 70% and the fuel bill drops;
  - but the sold put loses money, and the counterparty calls **\$25.9M of collateral plus \$2.9M initial
    margin**;
  - that is more than the **\$25M** of cash available.

  **Hedging lowered the price risk and created a cash risk.** The margin headroom card looks safe because it only
  covers a 10-day, 95% move; the crisis lasts months.

## 5. Learn tab (Veronica, ~1 min) · Q2

- **Purpose:** plain-English explanations for classmates and recruiters. Every number in the other tabs is
  explained here.
- **Worked example: why fuel matters.** For a large airline burning 1 billion gal a year:
  - the fuel bill is **\$3.34B**;
  - a +\$10/bbl move costs **\$238M**;
  - the jet crack over Brent is **\$41.9/bbl**, higher than on 93% of days since 2007 (median \$14).

  A Brent hedge does not cover a rise in that crack.
- **Ten short lessons**, one per concept, each tagged with the tab it explains. Open two:
  - **Lesson 1:** Southwest's hedging success, 1999–2008.
  - **Lesson 9:** Metallgesellschaft (1993), where margin calls on a hedge caused a crisis. That's the same
    cash risk Daniel just showed.

## 6. Conclusion (Daniel, ~1.5 min) · Q3: how we know the numbers are right

**Checked against outside references** (each one is also a test in `tests/`):

| Number | Checked against |
|---|---|
| Black-76 option price | Hull's textbook, Example 18.6 (put = 1.12) |
| Collar payoff, cap and floor | A hand-worked table |
| Hedge ratio, R², correlation | Our own Excel (`SLOPE`, `RSQ`, `CORREL`): matches to 9 decimals (0.8055, 0.5296, 0.7277) |
| Jet fuel data | FRED: all 1,239 days since Dec 2021 match |
| VaR engine | Normal-distribution formulas; the Kupiec test formula by hand |

- **72 automated tests** run on every push (GitHub Actions).
- **AI use**, logged in `AI_LOG.md`:
  - we used Claude Code and Gemini (Antigravity);
  - a critic and an examiner reviewed the app in fresh sessions;
  - we checked each finding and fixed the real ones with tests, e.g. a bought option was wrongly charged margin.
- **Data:** we switched from Yahoo Finance to EIA data because Yahoo's terms restrict redistribution.
- **Limitations:**
  - spot prices stand in for futures;
  - one flat volatility, with no futures curve;
  - the basis is held at today's level in the payoff charts.
- **Close:** answer the question in one sentence. "A heating-oil collar cuts the airline's 10-day risk by about
  a third, but leaves basis risk, losses above the cap, and a cash risk from margin calls."

---

## Likely questions

- **Why heating oil and not Brent?** On weekly changes since 2007 it explains 53% of jet's price variance;
  Brent explains 36%. Both jet and diesel are middle distillates.
- **Is 288 contracts right?** h\* × hedged gallons ÷ 42,000 = 0.8055 × 15M ÷ 42,000 ≈ 288. h\* was checked in Excel.
- **Units?** 42 gal = 1 bbl, and a contract is 42,000 gal. Brent and WTI are converted to \$/gal before any
  comparison. h\* uses weekly \$/gal price changes.
- **Why spot prices if the hedge trades futures?** EIA spot prices are public domain; futures data are not. The
  app states the assumption. The cost is that the gap between spot and the futures contract is ignored.
- **What risk is left after hedging?**
  - basis risk (47% of variance);
  - tail risk above the cap;
  - the unhedged 50%;
  - liquidity risk from margin calls.
- **Where did AI get things wrong?** See `AI_LOG.md` section 2. Examples:
  - the margin bug;
  - a critic number that was wrong (\$4.915 instead of \$5.05);
  - an examiner claim about fork links that we disproved.
