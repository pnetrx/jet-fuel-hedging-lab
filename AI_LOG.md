# AI log

Three records in one file: how we used AI, what the critic found, and our examiner practice. Add
rows as we go; the rubric (criterion 5) looks for this file.

## 1. AI use
One row per meaningful use. It also shows which parts we need to be able to explain at the demo.

| Date | Who | Tool and model | What we asked | What we kept or changed | How we checked it |
|---|---|---|---|---|---|
| 2026-11-21 | Whole Team | Claude Code, Claude Opus 5.5, Gemini, Gemini 4 Hydrogen, FRED Data, Yahoo Finance | Build the first version of the app from the project brief (commit f3cb181) | Create prototype app, strip off intricacies and overcomplicated concepts, remake UI | Ran the app, scrutinize with other AI tools |
| 2026-12-01 | Veronica | Claude Code, Claude Opus 5.5 | Add the Learn tab with real airline cases (commit 9dccce7) | Created new module for learning tools | Check information with AI tools, as well as simple searches |
| 2026-12-06 | Tori & Veronica| Claude Code, Claude Opus 5.5 | Review the app against the course slides; suggest simplifications; criticise it | Kept all findings (section 2, rows R1–R10). Asked it to fix R1–R4 (commit 8abd74c): margin on bought options, textbook and hand-calculated tests, CSV snapshot as default, collapsed advanced sections, plain-English summary on Tab 1 | pytest 44 → 52 passed; ran all four hedge structures in the app; a bought cap shows \$0 margin |
| 2026-12-08 | Whole Team | Claude Code, Claude Opus 5.5 | Play a critic: problem, demo story, verification | Kept as `CRITIC_LOG.md` (commit 4480c6b); findings in section 2, rows C1–C9 | Hand checks of the demo cap (\$4.317), floor (\$3.317) and 2022 unhedged loss (≈\$85.5M) |
| 2026-12-08 | Whole Team | Claude Code, Claude Opus 5.5 | Bring in the course template: agents, skill, rubric, test workflow, AI_LOG format, README sections | Added `.github/agents/`, `.agents/skills/`, `RUBRIC.md`, `AGENTS.md`, `PLAN.md`, `.github/workflows/tests.yml`, `docs/`; restructured this file and the README; flagged the Hull reference as unconfirmed | pytest; team to review the README wording |
| 2026-12-08 | Whole Team | Claude Code, Claude Opus 5.5 | Check the fresh critic review (`CRITIC_REVIEW.md`) and fix the quick findings | Confirmed F2, F3, F4, F7.1 by running the code; fixed F2, F3, F4, F7.2, F9 with tests; logged F1, F5, F6, F7.1, F7.3–7.5, F8 as open | pytest 52 → 58 passed; app run headless: no exceptions, 2008 cash warning shown |
| 2026-12-08 | Daniel | Claude Code, Claude Opus 5.5 | Fix three gaps from the examiner report: fallback data label, OLS intercept on the scatter plot, note for the dropped negative WTI price; also the live-app `risk.usage` error | Kept all three fixes; warning shows the price in both \$/gal and \$/bbl; the `risk.usage` error needed no code change, only a reboot of the Streamlit app | 3 new tests (simulated intercept, negative WTI found in the CSV, fallback label); pytest 62 → 65 passed; app run headless with heating-oil and WTI hedges |
| 2026-12-08 | Whole Team | Claude Code, Claude Opus 5.5 | Fix three gaps from the examiner report: fallback data label, OLS intercept on the scatter plot, note for the dropped negative WTI price; also the live-app `risk.usage` error | Kept all three fixes; warning shows the price in both \$/gal and \$/bbl; the `risk.usage` error needed no code change, only a reboot of the Streamlit app | 3 new tests (simulated intercept, negative WTI found in the CSV, fallback label); pytest 62 → 65 passed; app run headless with heating-oil and WTI hedges |
| 2026-12-08 | Veronica | Claude Code, Claude Opus 5.5 | Turn the team's Excel check of heating-oil h*, R² and ρ into a test | Kept; Claude also found that the first Excel attempt (R² 0.76) had difference formulas filled past the data, adding a fake crash and 3,770 zero rows | Team's Excel SLOPE/RSQ/CORREL on 1,005 weekly changes = 0.943008 / 0.641037 / 0.800648, equal to the app's values to 8 decimals; pytest 66 passed |
| 2026-12-08 | Tori | Claude Code, Claude Opus 5.5 | Check the data snapshot against the team's FRED download and a Yahoo Finance Brent screenshot | Kept; Claude compared every overlapping date and added sample values as a test; FRED file not committed (its terms say it may be copyrighted) | Jet: all 1,239 dates 2021-12-01 to 2026-11-17 equal FRED DJFUELUSGULF exactly; Brent: 18 closes (Feb–Mar 2026) equal BZ=F; pytest 75 passed |
| 2026-12-08 | Daniel | Claude Code, Claude Opus 5.5 | Replace the Yahoo Finance prices with public-domain data | Switched Brent, WTI and heating oil to EIA spot prices via FRED (DCOILBRENTEU, DCOILWTICO, DDFUELNYH); new snapshot data/fred_2026-12-08.csv; old Yahoo file removed; README states spot is used in place of futures | Jet column identical to the old file on all shared dates; pytest 71 passed; app run headless with defaults; Excel check to be redone on the new data |
| 2026-12-08 | Daniel | Claude Code, Claude Opus 5.5 | Remove yfinance from requirements.txt (team approved) | Removed; app loads all prices from FRED | No remaining yfinance imports; pytest 71 passed |
| 2026-12-08 | Daniel | Claude Code, Claude Opus 5.5 | Turn the team's Excel check on the new EIA data into a test | Kept | Team's Excel SLOPE/RSQ/CORREL on 1,008 weekly changes = 0.805505 / 0.529582 / 0.727724, equal to the app to 9 decimals; pytest 72 passed |
| 2026-12-08 | Daniel | Claude Code, Claude Opus 5.5 | Retake the screenshots on the EIA data and write a demo script | Kept; presenter split is a suggestion for the team to adjust | Numbers in DEMO.md read from the app's defaults (headless run and screenshots) |
| 2026-12-08 | Whole Team | Claude Code, Claude Opus 5.5 | Record the team's check of EIA's Copyrights and Reuse page | Kept; added the EIA source acknowledgment EIA asks for to the app caption | Team saved the EIA page (2026-12-08): EIA data are public domain; pytest 72 passed |
| 2026-12-08 | Tori | Claude Code, Claude Opus 5.5 | Final check of the whole project before submission | Found no code or number errors; added a dated note to the CLAUDE.md brief that the data now comes from EIA via FRED | pytest 72 passed; CI passing; app run headless across all 4 instruments × 4 structures, horizons, lookbacks, frequencies and live data with no errors; DEMO.md, README and screenshots match the app |
| 2026-12-08 | Whole Team | Claude Code, Claude Opus 5.5 | Rewrite DEMO.md to the team's presenter order (Daniel Q1, Tori/Veronica/Daniel/Veronica Q2, Daniel Q3) | Kept; added a Learn-tab section and a Q3 verification table | Numbers read from the app's defaults; Learn-tab figures computed from the snapshot |
| 2026-12-08 | Whole Team | Claude Code, Claude Opus 5.5 | Trim DEMO.md to fit the 5–7 minute class slot | Kept the team's presenter order; cut to headline numbers with a time per part | Numbers unchanged from the app's defaults; timed by part (total about 6 min) |

