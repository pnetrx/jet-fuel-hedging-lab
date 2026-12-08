# Jet Fuel Hedging Lab

MSF 8615 Derivatives, Villanova University · Team: see [Team contributions](#team-contributions)

**Live app:** https://jet-fuel-hedging-lab-yed7cvgwtbameh5mgwmhji.streamlit.app/

## The question
If jet fuel prices spike, how much does a hedge save an airline, and what risk does it leave behind?
Jet fuel has almost no liquid futures market, so airlines hedge with proxies (heating oil, Brent, WTI).
The app shows (1) what the airline pays for fuel under a swap, cap, collar or three-way collar,
(2) which proxy tracks jet fuel best and how many contracts are needed, and (3) the risk left after
hedging: basis risk, VaR and Expected Shortfall, crisis stress tests, and margin calls.

## Inputs and outputs
- **Inputs (sidebar):** fuel to buy (million gal) and the hedge period; the hedge instrument (heating
  oil, Brent, WTI or jet fuel itself); the structure and its strikes (in the instrument's own unit);
  the share of fuel hedged. Optional: implied volatility and rate, VaR confidence and horizon, limits.
- **Outputs:** upfront premium (\$/gal and \$ total); effective cap and floor on the jet price (\$/gal);
  net fuel cost vs jet price chart; per proxy: correlation, R², hedge ratio h\* and contracts needed;
  VaR and Expected Shortfall (\$) by method for the unhedged exposure, the hedge book and the net
  position; stress-test P&L and collateral calls (\$M).

## Tabs

**Payoff Builder** — Design a hedge structure (swap, call cap, collar, or three-way collar) and see the net fuel cost vs. spot price. Uses Black-76 pricing for option premiums and Greeks (delta, gamma, vega), and shows breakevens and the effective cap/floor on your exposure.

**Proxy Analyzer** — Jet fuel has no liquid futures market, so airlines hedge with proxies: Brent, WTI, or heating oil. This tab shows rolling correlation, R², and the minimum-variance hedge ratio (h* = ρ·σ_jet/σ_proxy) for each proxy, plus contracts needed and a basis chart with 2008, 2020, and 2022 highlighted.

**Risk & VaR** — Compare three VaR methods side by side (Historical, Parametric delta-normal, and Monte Carlo via Cholesky) for the unhedged exposure, hedge book, and net position. Includes stress tests, margin/liquidity-at-risk, a RAG limit monitor, and a Kupiec backtest.

**Learn** — Plain-English explanations of every concept in the app, a live worked example based on the current sidebar settings, real airline case studies (Southwest, 2008 crash, 2020 over-hedging, 2022 crack spike), and a glossary.

## Data
| File in `data/` | Source | Date and time saved | Terms of use: can it be public? |
|---|---|---|---|
| `fred_2026-12-08.csv` | U.S. Energy Information Administration (EIA) daily spot prices, downloaded from FRED: jet fuel DJFUELUSGULF (U.S. Gulf Coast kerosene-type, \$/gal); Brent DCOILBRENTEU (Europe Brent spot FOB, \$/bbl); WTI DCOILWTICO (Cushing spot, \$/bbl); heating oil DDFUELNYH (New York Harbor ultra-low-sulfur No. 2 diesel spot, \$/gal, the grade the NYMEX heating oil futures deliver) | Downloaded 2026-12-08 (FRED data to 2026-12-01); daily prices 2007-07-30 to 2026-12-01, 4,748 days | Yes. EIA's "Copyrights and Reuse" page (eia.gov/about/copyrights_reuse.php, checked by the team 2026-12-08): "U.S. government publications are in the public domain and are not subject to copyright protection. You may use and/or distribute any of our data". EIA asks for an acknowledgment with the publication date; the app shows "Source: U.S. Energy Information Administration (Dec 2026), via FRED". Replaces `sample_prices.csv`, whose Brent, WTI and heating oil came from Yahoo Finance; that file is removed but remains in the git history. |

- **Observed:** all prices in the CSV. **Transformations:** inner join on dates present in all four series;
  crude converted to \$/gal (÷ 42); weekly resampling (Friday close) on the Proxy tab.
- **Assumed:** implied volatility (default = trailing 1-year realised vol), risk-free rate (4%), the
  **spot price as the forward** (the hedge trades futures, but the data are spot prices), margin threshold and initial margin %, cash available.
- **Scenarios (hypothetical, labelled in the app):** custom stress shocks; historical stress windows
  replay real 2008, 2020 and 2022 moves on today's position.
- If downloads fail and the CSV is missing, the app falls back to **synthetic** data and says so on screen.
- **Checked against the source (team, 2026-12-08):** jet fuel matches the team's own FRED DJFUELUSGULF
  download exactly on all 1,239 dates from 2021-12-01 to 2026-11-17 (sample dates in
  `test_snapshot_matches_source`). Not yet checked by the team: Brent, WTI and heating oil in this snapshot.
- Spot prices have **no futures roll jumps** (the earlier Yahoo front-month data had them, e.g. heating oil
  on 2015-03-02).

## Method
- **Units:** jet and heating oil in \$/gal, crude in \$/bbl; everything converted to \$/gal (42 gal = 1 bbl).
- **Option premiums:** Black-76 on futures (Hull, Black's model for futures options), one flat volatility.
- **Payoffs and net cost:** net jet cost = jet spot − (hedge payoff − premium), with the hedge payoff
  evaluated at jet spot minus today's basis (basis held constant).
- **Proxy hedge ratio:** minimum-variance h\* = ρ · σ_jet / σ_proxy on weekly \$/gal price changes;
  R² from the OLS regression of jet changes on proxy changes; contracts = h\* × hedged gal ÷ 42,000.
- **VaR and Expected Shortfall:** Historical (overlapping horizon returns, full Black-76 revaluation),
  Parametric (delta-normal), Monte Carlo (correlated normal paths via Cholesky, full revaluation).
- **Stress and margin:** instantaneous shocks; collateral is called when the hedge book is a liability
  to the airline beyond the CSA threshold; initial margin only on swaps and sold options.
- **Backtest:** Kupiec proportion-of-failures test on 1-day delta VaR (historical 250-day and EWMA λ = 0.94).

## Conventions & simplifications

- Jet and heating oil are quoted in $/gal, crude in $/bbl; everything is converted to $/gal internally (42 gal = 1 bbl).
- The airline is short fuel: P&L of the unhedged exposure is −volume × Δjet.
- Margin follows the hedge book's value: collateral is called only when the book is a liability beyond the CSA threshold, and initial margin is charged only on swaps and sold options. A bought cap never posts margin.
- The front-month futures price stands in for the forward; one flat implied vol for all strikes (no skew).
- Hedge ratios use $/gal price changes (weekly by default to avoid spot vs settlement timing mismatch).
- Stress tests are instantaneous; custom shocks move the hedge underlying and keep today's basis plus a crack shock.
- The backtest uses the current position's deltas against the last 500 days of realised moves; EWMA VaR assumes
  zero mean and normal shocks scaled by the RiskMetrics volatility.

## Tests
Run `pytest` (72 tests; also run by GitHub Actions on every push). Independent references:
- `tests/test_pricing.py`
  - Black-76 vs Hull (11th ed., 2021), Example 18.6, p. 387: F = K = 20, T = 4 months, r = 9%,
    σ = 25%, put = 1.12. The app gives 1.1166.
  - Black-76 vs the at-the-money closed form at r = 0 (7.9656).
  - Hand-worked collar (sold 2.00 put, bought 2.50 call, \$0.05 premium): net cost 2.05 / 2.25 / 2.55
    at spot 1.50 / 2.20 / 3.00; floor 2.05, cap 2.55.
  - Put-call parity; Greeks vs finite differences; payoffs at expiry; invalid strikes rejected.
- `tests/test_risk.py`: VaR and ES of a normal sample vs the normal formulas; Cholesky recovers the
  covariance; Kupiec LR vs the formula by hand; a jet swap on jet removes all risk; bought options post
  no margin; the backtest uses only past data.
- `tests/test_app.py`: the page runs headlessly with defaults and with a sample shorter than the rolling window.
- `tests/test_proxy_data.py`: hedge ratio recovers a known beta and intercept on simulated data; unit
  conversion; negative WTI price handled, and the data itself shows it is the only non-positive price
  (WTI spot −\$36.98/bbl on 2020-04-20); the synthetic-data label says why it was used.
- `test_heating_oil_hedge_stats_match_plain_formulas`: h\*, R² and correlation for heating oil on the
  real weekly data (1,008 changes) match plain cov/var formulas.
- `test_heating_oil_hedge_stats_match_team_excel_check`: the same statistics match the team's Excel
  `SLOPE`, `RSQ` and `CORREL` on the EIA snapshot (0.8055, 0.5296, 0.7277), checked 2026-12-08.
- **Not yet independently checked:** Brent and WTI hedge statistics (same code, not recomputed in Excel); Brent, WTI and heating
  oil prices against EIA; jet before 2021-12; any VaR level against an outside calculation. See `AI_LOG.md`.

## How to run

Needs Python 3.10–3.13. From the project folder, one command does everything (creates `.venv`, installs the
requirements, starts the app at http://localhost:8501):

```bash
bash run.sh        # Mac / Linux
run.bat            # Windows
```

It always uses the project's own `.venv`, so an older Streamlit from Anaconda or a global install can't get in the
way. Tests: `.venv/bin/python -m pytest` (Windows: `.venv\Scripts\python -m pytest`).

By default the app uses the dated snapshot in `data/fred_2026-12-08.csv`, so every run shows the same numbers.
Switch "Download live data" on in the sidebar for the latest EIA spot prices from FRED; if the download
fails, the app falls back to the snapshot.

## Deploy (Streamlit Community Cloud)

Push the repo to GitHub, go to share.streamlit.io → **Create app**, pick the repo and branch, set the main file
to `app.py`, and deploy. The resulting `*.streamlit.app` URL is the app link.

## Layout

| File | Purpose |
|---|---|
| `app.py` | Streamlit UI only |
| `data.py` | Loads EIA spot prices from FRED (DJFUELUSGULF, DCOILBRENTEU, DCOILWTICO, DDFUELNYH); falls back to the dated snapshot in `data/`, then synthetic data |
| `pricing.py` | Black-76, Greeks, structure payoffs, cap/floor/breakeven analytics |
| `proxy.py` | Hedge ratios, regressions, rolling correlation, basis |
| `risk.py` | VaR/ES, stress, margin/LaR, limits, Kupiec backtest |
| `education.py` | Learn-tab text and worked-example helpers |
| `.streamlit/config.toml` | Colour theme |
| `run.sh` / `run.bat` | One-command launchers |
| `tests/` | Unit tests, including Hull's Black-76 example and a hand-worked collar |
| `AI_LOG.md` | How AI was used, what the review found, what was fixed |
| `CRITIC_LOG.md` | Long-form critique with demo mitigants |
| `RUBRIC.md` | Course grading rubric (read only; never edit) |
| `AGENTS.md` / `CLAUDE.md` | Standing rules for coding agents / project brief (imports AGENTS.md) |
| `PLAN.md` | Current goal, decisions and next steps, so a new agent session can pick up |
| `.github/agents/` | Team agents: `critic` (fresh-session review) and `examiner` (demo practice) |
| `.agents/skills/check-the-numbers/` | How agents must verify any number the app shows |
| `.github/workflows/tests.yml` | Runs pytest on GitHub on every push |
| `docs/` | Course guides: agent setup, Streamlit, git as a team |

Save a new dated snapshot with `python data.py` (writes `data/fred_<today>.csv`), then point `SAMPLE_CSV` in `data.py` at it and add it to the Data table.

## Limitations
- Options of any tenor are priced off today's **spot** price with a single flat volatility (no futures curve, no skew). Spot and futures differ, so the hedge's own basis to its futures contract is ignored.
- The default implied volatility is past realised volatility of the spot price, not a quoted implied volatility.
- The basis (jet minus proxy) is held at today's level in payoffs; the Proxy tab shows how much it moves.
- Monte Carlo and Parametric VaR share the same normal assumptions; only Historical uses different ones.
- The margin headroom card uses a 10-day, 95% horizon and can look safe while a historical crisis (2008) calls more collateral than the cash available.
- Log returns drop non-positive prices, so the −\$36.98 WTI spot price (2020-04-20) is left out of WTI VaR and correlations.
- Very short sample periods or an empty data file can stop the app with an error instead of a message.
- For teaching only; not investment advice.

## AI use
Built and reviewed with AI coding agents (Claude Code). Every use, the critic findings and examiner
practice are in [`AI_LOG.md`](AI_LOG.md); a longer critique is in [`CRITIC_LOG.md`](CRITIC_LOG.md).
Agents follow [`AGENTS.md`](AGENTS.md); the critic and examiner live in `.github/agents/`.

## Team contributions
| Name | GitHub username | Main contributions | Own-account commit |
|---|---|---|---|
| Daniel Lu | [pnetrx](https://github.com/pnetrx) | Initial build-out of the app; data architecture (loading, units, snapshot) | [f3cb181](https://github.com/pnetrx/jet-fuel-hedging-lab/commit/f3cb181) |
| Veronica Nguyen | [venguyen](https://github.com/venguyen) | User interface and formatting; Learn tab | [2ce6689](https://github.com/pnetrx/jet-fuel-hedging-lab/commit/2ce6689) |
| Tori Brosie | [torib844](https://github.com/torib844) | Live app deployment, README tab descriptions | [bb22c8e](https://github.com/pnetrx/jet-fuel-hedging-lab/commit/bb22c8e) |
