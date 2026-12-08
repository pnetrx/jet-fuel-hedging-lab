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
- 2026-12-08: heating-oil h*, R², ρ checked in Excel (0.9430, 0.6410, 0.8006); jet matches FRED on all
  1,239 dates from 2021-12-01; 18 Brent closes match Yahoo. All are tests (75 pass).

## Next steps
1. Team: decide on the Yahoo Finance data (see Open questions); the rubric asks for data permitted for publication.
2. Team: finish the README team table (names, roles) and add a follow-up note under the examiner report.
3. Team: remove the duplicated examiner-fixes row in AI_LOG.md section 1 (pasted twice).
4. Team: take backup screenshots or a short recording of the deployed app; rehearse the demo, every member presenting.
5. Optional: check heating oil (HO=F) and WTI against Yahoo for a few dates; jet before 2021-12 against FRED.

## Open questions
- Does Yahoo Finance's terms of use allow publishing the bundled CSV and the deployed app? If not,
  replace the Yahoo columns or keep the repo and app private (see README, Data).
- Margin headroom card (10-day, 95%) vs 2008 stress: a cash-shortfall warning now shows; explain it in the demo.