## 2. Critic review
Run the critic agent in a **new chat session**, before each milestone and before the demo. Log every
finding, including the ones we decide not to fix, and say why. Check each finding ourselves: a
second agent's opinion is not proof.

**Important:** rows R1–R10 and C1–C9 come from Claude Code reviews in the **same session that also
edited the code**, so they are not the fresh-session critic review the rubric asks for. They are
logged here as AI assistance. The official critic run (`.github/agents/critic.agent.md`, new session)
is still to do; add its findings below with the commit reviewed.

| ID | Date | Commit reviewed | Finding | Severity | What we did | Test added |
|---|---|---|---|---|---|---|
| R1 | 2026-12-06 | 93df391 | A bought cap was charged initial margin (≈\$3.0M) and collateral calls (up to ≈\$3.6M); an option buyer never posts collateral | high | Fixed in 8abd74c: collateral follows the book's value; initial margin only for swaps and sold options | `test_bought_cap_never_posts_margin`, `test_collar_posts_margin_when_prices_fall`, `test_collateral_follows_book_value_not_pnl` |
| R2 | 2026-12-06 | 93df391 | No test against an independently established number | high | Added a Black-76 textbook test and a hand-worked collar. The Hull value first came from the AI's memory; **confirmed 2026-12-08 against Hull 11th ed., Example 18.6, p. 387** (put = 1.12; app 1.1166) | `test_black76_matches_hull_textbook_example`, `test_collar_hand_calculation*` |
| R3 | 2026-12-06 | 93df391 | Live download on by default, so demo numbers could change | med | Fixed in 8abd74c: dated CSV is the default | — |
| R4 | 2026-12-06 | 93df391 | Too much on screen for a student audience (37 inputs, 29 metric boxes, 13 charts) | med | Fixed in 8abd74c: summary first on Tab 1; Greeks, one-proxy deep dive and advanced risk tools collapsed | — (checked by running every tab) |
| R5 | 2026-12-06 | 93df391 | Options up to 24 months priced off the front-month futures | med | Not fixed; stated as a limitation in README | — |
| R6 | 2026-12-06 | 93df391 | Monte Carlo and Parametric VaR share the same normal assumptions, so their agreement proves little | med | Not fixed; stated as a limitation | — |
| R7 | 2026-12-06 | 93df391 | "80–125% test" label: the code runs the regression test (R² ≥ 0.80, slope 0.80–1.25) | low | Not fixed yet | — |
| R8 | 2026-12-06 | 93df391 | Kupiec backtest checks a 1-day delta VaR, not the headline 10-day Monte Carlo VaR | low | Not fixed; stated as a limitation | — |
| R9 | 2026-12-06 | 93df391 | Two different "contracts needed" numbers (Tab 2 uses h*, Tab 1 uses delta) | low | Not fixed; explain in the demo | — |
| R10 | 2026-12-06 | 93df391 | "today" chart label overlapped the legend | low | Fixed in 8abd74c | — |
| C1 | 2026-12-08 | d9fba06 | Margin headroom card (+\$21.96M) contradicts the 2008 stress row (\$28.4M collateral call vs \$25M cash) | high | Not fixed yet; explain in the demo | — |
| C2 | 2026-12-08 | d9fba06 | h*, R² and correlation are not checked outside the app | high | Open: team to check in Excel (SLOPE, RSQ, CORREL on weekly changes) | — |
| C3 | 2026-12-08 | d9fba06 | Data snapshot not checked against its source; contains futures-roll jumps (heating oil "moved" 19.7% on 2015-03-02) | high | Open: check rows against FRED; stated as a limitation | — |
| C4 | 2026-12-08 | d9fba06 | Default implied vol 59% (trailing realised, inflated by roll jumps) likely overstates premiums | med | Not fixed; stated as a limitation | — |
| C5 | 2026-12-08 | d9fba06 | No VaR number checked against an independent calculation | med | Open | — |
| C6 | 2026-12-08 | d9fba06 | Default "collar" costs \$2.27M upfront; collars are usually near zero-cost | med | Not fixed; explain in the demo | — |
| C7 | 2026-12-08 | d9fba06 | Problem not stated as one question on screen | med | README now states the question; demo opens with it | — |
| C8 | 2026-12-08 | d9fba06 | Strikes, charts and basis in three different units | med | Not fixed; the Tab 1 summary translates to jet | — |
| C9 | 2026-12-08 | d9fba06 | Jargon in the header row before it is explained | low | Not fixed | — |


