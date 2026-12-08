# Fresh-Session Critic Review: Jet Fuel Hedging Lab

- **Reviewer role:** `critic` (`.github/agents/critic.agent.md` wrapped via Antigravity plugin `jet-fuel-hedging-critic`, run in a separate fresh subagent session)
- **Date:** 2026-12-07
- **Target:** `pnetrx/jet-fuel-hedging-lab` (`main` at commit `7d6ed10`)
- **Verification scope:** Neither `python` nor `pytest` was installed on the review host, so `pytest` was **not** run locally. All findings and numbers below were verified through static inspection of all modules, tests, CSV data, and screenshots, plus independent PowerShell (`[Math]` and `Import-Csv`) recomputations.

---

## Findings (most serious first)

### 1. April 2020 negative WTI price is silently erased from VaR, covariance, and correlation — including non-WTI series
- **Files & lines:** `data.py:163-166`, `risk.py:102-108`, `risk.py:129-138`, `app.py:554`
- **What is wrong:**
  1. `log_returns(prices, horizon)` masks `prices.where(prices > 0)` and then calls `.dropna()` across all columns. On `2020-04-20`, `wti` in `data/sample_prices.csv` is `-37.63` (preceded by `18.27` on `2020-04-17` and followed by `10.01` on `2020-04-21`).
  2. When the user hedges with **WTI** and selects `10y` or `All` lookback, `compute_var` (`risk.py:104-108`) drops both `2020-04-20` and `2020-04-21` from `daily` (erasing the crash and rebound from `cov_h` used by Parametric and Monte Carlo VaR) and drops 20 trading days (`2020-04-06` to `2020-05-04`) of overlapping 10-day returns from Historical VaR (`horizon=10`), or 42 days for `1m` (`horizon=21`). Similarly, `historical_episode_returns` (`risk.py:132-137`) over `"2020 COVID crash"` (`2020-01-06` to `2020-04-21`) skips `-37.63` entirely because `2020-04-21` settled at `+10.01`.
  3. In `app.py:554` (`log_returns(window_px[["jet"] + PROXIES]).corr()`), calling `.dropna()` across all four columns drops `2020-04-20` and `2020-04-21` (`jet` `-24.5%`, `brent` `-24.4%`, `heating_oil` `-18.1%`) even from `jet` vs `brent` and `jet` vs `heating_oil` correlations whenever `lookback` is `10y` or `All`.
- **How we know:** Inspected `data/sample_prices.csv` (`2020-04-17: 18.27`, `2020-04-20: -37.63`, `2020-04-21: 10.01`) and `tests/test_proxy_data.py:22-26`, which confirms `[20, 18, -37, 10, 12]` produces `len(r) == 2`.
- **Concrete fix:**
  - In `app.py:554`, compute pairwise correlations on `prices.where(prices > 0)` per column without cross-column `.dropna()` before `.corr()`.
  - In `risk.py` / `data.py`, add a UI warning when `underlying == "wti"` and the lookback covers `2020-04-20` that log-return VaR omits negative-price days, or use relative/arithmetic price returns (`pct_change` / `$` changes) for Historical and stress scenarios when a price goes non-positive.

### 2. `describe_hedge` overclaims protection on partial hedges and omits `+ premium` on Three-way collars
- **Files & lines:** `education.py:46-60`, `app.py:244-246`, `app.py:620-623`, `tests/test_education.py:17`
- **What is wrong:**
  1. At the default `hedge_ratio = 50%`, `describe_hedge` prints in the top `st.info` banner of Tab 1 (`app.py:244`) and Tab 4 (`app.py:621`): *"Your current setup: 50% of fuel hedged with a collar. ... Your fuel price is kept between about $3.32 and $4.32/gal."* (and *"You lock in $X/gal"* for Swap; *"you never pay more than about $X/gal"* for Call). Only the *hedged 50%* is bounded at `$3.32–$4.32/gal`; if jet rises to `$6.00/gal`, the blended cost is `$5.16/gal`.
  2. Unlike `Call (cap)` (`education.py:50`) and `Collar` (`education.py:53-54`), which include `+ premium`, `Three-way collar` (`education.py:56-60`) omits `+ premium` from all three strike levels and unconditionally states *"below $k1 you pay above market"*, which is false if `premium < 0` (net credit received) and ignores that for `premium > 0` you already pay above market inside `[k1, k2]`. `tests/test_education.py:17` papers over this with an `or` assertion.
- **How we know:** Observed in `screenshots/1-payoff-builder.png`, `screenshots/4-learn.png`, `education.py:46-60`, and `tests/test_education.py:17`.
- **Concrete fix:** Qualify the `Swap`, `Call`, `Collar`, and `Three-way collar` sentences with *"on the hedged {pct} of your fuel"* (matching `app.py:247`), update `Three-way collar` in `education.py:56-60` to reflect `premium` consistently, and remove the `or` workaround in `tests/test_education.py:17`.

