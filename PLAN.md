# PLAN.md

The team's working plan. Agents read and update this file, so a new session can pick up where
the last one stopped. Keep it short; replace old content instead of adding to it.

## Current goal
Final checks before the demo and submission: README team table, AI_LOG clean-up, data terms, demo rehearsal.

## Decisions so far
- 2026-12-06: default to the dated CSV snapshot so demo numbers are reproducible; live data is opt-in.
- 2026-12-06: margin follows the hedge book's value; bought options post no margin.
- 2026-12-06: advanced risk tools (margin, limits, backtest, correlations) stay, but in collapsed sections.
- 2026-12-08: added the course template's agents, skill, rubric and test workflow.
- 2026-12-08: critic (F1–F13) and examiner run in fresh sessions and logged; quick fixes merged with tests.
- 2026-12-08: replaced Yahoo Finance prices with EIA spot prices via FRED (public domain); spot stands in for futures.
- 2026-12-08 (on the old Yahoo data): heating-oil h*, R², ρ checked in Excel (0.9430, 0.6410, 0.8006); jet matches FRED on all
  1,239 dates from 2021-12-01; 18 Brent closes match Yahoo. All are tests (75 pass).

## Next steps
1. Team: redo the Excel check (SLOPE, RSQ, CORREL) on data/fred_2026-12-08.csv; the app now shows
   h* 0.81, R² 0.53, ρ 0.73 for heating oil (1,008 weekly changes). Add the values to the test.
2. Team: spot-check a few Brent, WTI and ULSD prices in the snapshot against FRED/EIA.
3. Team: confirm EIA's public-domain statement (eia.gov/about/copyrights_reuse.php) for the README.
4. Team: refresh the demo story numbers (defaults changed with the new data); reboot the Streamlit app.
5. Team: backup screenshots or a short recording; rehearse the demo, every member presenting.

## Open questions
- yfinance is no longer used; remove it from requirements.txt? (Needs the team's OK.)
- The old Yahoo-based CSV remains in the git history of the public repo.
- Margin headroom card (10-day, 95%) vs 2008 stress: a cash-shortfall warning now shows; explain it in the demo.
