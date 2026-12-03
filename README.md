# Football Intelligence AI (FIA)

FIA is a football analytics platform being developed in stages. It separates historical research from current fixture intelligence and does not describe model estimates as guarantees.

## Current live-fixture prototype

- Retrieves fixtures for a selected date from API-Football.
- Uses the current date in East Africa Time (EAT, `Africa/Dar_es_Salaam`) as the default.
- Supports Today, Tomorrow and manual date selection.
- Displays fixture dates and kick-off times in EAT.
- Retrieves up to ten recent completed matches per team.
- Summarises wins/draws/losses, goals for/against, clean-sheet rate, failed-to-score rate and home/away scoring/conceding splits.
- Produces preliminary Poisson-based 1X2, goal-total, BTTS and correct-score estimates.

These estimates are an early prototype based on recent actual goals. They are not provider xG, and they are not validated betting picks.

## FIA operating policy

See [FIA_OPERATING_POLICY.md](FIA_OPERATING_POLICY.md) for the intended research standard, market evaluation rules, VIP approval controls, daily reporting and audit requirements.

Target schedule:
- Daily candidate report: 09:00 EAT (06:00 UTC).
- Previous-day settlement audit: 05:00 EAT (02:00 UTC).

**The scheduled reports and audits are not active yet.** A schedule is not considered operational until data integrations, durable storage, report generation, settlement processing, retry handling and end-to-end tests are implemented. Hosted cron services can also run late; exact-to-the-minute execution cannot be guaranteed.

## Not implemented in the current prototype

- H2H research and opponent-strength-adjusted ratings.
- Verified xG/xGA, injuries, suspensions and lineup intelligence.
- Elo, bivariate Poisson, Dixon–Coles, Negative Binomial, Bayesian and Monte Carlo production models.
- Bookmaker odds ingestion and comparison, overround, expected value and closing-line value.
- Calibrated confidence classifications and VIP selection approval.
- Durable pick ledger, automatic settlement and 7-day performance reporting.
- Automated daily 09:00 EAT reports and 05:00 EAT audits.

The historical StatsBomb 2015/16 analytics dataset is historical research data. It must not be presented as current fixtures, current team news or live bookmaker information.

## Run locally

1. Install Python 3.10 or newer.
2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Start the dashboard:

   ```bash
   streamlit run app.py
   ```

4. Enter your API-Football key in Streamlit Secrets or the sidebar.

## Deploy with Streamlit Community Cloud

1. Open https://share.streamlit.io/ and sign in with GitHub.
2. Deploy `davidlesion05-dev/football-intelligence-ai`.
3. Set the main file path to `app.py`.
4. In the app's **Settings → Secrets**, add:

   ```toml
   API_FOOTBALL_KEY = "YOUR_API_FOOTBALL_KEY"
   ```

Keep the real key private. Never commit it to this repository or paste it into public issues.

## Validation and risk controls

Before any betting recommendations are enabled, FIA must be tested using chronological out-of-sample backtesting, probability calibration, Brier score, log loss and market-specific performance reports. A high probability is not the same as positive expected value. No selection is guaranteed and no betting profit is promised.
