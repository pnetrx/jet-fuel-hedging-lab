# Critic log: Jet Fuel Hedging Lab

**Reviewer role:** critic (fresh review; the critic did not write the code it reviews).
**Date:** 2026-12-08, before the group demo.
**Version reviewed:** `main` after PR #2 (margin fix, textbook tests, simplified screens).
**Setup used for every number below:** the app's defaults on the bundled data snapshot (prices to 2026-11-17).
30M gal of fuel over 6 months, 50% hedged (15M gal) with a heating-oil collar: sold put 3.45, bought call
4.45 $/gal. Jet $3.763/gal, heating oil $4.048/gal, so the basis (jet minus heating oil) is −$0.285/gal (−$11.95/bbl).

Each finding has a severity, the evidence, and a mitigant: what to fix or what to say in the demo.
Severity: **High** = a number on screen can mislead; **Medium** = the method or the story is weaker than it looks;
**Low** = presentation.

---

## 1. What problem does the app help with?

**The problem it targets.** An airline has to buy fuel it cannot price in advance. At these defaults, every $1/bbl
move in jet fuel changes the cost of 30M gal by about $0.71M. There is almost no liquid jet fuel futures market, so
airlines hedge with heating oil, Brent or WTI. That leaves **basis risk**: the hedge moves with the proxy, but the
bill moves with jet fuel. The app answers three questions in order:

1. What will I pay for fuel under a given hedge? (Payoff Builder)
2. Which proxy tracks jet fuel best, and how many contracts do I need? (Proxy Analyzer)
3. How much can I still lose, in normal markets and in a crisis, and can I fund the margin calls? (Risk & VaR)

**Criticism**

| # | Severity | Finding | Mitigant |
|---|---|---|---|
| 1.1 | Medium | **The problem is never stated in one sentence on screen.** The banner says "design a hedge, check how well it tracks, measure the risk". That describes features, not a question. A first-time viewer does not know which number answers what. | Open the demo with a single question, e.g. *"If jet fuel spikes like it did in 2022, how much does a heating-oil collar save the airline, and what risk does it leave behind?"* Optionally put it in the banner. |
| 1.2 | Medium | **No user decision is made in the app.** It reports numbers but never recommends or compares (e.g. collar vs swap side by side, or 30% vs 70% hedged). The user has to flip settings and remember the previous numbers. | In the demo, compare two settings explicitly (see section 2). Later: a small "compare two hedges" table. |
| 1.3 | Low | **Scope is wider than the question.** Hedge accounting (80–125% test), limits, Kupiec backtest and liquidity-at-risk are desk-level tools that the project brief lists partly as "later ideas". | They are now in collapsed sections. Say in the demo that the core is tabs 1–3's top halves; the rest is extra. |

---

## 2. Demonstrating the app: a story

