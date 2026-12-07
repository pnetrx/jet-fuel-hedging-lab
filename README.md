# Jet Fuel Hedging Lab

A Streamlit app for analysing airline jet fuel hedges: payoff design, proxy (basis) risk, and VaR.

**Live app:** https://torib844-jet-fuel-hedging-lab-app-5nbelm.streamlit.app

## Run locally

Needs Python 3.10–3.13. From the project folder, one command does everything (creates `.venv`, installs the
requirements, starts the app at http://localhost:8501):

```bash
bash run.sh        # Mac / Linux
run.bat            # Windows
```

It always uses the project's own `.venv`, so an older Streamlit from Anaconda or a global install can't get in the
way. Tests: `.venv/bin/python -m pytest` (Windows: `.venv\Scripts\python -m pytest`).

By default the app uses the dated snapshot in `data/sample_prices.csv`, so every run shows the same numbers.
Switch "Download live data" on in the sidebar for the latest FRED / Yahoo Finance prices; if the download
fails, the app falls back to the snapshot.

## Deploy (Streamlit Community Cloud)

Push the repo to GitHub, go to share.streamlit.io → **Create app**, pick the repo and branch, set the main file
to `app.py`, and deploy. The resulting `*.streamlit.app` URL is the app link.

## Tabs

1. **Payoff Builder** — swap, call (cap), collar, three-way collar on jet fuel or a proxy (heating oil, Brent, WTI).
   Black-76 premiums and Greeks, net fuel cost vs spot, breakevens, effective cap/floor, delta-hedged % of exposure.
2. **Proxy Analyzer** — jet vs Brent / WTI / heating oil: rolling correlation, regression R²,
   minimum-variance hedge ratio h* = ρ·σ_jet/σ_proxy, contracts needed, the classic 80–125% hedge-accounting
   effectiveness test, basis chart with 2008 / 2020 / 2022 shaded.
3. **Risk & VaR** — Historical, Parametric (delta-normal) and Monte Carlo (Cholesky) VaR + Expected Shortfall for the
   unhedged exposure, the hedge book and the net position; stress tests; margin / liquidity-at-risk;
   RAG limit monitor; Kupiec backtest comparing 250-day historical vs EWMA (λ = 0.94) VaR; correlation heatmap.
4. **Learn** — plain-English guide for students: every concept in the app, a live worked example, a summary of the
   hedge currently set in the sidebar, real airline cases (Southwest, 2008, 2020 over-hedging, 2022 crack spike,
   Metallgesellschaft) and a glossary.

## Layout

| File | Purpose |
|---|---|
| `app.py` | Streamlit UI only |
| `data.py` | Loads FRED jet fuel (DJFUELUSGULF) + yfinance BZ=F, CL=F, HO=F; falls back to `data/sample_prices.csv`, then synthetic data |
| `pricing.py` | Black-76, Greeks, structure payoffs, cap/floor/breakeven analytics |
| `proxy.py` | Hedge ratios, regressions, rolling correlation, basis |
| `risk.py` | VaR/ES, stress, margin/LaR, limits, Kupiec backtest |
| `education.py` | Learn-tab text and worked-example helpers |
| `.streamlit/config.toml` | Colour theme |
| `run.sh` / `run.bat` | One-command launchers |
| `tests/` | Unit tests, including Hull's Black-76 example and a hand-worked collar |
| `AI_LOG.md` | How AI was used, what the review found, what was fixed |

Refresh the bundled fallback CSV with `python data.py`.

## Conventions & simplifications

- Jet and heating oil are quoted in $/gal, crude in $/bbl; everything is converted to $/gal internally (42 gal = 1 bbl).
- The airline is short fuel: P&L of the unhedged exposure is −volume × Δjet.
- Margin follows the hedge book's value: collateral is called only when the book is a liability beyond the CSA threshold, and initial margin is charged only on swaps and sold options. A bought cap never posts margin.
- The front-month futures price stands in for the forward; one flat implied vol for all strikes (no skew).
- Hedge ratios use $/gal price changes (weekly by default to avoid spot vs settlement timing mismatch).
- Stress tests are instantaneous; custom shocks move the hedge underlying and keep today's basis plus a crack shock.
- The backtest uses the current position's deltas against the last 500 days of realised moves; EWMA VaR assumes
  zero mean and normal shocks scaled by the RiskMetrics volatility.
