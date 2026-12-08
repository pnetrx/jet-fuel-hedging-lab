@AGENTS.md

> Claude Code reads this file; other agents read `AGENTS.md`. The team rules live in AGENTS.md
> (imported above) and the grading criteria in RUBRIC.md. This file keeps the original project brief.

# Jet Fuel Hedging App — Project Brief

## Goal
Build a Streamlit app for jet fuel hedging analysis. Run with `streamlit run app.py`.

## Background
- Jet fuel has little liquid futures market, so airlines hedge with proxies: Brent, WTI, heating oil (ULSD), ICE gasoil. This creates **basis risk**.
- Instruments: swaps, call options, collars, three-way collars.
- Units: jet fuel in $/gal, crude in $/bbl (42 gal = 1 bbl). Convert consistently.

## MVP scope: three tabs

### Tab 1: Payoff Builder
- Sidebar: structure (swap / call / collar / three-way collar), strikes, premiums, volume.
- Plotly chart: hedge payoff and net fuel cost vs spot price.
- Show breakevens, effective cap/floor, upfront premium.
- Black-76 pricing for option premiums + Greeks (delta, gamma, vega).

### Tab 2: Proxy Analyzer
- Historical jet fuel vs Brent, WTI, heating oil.
- Per proxy: rolling correlation, regression R², minimum-variance hedge ratio
  h* = rho * sigma_jet / sigma_proxy, number of contracts needed.
- Basis/spread chart highlighting 2008, 2020, 2022.

### Tab 3: Risk & VaR
- VaR methods side by side: Historical, Parametric (variance-covariance), Monte Carlo (correlated paths via Cholesky).
- Confidence level (95/99%) and horizon (1d / 10d / 1m) controls.
- Expected Shortfall (CVaR) alongside VaR.
- Three views: unhedged fuel exposure, hedge book MTM, net position.
- Stress tests: 2008, 2020 COVID crash, 2022 spike, plus custom shocks (e.g. Brent -40%, crack +$20).
- Margin / liquidity-at-risk (collateral calls when prices fall).
- Limit monitoring (red/amber/green), VaR backtest (Kupiec test).
- Layout: st.metric row (VaR, CVaR, MTM, margin headroom), loss histogram with VaR/CVaR lines, stress table, correlation heatmap.

## Later ideas (not MVP)
- Historical strategy backtester.
- Layered hedge program planner (24-month ladder, policy bands, heatmap).
- Airline P&L sensitivity (fuel cost per ASM, EBIT per $1/bbl).
- Hedge accounting (IFRS 9 / ASC 815 effectiveness tests), counterparty exposure.

## Data
- Jet fuel: FRED / EIA U.S. Gulf Coast kerosene-type jet fuel spot price.
- Proxies via yfinance: BZ=F (Brent), CL=F (WTI), HO=F (heating oil, $/gal).
- Fall back to a bundled sample CSV or synthetic data if downloads fail.
- **Update 2026-12-08:** the proxies now come from U.S. EIA spot prices via FRED (DCOILBRENTEU, DCOILWTICO,
  DDFUELNYH), not yfinance, because Yahoo's terms restrict redistribution. See the README's Data section.

## Stack and conventions
- streamlit, pandas, numpy, plotly, scipy, statsmodels (yfinance dropped 2026-12-08).
- Assumptions in the sidebar, modules in `st.tabs`, `@st.cache_data` on data loads.
- Keep pricing/risk math in separate modules (e.g. `pricing.py`, `risk.py`, `data.py`) with unit tests, and keep `app.py` for UI only.
- Include `requirements.txt` and a short README.
