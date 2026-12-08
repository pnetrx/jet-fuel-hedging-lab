# AI log

Three records in one file: how we used AI, what the critic found, and our examiner practice. Add
rows as we go; the rubric (criterion 5) looks for this file.

## 1. AI use
One row per meaningful use. It also shows which parts we need to be able to explain at the demo.

| Date | Who | Tool and model | What we asked | What we kept or changed | How we checked it |
|---|---|---|---|---|---|
| _team to add_ | | | Building the app (commit f3cb181) and the Learn tab (commit 9dccce7) | | |
| 2026-12-06 | | Claude Code, Claude Opus 5.5 | Review the app against the course slides; suggest simplifications; criticise it | Kept all findings (section 2, rows R1–R10). Asked it to fix R1–R4 (commit 8abd74c): margin on bought options, textbook and hand-calculated tests, CSV snapshot as default, collapsed advanced sections, plain-English summary on Tab 1 | pytest 44 → 52 passed; ran all four hedge structures in the app; a bought cap shows \$0 margin |
| 2026-12-08 | | Claude Code, Claude Opus 5.5 | Play a critic: problem, demo story, verification | Kept as `CRITIC_LOG.md` (commit 4480c6b); findings in section 2, rows C1–C9 | Hand checks of the demo cap (\$4.317), floor (\$3.317) and 2022 unhedged loss (≈\$85.5M) |
| 2026-12-08 | | Claude Code, Claude Opus 5.5 | Bring in the course template: agents, skill, rubric, test workflow, AI_LOG format, README sections | Added `.github/agents/`, `.agents/skills/`, `RUBRIC.md`, `AGENTS.md`, `PLAN.md`, `.github/workflows/tests.yml`, `docs/`; restructured this file and the README; flagged the Hull reference as unconfirmed | pytest; team to review the README wording |
| 2026-12-08 | | Claude Code, Claude Opus 5.5 | Check the fresh critic review (`CRITIC_REVIEW.md`) and fix the quick findings | Confirmed F2, F3, F4, F7.1 by running the code; fixed F2, F3, F4, F7.2, F9 with tests; logged F1, F5, F6, F7.1, F7.3–7.5, F8 as open | pytest 52 → 58 passed; app run headless: no exceptions, 2008 cash warning shown |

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
Before the demo, run the examiner agent with `RUBRIC.md` and paste its report here. Practice scores
do not determine grades.

- Date and commit reviewed:
- Team members (3-5), GitHub usernames, and own-commit links:
- Evidence inspected and evidence it could not see:

| Criterion | Level | Maximum | Awarded | Evidence and next step |
|---|---|---|---|---|
| 1. Finance | | 25 | | |
| 2. Verification | | 25 | | |
| 3. Working app | | 10 | | |
| 4. Data and privacy | | 10 | | |
| 5. Agent supervision | | 10 | | |
| 6. Group presentation and demo (practice) | | 15 | | |

| Student | GitHub username | Own-account commit link | Criterion 7 (5 or 0) |
|---|---|---|---|
| | | | |

Use the level conversion in `RUBRIC.md`. Mark evidence the examiner could not see "not assessed",
and report a complete total only when every criterion is assessed.
