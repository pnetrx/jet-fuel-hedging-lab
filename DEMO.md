# Demo script: Jet Fuel Hedging Lab

About 8 minutes. All numbers are the app's **defaults** on the bundled EIA snapshot `data/fred_2026-12-08.csv`
(prices to 2026-12-01). If you change a setting during the demo, the numbers change. The airline is
**hypothetical**. Backup screenshots are in `screenshots/`.

The split below is a suggestion; swap parts as you like. Every member must present.

---

## 1. The question (Daniel, ~1 min)

> "If jet fuel prices spike, how much does a hedge on heating oil, Brent or WTI save an airline, and what
> risk is left: basis, tail and margin?"

- An airline must buy **30M gallons** of jet fuel over the next **6 months**. Jet fuel is **\$3.34/gal** today.
  Every \$1/bbl move changes that bill by about \$0.71M.
- There is almost no liquid jet fuel futures market, so airlines hedge with a **proxy**. The hedge moves with
  the proxy, but the bill moves with jet fuel. The gap is **basis risk**: today jet is **\$20.41/bbl below**
  heating oil.
- Data: U.S. EIA daily spot prices via FRED, public domain, 2007 to 2026.

## 2. Proxy Analyzer: what do we hedge with? (Daniel, ~2 min)

| Proxy | R² (weekly changes) |
|---|---|
| **Heating oil (ULSD)** | **0.53** |
| Brent | 0.36 |
| WTI | 0.33 |

- Heating oil wins: jet fuel and diesel are both middle distillates.
- Minimum-variance hedge ratio **h\* = 0.81**: 0.81 gal of heating oil per gallon of jet. Hedging half
  (15M gal): 0.81 × 15M ÷ 42,000 gal per contract ≈ **288 contracts**.
- Even the best proxy leaves **47%** of jet's price variance unhedged, and none passes the hedge-accounting
  test (R² ≥ 0.80). **That is basis risk, in numbers.**
- **How we know it's right:** we recomputed h\*, R² and ρ in Excel (`SLOPE`, `RSQ`, `CORREL`) from the same
  data. They match the app to 9 decimals (0.8055, 0.5296, 0.7277), and a test locks that in.
- Point at the rolling correlation chart: the relationship broke down in 2008, 2020 and 2022.

## 3. Payoff Builder: what structure? (Veronica, ~2 min)

- Structure: **collar** on heating oil. Sell a **\$3.25 put**, buy a **\$4.20 call**.
- Black-76 premium: **\$0.145/gal, \$2.18M upfront**.
- Translated into jet fuel, the price on hedged gallons stays between **\$2.91 and \$3.86/gal**. Read the blue
  summary box: it says this in plain English.
- Chart: the flat parts of the blue line are the cap and the floor. Selling the floor pays for part of the cap,
  so the airline gives up savings if prices crash.
- **How we know it's right:** Black-76 matches Hull's textbook (Example 18.6, put = 1.12); a hand-worked
  collar table is a test; put-call parity holds.
- Optional: show the Learn tab for the plain-English guide.

## 4. Risk & VaR: what risk is left? (Tori, ~2 min)

- **Net VaR (95%, 10-day): \$11.77M**, 31% lower than unhedged. Expected Shortfall **\$15.12M** (the average
  loss in the worst 5%).
- **2022 jet spike** (stress table): the unhedged bill rises **\$75.8M**, the hedge pays back **\$32.6M**, net
  loss **\$43.2M**. Half the fuel was hedged, but the hedge recovered only about 43% of the loss, because
  protection stops at the cap and jet rose more than heating oil.
- **The twist, the 2008 crash:** prices fall 70%. The fuel bill drops, but the sold put loses money and the
  counterparty calls **\$25.9M of collateral plus \$2.9M initial margin**, more than the **\$25M** of cash
  available (red box). **Hedging lowered the price risk and created a cash risk.**
- The margin headroom card looks safe because it only covers a 10-day, 95% move; the crisis lasts months.

## 5. AI use and verification (everyone, ~1 min)

- We used Claude Code and Gemini (Antigravity); every use is logged in `AI_LOG.md`.
- A critic and an examiner reviewed the app in fresh sessions. Their findings were checked, and the real ones
  were fixed with tests. Example: a bought option was wrongly charged margin.
- We checked the main numbers outside the app:
  - Excel for the hedge ratio;
  - Hull for Black-76;
  - FRED for the jet fuel data (all 1,239 dates since Dec 2021 match).
- We switched from Yahoo Finance to EIA data because Yahoo's terms restrict redistribution.

---

## Likely questions

- **Why heating oil and not Brent?** On weekly changes since 2007 it explains 53% of jet's price variance;
  Brent explains 36%. Both jet and diesel are middle distillates.
- **Is 288 contracts right?** h\* × hedged gallons ÷ 42,000 = 0.8055 × 15M ÷ 42,000 ≈ 288. h\* was checked in Excel.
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