**Fresh-session critic review** (`.github/agents/critic.agent.md`, run through an Antigravity plugin that wraps it, in a
new session; full report in [`CRITIC_REVIEW.md`](CRITIC_REVIEW.md)). Commit reviewed: `7d6ed10`. The report is dated
2026-12-07, but `7d6ed10` was merged on 2026-12-08, so the review ran on 2026-12-08. The critic could not run pytest
(no Python on its machine); it recomputed displayed numbers in PowerShell, and all matched.

| ID | Date | Commit reviewed | Finding | Severity | What we did | Test added |
|---|---|---|---|---|---|---|
| F1 | 2026-12-08 | 7d6ed10 | The −\$37.63 WTI price (2020-04-20) is dropped by log returns, so WTI VaR, covariance and the correlation heatmap skip the crash (10y / All lookbacks) | med | Not fixed: affects only WTI hedges over long lookbacks; README limitation. A fix needs price-change returns for VaR | — |
| F2 | 2026-12-08 | 7d6ed10 | Tab 1 summary said "your fuel price is kept between \$3.32 and \$4.32" at 50% hedged (blended cost at jet \$6.00 is \$5.16); three-way collar text omitted the premium | high | Confirmed (\$5.158). Fixed: "On the hedged 50%: …" plus a line for the unhedged share; three-way collar levels include the premium | `test_describe_every_structure` now checks hand-worked levels for every structure (no `or`) |
| F3 | 2026-12-08 | 7d6ed10 | Strike inputs accept 0 or negative values (strike −1 gives `nan`) | med | Confirmed. Fixed: minimum on every strike input; option legs reject strike ≤ 0 | `test_non_positive_option_strike_rejected` |
| F4 | 2026-12-08 | 7d6ed10 | At zero vol the delta was not discounted (1.0 instead of exp(−rT) = 0.905); an invalid option kind priced as a put | low | Confirmed. Fixed both | `test_zero_vol_delta_is_discounted` (identity + finite difference), `test_unknown_option_kind_rejected` |
| F5 | 2026-12-08 | 7d6ed10 | Crashes on tiny samples, zero variance or a missing CSV; fallback label says "downloads failed" when none was tried | med | Not fixed: needs unusual inputs (a 1–2 year sample on monthly data); open | — |
| F6 | 2026-12-08 | 7d6ed10 | Roll jumps (e.g. heating oil 2026-02-02, −13.7%) inflate the default 59% vol and the VaR; live fetch not sorted or deduplicated | med | Not fixed; README limitation now names the 2026-02-02 roll | — |
| F7 | 2026-12-08 | 7d6ed10 | (1) Scatter line drawn without the OLS intercept; (2) "−8% lower than unhedged" wording; (3) backtest comment is unconditional; (4) gross max payoff beside net breakevens; (5) floor slope evaluated at S = 1e-6 | low | (2) fixed: says "higher than unhedged" when VaR rises. (1), (3)–(5) open | — (checked by running the app) |
| F8 | 2026-12-08 | 7d6ed10 | Test gaps: no test loads the CSV; contracts test reuses the code; no independent VaR level test; no T = 0 / σ = 0 Greek tests | med | σ = 0 Greeks now tested (F4). Others open: planned Excel check of h\*, R², ρ on the CSV (PLAN.md) | see F4 |
| F9 | 2026-12-08 | 7d6ed10 | Margin headroom card shows +\$21.96M while the 2008 stress row calls \$28.4M against \$25M cash (same as C1) | high | Fixed: red warning on the Risk tab when any stress collateral call plus initial margin exceeds cash | — (checked in the app: warning names the 2008 crash) |