### 3. Missing strike lower bounds in UI allow `K <= 0`, producing `NaN`/divide-by-zero across pricing, metrics, and VaR
- **Files & lines:** `app.py:170-180`, `pricing.py:36`, `pricing.py:182-183`
- **What is wrong:** None of the sidebar strike `number_input` widgets (`app.py:171, 173, 175-176, 178-180`) set `min_value`. Entering `0.00` for an option strike causes division by zero in `np.log(F / K)` (`pricing.py:36`); entering a negative strike produces `NaN`, poisoning `upfront_premium`, `profile_metrics`, `MTM`, and `VaR`, and if `max(strikes)` is sufficiently negative, `hi = 4.0 * max(strikes) + abs(basis) + 1.0` (`pricing.py:182`) goes negative and inverts `np.linspace(1e-6, hi, 40_001)`.
- **How we know:** Static inspection of `app.py:170-180` and `pricing.py:36, 182-183`.
- **Concrete fix:** Pass `min_value=0.01` (or `0.50` for `$/bbl`) to option strike `number_input` widgets in `app.py:171-180`, and validate `strike > 0` for options in `Leg.__post_init__` (`pricing.py:27-29`) or `build_structure` (`pricing.py:122-142`).

### 4. `black76_greeks` omits `exp(-r*T)` discounting when `sigma <= 0, T > 0`, and skips `kind` validation when `T <= 0 or sigma <= 0`
- **Files & lines:** `pricing.py:43-45`, `pricing.py:58-62`
- **What is wrong:**
  1. When `T > 0` and `sigma <= 0`, `black76` (`pricing.py:45`) returns discounted intrinsic `intrinsic * np.exp(-r * max(T, 0.0))`, whereas `black76_greeks` (`pricing.py:62`) returns undiscounted `delta = sign * itm.astype(float)` (`±1.0` instead of `±exp(-r * T)`).
  2. When `T <= 0 or sigma <= 0`, both `black76` (`pricing.py:44`) and `black76_greeks` (`pricing.py:59-60`) use an `if kind == "call" ... else ...` ternary without validating `kind in ("call", "put")`, silently treating any invalid `kind` as a `"put"` instead of raising `ValueError(kind)` as line 52 does.
- **How we know:** Static comparison of `pricing.py:43-52` vs `pricing.py:58-68`, and `tests/test_pricing.py:31-33`.
- **Concrete fix:** Validate `if kind not in ("call", "put"): raise ValueError(kind)` at the top of `black76` and `black76_greeks`, and multiply `delta` on `pricing.py:62` by `np.exp(-r * max(T, 0.0))`. Add unit tests for `sigma = 0, T > 0` and `T = 0` Greeks.

### 5. Unhandled crashes on empty/short/zero-variance data in VaR, Cholesky, `min_variance_hedge`, and `hist_vol`
- **Files & lines:** `risk.py:87, 94, 105-122`, `proxy.py:44-57`, `app.py:184, 332-335`, `data.py:148-152`
- **What is wrong:**
  1. **UI crash on short sample period (`app.py:331-335`, `proxy.py:44-57`):** Narrowing `Sample period` to a span with only 1–2 monthly rows crashes `sm.OLS` (`n_obs == 0`) or `idxmax()` (`n_obs == 1`), and `sig_f == 0` divides by zero in `rho * sig_s / sig_f`.
  2. **VaR/MC crashes (`risk.py:87, 94, 105-122`):** `prices_gal` with `<= horizon` rows crashes `var_es` (`IndexError`); singular/zero `cov_h` crashes `np.linalg.cholesky(cov_h)` (`LinAlgError`); tiny negative floating-point rounding in `dollar_delta @ cov @ dollar_delta` yields `NaN` in `np.sqrt`.
  3. **`hist_vol` crash (`app.py:184`):** Fewer than 3 rows in `prices_native` makes `hist_vol` `NaN`, crashing `round(hist_vol * 100, 1)` (`ValueError`).
  4. **Misleading fallback label & cached failure (`data.py:140-152`, `app.py:116`):** If `prefer_live=False` and `SAMPLE_CSV` is missing or empty, `load_prices` returns `"Synthetic data (downloads failed)"` even though no download was attempted, and `@st.cache_data(ttl=6*3600)` caches a failed live-download fallback for 6 hours.
- **How we know:** Static trace of control flow and widget inputs.
- **Concrete fix:** Guard `min_variance_hedge` for `len(df) < 2` and `sig_f == 0`; guard `compute_var` / `correlated_normals` / `var_es` against empty or zero-variance inputs and clamp `max(dollar_delta @ cov @ dollar_delta, 0.0)`; show a warning in Tab 2 when `len(sample) < 3`; fix `load_prices` fallback label when `prefer_live=False` and avoid caching fallback results under `prefer_live=True`.

