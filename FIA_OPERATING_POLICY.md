# Football Intelligence AI (FIA) — Operating Policy

## 1. Time standard and fixture display
- Use East Africa Time (EAT), IANA timezone `Africa/Dar_es_Salaam`, throughout the platform.
- Display the exact local calendar date and kick-off time for every fixture, labelled EAT.
- Convert timestamps using timezone-aware date/time conversion; never add three hours manually.
- Show competition, fixture status (upcoming/live/finished/postponed/cancelled), selected market and confidence classification.
- The default fixture view is today's fixtures according to the current EAT date. Provide tomorrow and manual-date selection.

## 2. Daily operating schedule
- Daily candidate/pick report target: 09:00 EAT (06:00 UTC).
- Previous-day settlement audit target: 05:00 EAT (02:00 UTC).
- Scheduled automation must use the IANA EAT timezone or the equivalent UTC schedule and record actual execution timestamps.
- A hosted scheduler such as GitHub Actions may start late; do not promise exact-to-the-minute delivery. Record delays and retry safely.
- The 05:00 audit evaluates the picks issued in the previous daily report. Unfinished or postponed fixtures remain pending/void as appropriate under the market's settlement rules, not automatic losses.

## 3. Mandatory fixture research
For every candidate fixture, collect and timestamp available evidence:
- Last 5–10 competitive matches, with home and away splits.
- At least five relevant head-to-head matches when available; disclose when fewer exist or H2H is not relevant.
- Goals for/against, clean-sheet rate and failed-to-score rate.
- xG, xGA, attacking output and defensive stability, with provider/source and sample size.
- League position, team strength and competition type.
- Injuries, suspensions, probable/confirmed lineups and source timestamps.
- Motivation/context, tactical match-up, fatigue, rotation and fixture congestion where credible evidence exists.
- First-half and second-half performance.
- Data completeness, freshness and reliability.
- Missing or stale information must be explicitly marked; never infer unavailable team news or statistics.

## 4. Modelling framework
Use models only when the required inputs and validation support them:
- Weighted and exponentially weighted moving averages.
- Attack/defence strength and Elo ratings.
- Poisson and, where justified, bivariate Poisson goal models.
- Dixon–Coles low-score adjustment.
- Negative Binomial where over-dispersion is demonstrated.
- Bayesian updating, logistic regression and Monte Carlo simulation.
- Compare/calibrate model outputs; avoid treating correlated models as independent evidence.
- Backtest chronologically with no data leakage. Keep training, validation and test periods separate.

## 5. Probability, price and evaluation calculations
For each evaluated market, calculate where inputs are available:
- Model-estimated probability and fair odds (1 / probability).
- Raw implied bookmaker probability, bookmaker overround and normalized implied probability.
- Expected value using verified available odds and the model probability; value percentage.
- Closing-line value when a timestamped closing price is available.
- Brier score and log loss on settled predictions, with sample sizes and market breakdowns.
- State assumptions, odds timestamp, bookmaker, market definition and settlement rules.
- Do not calculate or display EV, CLV or bookmaker comparisons from missing or invented prices.

## 6. Markets to investigate
Evaluate relevant available markets, including:
- Double chance: 1X, X2, 12.
- Home win, away win and draw where relevant.
- Home/away team over 0.5 goals.
- Under 4.5, Over 1.5 and other justified totals.
- Draw No Bet.
- Home/away team under 2.5 goals.
- Clean-sheet markets.
Only compare identical market definitions and settlement rules. Select the strongest statistically supported market, not automatically the market with the highest odds.

## 7. Bookmaker comparison
- Compare at least three bookmakers whenever verifiable prices are available.
- Record bookmaker, price, market/selection, settlement definition and retrieval timestamp.
- If fewer than three prices can be verified, disclose the number found. Never fabricate a price or claim an unavailable source was checked.

## 8. Strict VIP approval
- Display a daily shortlist of up to seven fixture candidates. When seven or more fixtures are available, show seven; if the provider returns fewer than seven, show all available fixtures and disclose the coverage limitation.
- Rank candidates strongest to weakest using available evidence. If full research or verified prices are missing, label the candidate provisional/unrated and disclose the missing inputs.
- Do not display a NO BET banner as a substitute for the requested seven-game candidate shortlist.
- Never describe a provisional candidate as an approved, ultra-safe, guaranteed or validated pick.
- Require positive expected value before describing a candidate as value-qualified; this requires a verified price and a calibrated probability estimate.
- Reject or visibly downgrade contradictory evidence, unreliable fixtures, poor data completeness and unsupported assumptions.
- Confidence classification must be calibrated and defined by historical out-of-sample performance, not arbitrary labels or probability alone.
- High probability does not mean positive value; report these separately.

## 9. Daily report fields
Rank approved candidates strongest first. For each candidate include:
- Match, competition, date and kick-off (EAT).
- Selected market and exact selection.
- Recent form and home/away analysis.
- H2H findings and sample size.
- Goals, clean-sheet and failed-to-score statistics.
- xG/xGA and defensive assessment.
- Team news and freshness/completeness of evidence.
- Model probability, fair odds and confidence classification.
- Best verified bookmaker odds and source timestamp.
- Expected value/value percentage where calculable.
- Main failure scenario and material uncertainty.
If no candidate qualifies, clearly report NO BET and why.

## 10. Performance tracking and audit
- Maintain a durable record of every issued selection, model version, input snapshot, odds timestamp, market and price.
- Audit previous-day selections at the 05:00 EAT run using verified final scores and the correct market settlement rules.
- Classify outcomes as win, loss, push, void or pending; postponed/unsettled fixtures remain pending until resolved.
- Report 7-day rolling results: selections, settled count, wins/losses/pushes/voids, hit rate (with denominator), profit/loss, ROI, average odds, closing-line value where available, Brier score and log loss.
- Separate performance by market and confidence band. Show uncertainty and sample size; do not promise a minimum hit rate or profit target.
- Accuracy, calibration, evidence quality and disciplined NO BET decisions take priority over selection volume.

## 11. Data integrity and user-facing claims
- Clearly distinguish historical datasets, current fixture data, live scores, odds and model estimates.
- Historical StatsBomb 2015/16 data is historical research data, not a source of current fixtures, current lineups, injuries or bookmaker odds.
- Show data source, retrieval time and missing-data warnings.
- Never describe any pick as guaranteed, risk-free or certain. Betting involves risk, and even high-probability outcomes can fail.
- Do not mark this policy as operational until the required data integrations, persistent storage, scheduled jobs, settlement logic and end-to-end tests are implemented.
