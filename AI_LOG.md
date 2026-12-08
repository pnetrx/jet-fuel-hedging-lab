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