**Second fresh-session critic run**, 2026-12-08, commit `883fd86`. Gemini (Antigravity) in a new `critic` session following `.github/agents/critic.agent.md`; no files edited. pytest: 58 passed (Python 3.15.2). Confirmed fixed: F3, F4, F7.2, F9. F2 partly fixed; the remainder is F11. Logged by: Daniel L *pnetrx.

| ID | Date | Commit reviewed | Finding | Severity | What we did | Test added |
|---|---|---|---|---|---|---|
| F10 | 2026-12-08 | 883fd86 | Tab 2 crashes (`IndexError` in `shade_episodes`) when the sample is shorter than the rolling window, e.g. 2026–2026 weekly | high | Reproduced. Fixed in bf359b0: shading skipped when there is no data | `tests/test_app.py::test_proxy_tab_survives_sample_shorter_than_window` |
| F11 | 2026-12-08 | 883fd86 | Three-way collar summary omits the premium above the top strike ("minus \$1.00"; correct is minus \$0.95 for 3.45/4.25/5.25 with \$0.05 premium, i.e. \$5.05 at spot \$6.00) | med | Confirmed by hand calculation. Fixed in bf359b0 | `test_three_way_collar_text_includes_premium_above_top_strike` |
| F12 | 2026-12-08 | 883fd86 | Limit monitor shows a red breach when a limit is \$0 and usage is \$0 | low | Confirmed. Fixed in bf359b0: a zero limit is breached only if used | `test_zero_limit_is_breached_only_when_used` |
| F13 | 2026-12-08 | 883fd86 | Direct calls to `black76` with strike ≤ 0 still divide by zero; zero-time Greeks and negative three-way strikes untested | low | Not fixed: the app blocks strikes ≤ 0 before pricing (F3), so users cannot reach it | — |