### 6. Unadjusted futures roll jumps in `data/sample_prices.csv` inflate default implied vol (`59.3%`) and VaR, and live fetches lack sorting/deduplication
- **Files & lines:** `data/sample_prices.csv`, `app.py:184`, `data.py:64-75`
- **What is wrong:** Front-month `HO=F` in `data/sample_prices.csv` has large contract-roll discontinuities on the first business day of months (e.g. `2015-03-02`: `-17.90%`, `2022-05-02`: `-12.06%`, `2022-11-01`: `-13.60%`, and `2026-02-02`: `-13.74%` from `2.7356` to `2.3598`). Because `2026-02-02` falls inside the trailing 252-day window (`app.py:184`), it inflates default `heating_oil` implied volatility (`59.3%`), option premiums (`$0.151/gal`), and 1y/3y VaR. Also, `fetch_live` (`data.py:64-75`) does not call `.sort_index()` or deduplicate the index.
- **How we know:** Inspected daily `|pct move| > 12%` in `data/sample_prices.csv` via PowerShell.
- **Concrete fix:** Mention `2026-02-02` or flag roll dates in `README.md`, consider winsorizing or excluding roll days when computing `hist_vol`, and add `.sort_index()` + index deduplication in `fetch_live`.

### 7. Tab 2 OLS scatter plot omits the regression intercept, and Tab 2/3 text has minor misleading/inconsistent labels
- **Files & lines:** `app.py:407`, `app.py:449`, `app.py:589-592`, `pricing.py:188-195`, `app.py:257`
- **What is wrong:**
  1. `proxy.min_variance_hedge` (`proxy.py:48`) fits OLS *with* an intercept (`sm.add_constant(x)`), whereas `app.py:407` plots `y = st_pick["beta_ols"] * xs` through `(0, 0)` without the intercept `ols.params.iloc[0]`.
  2. `app.py:449` formats `f"{1 - net_var / unh_var:.0%} lower than unhedged"`, which prints e.g. `"-8% lower than unhedged"` when `net_var > unh_var`.
  3. `app.py:589-592` unconditionally prints *"A model that weights all 250 days equally is slow to notice when markets become more volatile, so it under-states risk just after a shock"* regardless of which backtest method performed better.
  4. `pricing.py:195` & `app.py:257` report `max_payoff` as gross `k3 - k2` next to net breakevens.
  5. `pricing.py:188, 194`: `slope_lo` is evaluated at `S[0] = 1e-6` (`S_und = 1e-6 - basis`) rather than `lo_idx` (`S_und = 1e-6`).
- **How we know:** Static inspection of `app.py` and `pricing.py`.
- **Concrete fix:** Include the OLS intercept in `min_variance_hedge` and `app.py:407`; handle `net_var > unh_var` phrasing in `app.py:449`; make `app.py:589-592` conditional on backtest counts; evaluate `slope_lo` at `lo_idx` in `pricing.py:188`; clarify gross vs net `max_payoff`.

### 8. Test suite gaps: untested `sample_prices.csv` / proxy functions, tautological contract test, and missing `compute_var` level & `T=0`/`sigma=0` Greek tests
- **Files & lines:** `tests/test_proxy_data.py:40-43`, `tests/test_risk.py:32-38, 48, 54-66`, `tests/test_pricing.py:31-33`
- **What is wrong:**
  1. `tests/test_proxy_data.py` never loads `data/sample_prices.csv` (`load_prices(prefer_live=False)`), never tests `resample`, `rolling_correlation`, or `rolling_hedge_ratio`, and `test_hedge_table_contracts` (`lines 40-43`) only asserts `Contracts == h* * 1000` (code reusing itself).
  2. `tests/test_risk.py` never checks `compute_var` VaR/ES dollar levels against an independent formula; `test_parametric_var_two_factor` (`line 37`) hardcodes `1.6449` with no source comment and only asserts `es > var`; `test_perfect_jet_swap_hedge_has_no_risk` (`line 48`) forces `r=0.0`; `liquidity_at_risk`, `Position.mtm`, `Position.dollar_deltas`, and `historical_episode_returns` have no direct tests.
  3. `tests/test_pricing.py` does not test `black76_greeks` at `T=0` or `sigma=0, T>0`.
- **How we know:** Static inspection of all 4 test files.
- **Concrete fix:** Add independent reference tests on `data/sample_prices.csv`, an analytical 1-factor `compute_var` test (plus ES check in `test_parametric_var_two_factor`), `liquidity_at_risk` / `dollar_deltas` tests, and `black76_greeks` `T=0` / `sigma=0` tests.

