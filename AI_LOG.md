# AI log

How we used AI on this app, what a reviewer found, what we changed, and how we checked it.
A second agent's opinion is not proof: every fix below has a test or a hand check.

| Date | Tool / agent | What we asked | What it found or did | How we verified |
|---|---|---|---|---|
| _add earlier entries_ | | Building the app and the Learn tab | | |
| 2026-12-06 | Claude Code (review session, fresh context) | Review the app against the course rubric; find ways to simplify it for a student audience; criticise it | See findings below | See findings below |
| 2026-12-08 | Claude Code (critic role) | Criticise the app: problem, demo story, verification | Full findings in [CRITIC_LOG.md](CRITIC_LOG.md): margin card contradicts the 2008 stress row; proxy statistics not checked outside the app; roll jumps in the data | Hand checks of the demo cap/floor and 2022 loss; open items listed with mitigants |

## Review findings, 2026-12-06

### Fixed

1. **Bought options were charged margin (bug).** With a "Call (cap)" the app charged initial margin
   (about $3.0M) and collateral calls (up to about $3.6M) when prices fell. An option buyer pays the
   premium upfront and never posts collateral.
   *Fix:* `risk.collateral_call` now follows the hedge book's value after the move
   (today's MTM + P&L), not its P&L, so a book that can never be a liability never posts collateral.
   `risk.initial_margin` is zero unless the book has a swap or a sold option (`risk.has_obligation`).
   *Verified:* `test_bought_cap_never_posts_margin`, `test_collar_posts_margin_when_prices_fall`,
   `test_collateral_follows_book_value_not_pnl`; in the app, a cap now shows IM $0 and LaR $0.
2. **No test against an independent number.** Tests checked internal consistency
   (put-call parity, finite-difference Greeks) but not a textbook value.
   *Fix:* `test_black76_matches_hull_textbook_example` (Hull's Black's-model crude oil example:
   F = K = 20, T = 4 months, r = 9%, sigma = 25%, put = 1.12) and a hand-worked collar table
   (`test_collar_hand_calculation`, `test_collar_hand_calculation_cap_and_floor`).
3. **Numbers could change between rehearsal and demo.** Live download was on by default.
   *Fix:* the dated CSV snapshot is now the default; live data is opt-in in the sidebar.
4. **Too much on screen for a student audience** (37 inputs, 29 metric boxes, 13 charts).
   *Fix:* a plain-English summary of the current hedge now opens Tab 1; the Greeks table,
   the single-proxy deep dive (Tab 2) and margin / limits / correlations / backtest (Tab 3) are in
   expanders. Also moved the "today" chart label off the legend.

### Not fixed yet: say these out loud in the demo, or fix them

- Options up to 24 months are priced off the **front-month** futures price and one year of realised
  vol, not a matching forward and implied vol.
- **Monte Carlo VaR uses the same normal distribution and covariance as Parametric**, so for a swap
  the two agree by construction; they are not independent checks. Historical is the different one.
- The column labelled **"80–125% test"** runs the regression test (R² ≥ 0.80, slope 0.80–1.25);
  "80–125%" usually names the dollar-offset test.
- The **Kupiec backtest** checks a 1-day, delta-only VaR, not the 10-day Monte Carlo VaR in the headline.
- **Contracts needed** on Tab 2 is h* × hedged gallons; the "delta-hedged" contracts on Tab 1 use
  option delta. They answer different questions and will differ.