Details, evidence and demo mitigants for C1–C9: [`CRITIC_LOG.md`](CRITIC_LOG.md).

## 3. Examiner practice
### Examiner practice report (practice estimate only)

- **Date and commit reviewed:** 2026-12-07 · commit `09a6e71` (`09a6e7122e0b1b76711a1e09bdc01546ece2fb73`)
- **Team members (3), GitHub usernames, and own-commit links:**
  - Daniel — [`pnetrx`](https://github.com/pnetrx) (README lists `pnetrx/jet-fuel-hedging-lab/commit/f3cb181`)
  - Tori — [`torib844`](https://github.com/torib844) (README lists fork link `torib844/jet-fuel-hedging-lab/commit/bb22c8e`)
  - Veronica — [`venguyen`](https://github.com/venguyen) (README lists fork link `venguyen/jet-fuel-hedging-lab/commit/2ce6689`)
- **Evidence inspected:** `RUBRIC.md`, `README.md`, `AGENTS.md`, `PLAN.md`, `AI_LOG.md`, `CRITIC_LOG.md`, `CRITIC_REVIEW.md`, `app.py`, `pricing.py`, `proxy.py`, `risk.py`, `data.py`, `education.py`, `tests/` (`test_pricing.py`, `test_risk.py`, `test_proxy_data.py`, `test_app.py`, `test_education.py`), `requirements.txt`, `.github/workflows/tests.yml`, `data/sample_prices.csv` (header and first rows), and the team's 5-question practice Q&A.
- **Evidence this review could not see:**
  1. **Execution / live deployment:** Read-only session could not run `pytest` (only the user-supplied summary `62 passed` was provided, not full stdout or CI logs), run `app.py` locally, or open `https://torib844-jet-fuel-hedging-lab-app-5nbelm.streamlit.app`; no backup screenshots or recording of `09a6e71` were supplied.
  2. **Remote GitHub commit history:** Could not access GitHub or run `git` locally (`.git/logs/HEAD` shows only local clone/pull events). Own-account commit authorship in `pnetrx/jet-fuel-hedging-lab` could not be verified.

#### Practice Q&A summary
1. **Financial question & scope (Tori):** Explained proxy hedging for airlines without liquid jet futures, contract sizing, the role of Payoff Builder / Proxy Analyzer / Risk & VaR, and four residual risks (unhedged share, basis risk, structure bounds, cash/margin risk). *Follow-up needed:* prompted once for the three-tab breakdown and leftover risks; watch VaR phrasing (loss not exceeded at confidence $\alpha$, not absolute maximum loss).
2. **Central calculation & units (Daniel):** Explained $h^* = \rho \cdot \sigma_{\text{jet}} / \sigma_{\text{proxy}}$ on weekly Friday-close \$/gal price changes (avoiding log-return breakdown on WTI's negative print), $42\text{ gal/bbl}$, $42{,}000\text{ gal/contract}$ across all three proxies, $h^*$ units (gal proxy / gal jet), and net cost change $\Delta S - h^* \Delta F$. *Follow-up needed:* prompted for conversion factor, price changes vs. returns, and correcting the net formula.
3. **Independent verification & gaps (Veronica):** Accurately cited Hull (11th ed., Example 18.6, p. 387: \$1.12 put vs. app's 1.1166/\$1.12) and the hand-worked collar (\$2.05 floor, \$2.55 cap), clearly listed unchecked items (real-data $h^*/R^2$ in Excel, CSV vs. FRED, outside VaR check), and explained what `pytest` cannot prove.
4. **Changed-input & failure cases (Team):** Correctly contrasted bought call (\$0 IM / \$0 collateral calls, higher premium, full upside protection) with three-way collar (same crash margin from sold put, capped upside protection above upper strike; note in an extreme price spike the sold upper call can also create upside MTM liability/collateral calls). Accurately explained why `log_returns` drops April 20–21, 2020 across columns in `Risk & VaR` (`10y`/`All`) while `Proxy Analyzer` keeps it on daily dollar differences and skips Monday under weekly `W-FRI` resampling.
5. **Limitations & team decisions (Team):** Explained front-month futures roll jumps inflating trailing default vol (~59%) and collar premium (~\$2.27M) as well as VaR/margin estimates. Gave two concrete AI-supervision decisions: verifying the AI-recalled Hull \$1.12 value directly against the textbook, and prioritizing fixes for misleading user outputs (`describe_hedge`, 2008 cash shortfall warning) while documenting structural rewrites (`log_returns` on negative WTI) as limitations.

#### Rubric assessment (Criteria 1–6, team; out of 95 total)

| Criterion | Level | Maximum | Awarded | Evidence and next step |
|---|---|---|---|---|
| 1. Finance | 3 (85%) | 25 | 21.25 | **Evidence:** Sound Black-76, minimum-variance $h^*$, short-fuel sign convention, MTM-based CSA collateral (`collateral_call`), and clear observed/assumed/scenario separation in `README.md`, code, and Q&A. Minor gaps remain (F1 silent drop of `2020-04-20/21` in `Risk & VaR` heatmap/10y+ WTI VaR without UI notice; F7.1 scatter line omits OLS intercept; roll jumps in default 1y vol). **Next step:** Add an on-screen note when WTI + `10y`/`All` omits negative-price days (and/or plot the OLS intercept in Tab 2). |
| 2. Verification | 3 (85%) | 25 | 21.25 | **Evidence:** Strong unit and consistency tests in `tests/` (`test_black76_matches_hull_textbook_example`, hand-worked collar/3-way collar, Kupiec LR hand formula, normal-sample VaR/ES, boundary/error cases). `README.md` and `PLAN.md` openly list real-data $h^*/R^2/\rho$ in Excel, FRED CSV spot-checks, and an outside VaR dollar-level check as open; full `pytest` output was not supplied. **Next step:** Run the planned Excel `SLOPE`/`RSQ`/`CORREL` check on `data/sample_prices.csv`, spot-check CSV rows against FRED, add an outside Parametric VaR check, and archive full `pytest -v` output. |
| 3. Working app | not assessed | 10 | not assessed | **Evidence:** Reproducibility files (`app.py`, `requirements.txt`, `run.sh`, `run.bat`, `data/sample_prices.csv`, `tests/test_app.py`) exist in the repo, but this read-only review could not run the app/tests or inspect the live deployment (`https://torib844-jet-fuel-hedging-lab-app-5nbelm.streamlit.app`), and no backup screenshots/recording of `09a6e71` were supplied. **Next step:** Verify the live Streamlit Cloud app on `09a6e71`, save backup screenshots or a short recording, and include full `pytest` / CI pass evidence. |
| 4. Data and privacy | 3 (85%) | 10 | 8.5 | **Evidence:** Sources, date range (`2007-07-30` to `2026-11-17`), units, transformations, and synthetic fallback are documented in `README.md` and `data.py`; no credentials in code; CSV snapshot is default for reproducibility. Gaps: Yahoo Finance redistribution terms remain flagged as an open question in `README.md` / `PLAN.md`, CSV save time is unrecorded, and `data.py` labels synthetic fallback `"downloads failed"` even when `prefer_live=False`. **Next step:** Resolve and document the Yahoo Finance public-redistribution question (or restrict repo/app visibility accordingly) and fix the synthetic fallback label when `prefer_live=False`. |
| 5. Agent supervision | 3 (85%) | 10 | 8.5 | **Evidence:** `AI_LOG.md`, `CRITIC_LOG.md`, `CRITIC_REVIEW.md`, and `PLAN.md` document bounded tasks, two fresh-session critic reviews (`7d6ed10`, `883fd86`), verified fixes with regression tests, and textbook verification of Hull Example 18.6. Minor gaps: `Who` column is blank in `AI_LOG.md` Section 1, row 1 still has `_team to add_`, and commits after `bf359b0` are not yet logged in Section 1. **Next step:** Fill in the `Who` column, row 1 metadata, and recent commit entries in `AI_LOG.md` Section 1, and paste this report into Section 3. |
| 6. Group presentation and demo (practice) | 3 (85%) | 15 | 12.75 | **Evidence:** All three members participated; Q3–Q5 were thorough and honest on independent checks, edge cases, limitations, and AI decisions; Q1–Q2 required brief follow-up prompts to bring out the three-tab flow, leftover risks, `42 gal/bbl`, `$/gal` changes, and $\Delta S - h^* \Delta F$. **Next step:** Rehearse delivering the Q1 tab flow, VaR wording ("loss not exceeded at $\alpha$ confidence"), and Q2 unit conversions upfront without prompting. |

- **Assessed team subtotal (Criteria 1, 2, 4, 5, 6):** **72.25 / 85** (Criterion 3 worth 10 points is **not assessed**, so no complete total out of 95 or 100 is reported).

#### Criterion 7 — Own GitHub account and commit (5 points each student)

| Student | GitHub username | Own-account commit link | Criterion 7 (5 or 0) |
|---|---|---|---|
| Daniel | [`pnetrx`](https://github.com/pnetrx) | [f3cb181](https://github.com/pnetrx/jet-fuel-hedging-lab/commit/f3cb181) *(not verifiable in read-only session)* | not assessed |
| Tori | [`torib844`](https://github.com/torib844) | [bb22c8e](https://github.com/torib844/jet-fuel-hedging-lab/commit/bb22c8e) *(fork link in README; not verifiable in read-only session)* | not assessed |
| Veronica | [`venguyen`](https://github.com/venguyen) | [2ce6689](https://github.com/venguyen/jet-fuel-hedging-lab/commit/2ce6689) *(fork link in README; not verifiable in read-only session)* | not assessed |

*Team follow-up (2026-12-08): All three member commits are in the team repo (f3cb181, 2ce6689, bb22c8e). Examiner gaps fixed in PR #9. Data switched to public-domain EIA prices (PR #12); h\*, R², ρ re-checked in Excel (PR #14).*

---
*Note: Scores above are practice estimates only; the course instructor determines official grades. This review does not prove numerical correctness, privacy compliance, or that every student understands the entire app.*
