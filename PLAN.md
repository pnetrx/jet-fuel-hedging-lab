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
  Excel check redone on the EIA data: h* 0.8055, R² 0.5296, ρ 0.7277, equal to the app to 9 decimals.
- 2026-12-08 (on the old Yahoo data): heating-oil h*, R², ρ checked in Excel (0.9430, 0.6410, 0.8006); jet matches FRED on all
  1,239 dates from 2021-12-01; 18 Brent closes match Yahoo. All are tests (75 pass).

## Next steps
1. Team: spot-check a few Brent, WTI and ULSD prices in the snapshot against FRED/EIA.
2. Team: confirm EIA's public-domain statement (eia.gov/about/copyrights_reuse.php) for the README.
3. Team: refresh the demo story numbers (defaults changed with the new data); reboot the Streamlit app.
4. Team: backup screenshots or a short recording; rehearse the demo, every member presenting.

## Open questions
- The old Yahoo-based CSV remains in the git history of the public repo.
- Margin headroom card (10-day, 95%) vs 2008 stress: a cash-shortfall warning now shows; explain it in the demo.
