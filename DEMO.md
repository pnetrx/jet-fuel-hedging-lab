# Demo script: Jet Fuel Hedging Lab (about 6 minutes)

All numbers are the app's **defaults** on the bundled EIA snapshot `data/fred_2026-12-08.csv` (prices to
2026-12-01). If you change a setting during the demo, the numbers change. The airline is **hypothetical**.
Backup screenshots are in `screenshots/`.

| # | Part | Presenter | Time | Answers |
|---|---|---|---|---|
| 1 | Intro and hedge setup | Daniel | 1 min | Q1: what problem does the app help with? |
| 2 | Payoff Builder | Tori | 1 min | Q2: the story |
| 3 | Proxy Analyzer | Veronica | 1 min | Q2 |
| 4 | Risk & VaR | Daniel | 1.5 min | Q2 |
| 5 | Learn tab | Veronica | 0.5 min | Q2 |
| 6 | Conclusion | Daniel | 1 min | Q3: how do we know the numbers are right? |

---

## 1. Intro and hedge setup (Daniel, 1 min)

> "If jet fuel prices spike, how much does a hedge on heating oil, Brent or WTI save an airline, and what risk
> is left?"

- Airlines can't buy liquid jet fuel futures, so they hedge with a **proxy**. The hedge follows the proxy, but
  the fuel bill follows jet. That gap is **basis risk**.
- **Our airline** (hypothetical): buys **30M gallons** over **6 months**; jet is **\$3.34/gal** today.
- **Sidebar setup:** hedge **50%** with a **heating-oil collar**: sell a \$3.25 put, buy a \$4.20 call.

## 2. Payoff Builder (Tori, 1 min)

- **Blue summary box:** it says the result in plain English.
- **Cost:** Black-76 prices the collar at **\$2.18M upfront** (\$0.145/gal).
- **Protection:** the price on hedged fuel stays between **\$2.91 and \$3.86/gal**. The flat parts of the chart
  are the floor and the cap.
- **Hand-off:** "Why heating oil and not jet fuel? Veronica."

## 3. Proxy Analyzer (Veronica, 1 min)

- **Heating oil tracks jet best:** R² **0.53**, against 0.36 for Brent and 0.33 for WTI.
- **Hedge ratio h\* = 0.81**, so we need about **288 contracts** (0.81 × 15M gal ÷ 42,000 gal per contract).
- **Basis risk:** even the best proxy leaves **47%** of jet's price moves unhedged. Point at the 2008, 2020 and
  2022 dips in the correlation chart.

## 4. Risk & VaR (Daniel, 1.5 min)

- **Net VaR: \$11.77M**, 31% lower than unhedged. That's the 10-day loss we won't exceed with 95% confidence;
  it is **not** the maximum loss.
- **2022 spike:** fuel costs rise **\$75.8M**, the hedge pays back **\$32.6M**, net loss **\$43.2M**. The
  protection stops at the cap.
- **The twist, 2008:** prices crash, so fuel is cheaper. But the sold put triggers **\$25.9M of collateral plus
  \$2.9M margin**, more than the **\$25M** of cash (red box). **The hedge traded price risk for cash risk.**

## 5. Learn tab (Veronica, 0.5 min)

- Ten plain-English lessons, one per concept, with real cases. Open **Lesson 9, Metallgesellschaft**: a hedge
  whose margin calls caused a crisis, the same cash risk Daniel just showed.

## 6. Conclusion (Daniel, 1 min)

- **The numbers are checked against outside sources:**
  - option prices against **Hull's textbook**;
  - the hedge ratio, R² and correlation against **our own Excel**, matching to 9 decimals;
  - jet fuel prices against **FRED**.
- All of these are among **72 automated tests**.
- **AI use** is logged in `AI_LOG.md`: a critic and an examiner reviewed the app, and we fixed the real issues
  with tests. The data is public-domain **EIA** data.
- **Answer:** "A heating-oil collar cuts the airline's risk by about a third, but leaves basis risk, losses above
  the cap, and cash risk from margin calls."

---

## If asked

- **Why heating oil?** It explains 53% of jet's weekly price moves, against 36% for Brent. Jet fuel and diesel
  are both middle distillates.
- **Is 288 contracts right?** 0.8055 × 15M ÷ 42,000 ≈ 288. h\* was checked in Excel.
- **Units?** 42 gal = 1 bbl, and a contract is 42,000 gal. Brent and WTI are converted to \$/gal before any
  comparison. h\* uses weekly \$/gal price changes.
- **Expected Shortfall?** \$15.12M: the average loss in the worst 5% of 10-day periods.
- **Why spot prices if the hedge trades futures?** EIA spot data are public domain; futures data are not. The
  app states the assumption.
- **What risk is left?**
  - basis risk (47% of variance);
  - losses above the cap;
  - the unhedged 50%;
  - margin calls.
- **Where did AI get things wrong?** See `AI_LOG.md` section 2. Examples:
  - a margin bug on bought options;
  - a wrong critic number;
  - an examiner claim about fork links that we disproved.