**Suggested story (about 3 minutes; all numbers are the app's defaults).**

> *SkyWest-style regional airline* (hypothetical) must buy **30 million gallons** of jet fuel over the next **6 months**.
> Jet fuel is **$3.76/gal** today. The CFO's policy is to hedge **half**.
>
> **Step 1, Proxy Analyzer: what do we hedge with?** Jet fuel futures are thin, so we compare proxies on weekly price
> changes since 2007. Heating oil wins clearly: correlation 0.80, **R² 0.64**, versus 0.40 for Brent and 0.34 for WTI.
> The minimum-variance hedge ratio is **h\* = 0.94**: 0.94 gal of heating oil per gallon of jet, so
> 0.94 × 15M gal ÷ 42,000 gal per contract ≈ **337 heating-oil contracts**. Even the best proxy leaves **36% of jet price
> variance unhedged**, and none of the three passes the hedge-accounting R² ≥ 0.80 test. That is basis risk, in numbers.
>
> **Step 2, Payoff Builder: what structure?** A collar: sell a $3.45 put, buy a $4.45 call on heating oil. Black-76
> prices it at **$0.151/gal, $2.27M upfront**. Translated into jet fuel, the airline's price on hedged gallons is held
> between **$3.32 and $4.32/gal**. The summary box at the top says this in plain English.
>
> **Step 3, Risk & VaR: what is left?** 10-day 95% VaR of the net position is **$13.85M**, 27% lower than unhedged;
> Expected Shortfall is $17.77M. Replaying the **2022 jet spike**: the unhedged bill rises **$85.4M**, the hedge pays
> back **$37.9M**, net loss **$47.5M**. Half the fuel was hedged, but the hedge recovered only 44% of the loss
> because protection stops at the cap.
>
> **The twist, the 2008 crash:** prices fall 70%, so the fuel bill drops $79M, but the sold put loses $35.6M and
> the counterparty calls **$28.4M of collateral**, more than the **$25M** of cash available. Hedging lowered the
> price risk and created a cash risk. (This is what hurt real airlines in 2008.)

**Criticism of the demo flow**

| # | Severity | Finding | Mitigant |
|---|---|---|---|
| 2.1 | **High** | **The margin headline contradicts the stress table.** The "Margin headroom" card shows **+$21.96M** (looks safe), while the 2008 row in the stress table shows a **$28.4M** collateral call, above the $25M of cash. The card uses a 10-day, 95% liquidity-at-risk, which is $0 here; the crisis is a months-long move. A viewer will see "safe" and miss the story's best point. | Say it explicitly in the demo (the "twist" above). Fix: add a "worst stress collateral call vs cash" card or a warning when any stress row exceeds cash. |
| 2.2 | Medium | **The default "collar" is not zero-cost** ($2.27M paid). Textbook and airline collars are usually struck so the premium is near zero; a paid collar confuses the "selling the floor pays for the cap" message. | In the demo, either lower the call or raise the put until the premium is about $0 and say so, or explain why this one costs money (the cap is closer to today's price than the floor). |
| 2.3 | Medium | **The user has to translate between three units.** Strikes are typed in $/gal of heating oil (or $/bbl for crude), the payoff charts are in $/gal of jet, and the basis card is in $/bbl. | Keep heating oil (already $/gal) in the demo. Point at the summary box, which does the jet translation. |
| 2.4 | Low | **The header row uses jargon before it is explained** ("Basis: jet − hedge −11.95 $/bbl"). | Let the plain-English summary carry the opening; explain basis at step 1. |
| 2.5 | Low | **Many controls look important but are not part of the story** (CSA threshold, IM %, policy band, Monte Carlo paths). | Leave the sidebar expanders closed during the demo. |

---

## 3. How do we know the main numbers are right?

### What is verified, and how

| Main number | How it was checked | Kind of check |
|---|---|---|
| Black-76 option premium | Matches Hull's textbook example (F = K = 20, T = 4 months, r = 9%, σ = 25%: put = **1.12**). `test_black76_matches_hull_textbook_example` | **Independent** (textbook) |
| Black-76, second check | ATM closed form C = F(2N(σ√T/2) − 1) at r = 0: 7.9656. `test_black76_known_value` | Independent (formula) |
| Collar payoff, effective cap and floor | Hand-worked table: put 2.00, call 2.50, premium 0.05 gives costs 2.05 / 2.25 / 2.55 at spot 1.50 / 2.20 / 3.00. `test_collar_hand_calculation*` | **Independent** (by hand) |
| Default demo cap and floor | By hand: cap = call strike + basis + premium = 4.45 − 0.2845 + 0.1513 = **$4.317**; floor = 3.45 − 0.2845 + 0.1513 = **$3.317**. The app shows $4.32 and $3.32. | Independent (by hand, this review) |
| 2022 stress, unhedged loss | By hand: 30M gal × 75.7% × $3.763 ≈ **$85.5M**; the app shows $85.4M (rounding). | Independent (by hand, this review) |
| Greeks (delta, gamma, vega) | Compared with finite differences of the price. `test_greeks_match_finite_differences` | Internal consistency |
| Put-call parity | Call − put = discounted (F − K) at several strikes. `test_put_call_parity` | No-arbitrage |
| Kupiec backtest statistic | Matches the LR formula computed by hand for 15 breaches in 250 days. `test_kupiec` | Independent (formula) |
| VaR / ES engine | On 400,000 standard normal draws, VaR and ES match the normal-distribution formulas. `test_var_es_normal_sample` | Independent (theory) |
| Monte Carlo correlation | The Cholesky draws recover the input covariance. `test_cholesky_recovers_covariance` | Internal consistency |
| Hedge sanity | A jet swap on jet fuel removes all risk; a hedge lowers VaR; a bought cap posts no margin. | Sanity / economic |

All 52 tests pass (`pytest`).

### What is not verified (criticism)

| # | Severity | Finding | Mitigant |
|---|---|---|---|
| 3.1 | **High** | **The hedge ratio, R² and correlation are not checked against an outside tool.** These drive "best proxy" and "337 contracts", the core of tab 2. Tests only check they run. | Before the demo, export weekly jet and heating-oil prices from `data/sample_prices.csv`, take weekly differences, and run Excel `=SLOPE()`, `=RSQ()` and `=CORREL()`. They should give about 0.94 (h\* uses ρ·σ ratio, equal to the OLS slope), 0.64 and 0.80. Add the result as a test. |
| 3.2 | **High** | **The data snapshot itself has not been checked against its source**, and it contains **futures roll jumps**. Heating oil "moved" 19.7% on 2015-03-02, a front-month contract roll, not a market move. These jumps inflate volatility, VaR and the default implied vol. | Check 3–4 dates in the CSV against FRED (jet fuel) and the exchange settlement. Say in the demo that front-month continuous prices contain roll gaps. Later: use back-adjusted futures or drop roll dates. |
| 3.3 | Medium | **The default implied vol is 59%**, the trailing 1-year realised vol of heating oil in this data. That is high for heating oil (roll jumps and 2025–26 moves inflate it), so premiums, and therefore cap and floor, are likely overstated. | In the demo, set implied vol to a quoted level (e.g. from CME or a class source) and note the change. Show that the premium falls. |
| 3.4 | Medium | **No VaR number is checked against an independent calculation.** The three methods are compared with each other, but Monte Carlo and Parametric share the same normal-distribution assumptions, so their agreement proves little. | Hand-check Parametric VaR for a jet-fuel swap in Excel: VaR = 1.645 × σ(10-day $ P&L). Say that Historical is the only method with different assumptions. |
| 3.5 | Medium | **Options up to 24 months are priced off the front-month futures**, not a futures contract that expires with the hedge. | State it as a limitation; or cap the expiry slider at 3 months. |
| 3.6 | Low | **The "80–125% test" label is imprecise.** The code runs the regression test (R² ≥ 0.80, slope 0.80–1.25); "80–125%" usually names the dollar-offset test. | Rename the column to "Regression effectiveness test". |
| 3.7 | Low | **The Kupiec backtest tests a different model** (1-day, delta-only) from the headline VaR (10-day Monte Carlo). | Label the backtest as "1-day delta VaR". |

---

## Likely examiner questions, with honest answers

- **"Why heating oil and not Brent?"** On weekly changes since 2007, heating oil explains 64% of jet price variance,
  Brent 40%. Jet fuel and heating oil are both middle distillates.
- **"Is 337 contracts right?"** h\* × hedged gallons ÷ 42,000 = 0.943 × 15M ÷ 42,000 ≈ 337. The h\* itself should be
  confirmed in Excel (finding 3.1).
- **"Why does the hedge recover only 44% of the 2022 loss when half the fuel is hedged?"** The collar's protection stops
  at the cap, and the jet crack widened, so jet rose more than heating oil.
- **"Where did AI help, and where did it get things wrong?"** See `AI_LOG.md`: the margin bug on bought options was
  found in review and fixed with tests.

## Summary

| Area | Verdict |
|---|---|
| Problem | Real and well chosen (basis risk is the core of airline hedging), but not stated as one question on screen. |
| Demo | A strong story exists in the default numbers, especially the 2008 margin twist, but the headline margin card hides it. |
| Verification | Option pricing and payoffs are independently checked. The proxy statistics, the data and the VaR level are not yet. |

**Top three before the demo:** (1) confirm h\*, R² and ρ in Excel (3.1); (2) say out loud the margin contradiction
and the roll jumps (2.1, 3.2); (3) lead with the one-sentence question (1.1).
