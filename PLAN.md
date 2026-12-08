# PLAN.md

The team's working plan. Agents read and update this file, so a new session can pick up where
the last one stopped. Keep it short; replace old content instead of adding to it.

## Current goal
Get the app ready for the December 8 demo: course-template files in place, verification gaps
closed, critic and examiner run in fresh sessions and logged in AI_LOG.md.

## Decisions so far
- 2026-12-06: default to the dated CSV snapshot so demo numbers are reproducible; live data is opt-in.
- 2026-12-06: margin follows the hedge book's value; bought options post no margin.
- 2026-12-06: advanced risk tools (margin, limits, backtest, correlations) stay, but in collapsed sections.
- 2026-12-08: added the course template's agents, skill, rubric and test workflow.

## Next steps
1. Team: confirm the Hull Black-76 reference (put = 1.12) in the textbook and add the page to the test comment.
2. Team: run the critic in a new session; log and check every finding in AI_LOG.md section 2.
3. Team: check h*, R² and correlation for heating oil in Excel (SLOPE, RSQ, CORREL on weekly changes); add as a test.
4. Team: check one row of data/sample_prices.csv against FRED (DJFUELUSGULF).
5. Team: run the examiner in a new session; paste its report into AI_LOG.md section 3.

## Open questions
- Does Yahoo Finance's terms of use allow publishing the bundled CSV and the deployed app? If not,
  replace the Yahoo columns or keep the repo and app private (see README, Data).
- Margin headroom card (10-day, 95%) shows headroom while the 2008 stress row exceeds cash; fix or explain.