### 9. Remaining minor presentation / documentation items (partially logged in `AI_LOG.md` / `CRITIC_LOG.md`)
- **Files & lines:** `app.py:455-458` vs `app.py:493-506`, `README.md:149-153`, `AI_LOG.md:11, 54-69`
- **What is wrong:** As logged in `CRITIC_LOG.md` (2.1) and `AI_LOG.md` (C1), the `Margin headroom` card (`+$21.96M`) shows no warning while the `2008 GFC crash` row shows a `$28.4M` collateral call exceeding `$25M` cash; `README.md:149-153` and `AI_LOG.md:11, 54-69` still contain unfilled team/examiner placeholders.
- **How we know:** Direct inspection of `screenshots/3-risk-var.png`, `README.md`, and `AI_LOG.md`.
- **Concrete fix:** Add a warning banner when `stress["Collateral call"].max() > liquidity`, and fill in team/examiner tables before final submission.

---

## Independent PowerShell Verification of Displayed & Tested Numbers

Run directly in PowerShell from `data/sample_prices.csv` (`4,776` rows, `2007-07-30` to `2026-11-17`, zero missing values, strictly increasing dates, `1` non-positive value: `wti = -37.63` on `2020-04-20`):

| Quantity | Independent PowerShell Calculation | App / Screenshot / Test | Match? |
|---|---|---|---|
| HO trailing 252d ann. vol | `59.3216%` (`59.3%` rounded) | Default `sigma = 59.3%` | Exact |
| Default HO collar (`K1=3.45, K2=4.45, F=4.0475, T=0.5, σ=0.593, r=0.04`) | Put `0.360366`, Call `0.511660`, Prem `0.151295/gal`, Total `$2,269,425` (`$2.27M`) | `screenshots/1-payoff-builder.png`: `$0.151/gal`, `$2.27M`; `3-risk-var.png`: MTM `$2.27M` | Exact |
| Default cap / floor / basis | Basis `-0.2845/gal` (`-11.95 $/bbl`), Cap `4.3168`, Floor `3.3168` | `screenshots/1-payoff-builder.png`: `-11.95 $/bbl`, `$4.32/gal`, `$3.32/gal` | Exact |
| Initial margin (`5% * 15M * 4.0475`) | `$3,035,625` (`$3.04M`) | `screenshots/3-risk-var.png`: `IM $3.04M` | Exact |
| Proxy table (weekly `W-FRI` diffs, `1,005` obs, `15M` gal hedged) | Brent: `R²=0.40, ρ=0.633, h*=1.147, 410`; WTI: `R²=0.34, ρ=0.586, h*=1.052, 376`; HO: `R²=0.64, ρ=0.801, h*=0.943, 337` | `screenshots/2-proxy-analyzer.png` | Exact |
| Unhedged 10d 95% VaR & ES (3y = last `766` rows -> `756` 10d obs) | Parametric VaR `$17.50M`, ES `$21.94M`; Historical VaR `$18.71M`, ES `$31.16M` | `screenshots/3-risk-var.png`: `$17.50M`, `$21.94M`, `$18.71M`, `$31.16M` | Exact |
| Crack spread context | Now `$64.91/bbl`, median `$13.80/bbl`, pct rank `97.36%` | `screenshots/4-learn.png`: `$64.9/bbl`, median `$14/bbl`, `above 97% of days` | Exact |
| Black-76 textbook & ATM checks | ATM (`100,100,1,0.2,0`): `7.965579`; Hull Ex 18.6 (`20,20,4/12,0.25,0.09`): `1.116644` (`1.12`) | `tests/test_pricing.py:10, 100-101`: `7.9656`, `1.12` | Exact |
| 500-day 95% Kupiec backtest (default HO collar delta `0.7556`) | Historical (250d): `44 / 500` breaches; EWMA (`λ=0.94`): `30 / 500` breaches | Reference for `app.py:589` & `tests/test_risk.py` | Reference |

---

## Checked and Found No Problem With

1. Unit conversions (`GAL_PER_BBL = 42.0`, `CONTRACT_GAL = 42,000`, `basis_bbl` scaling).
2. Core Black-76 pricing, `T > 0, sigma > 0` Greeks, and short-fuel payoff sign conventions.
3. Collateral and initial margin economics (`collateral_call` follows post-move MTM; bought-only books post `0` IM).
4. VaR backtest lookahead protection (`.shift(1)`) and RiskMetrics EWMA recursion (`ewm(alpha=1-lam, adjust=False)`).
5. Streamlit `\$` rendering in `screenshots/1-payoff-builder.png` and `screenshots/4-learn.png`.
6. `data/sample_prices.csv` integrity (`4,776` strictly increasing unique dates, zero missing values, single non-positive price `wti = -37.63` on `2020-04-20`).
