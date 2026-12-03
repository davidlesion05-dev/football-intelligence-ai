# Football Intelligence AI (FIA)

A football analytics application built around transparent probability estimates and disciplined risk controls.

## Current functionality

- Retrieves fixtures for a selected date using API-Football.
- Calculates 1X2, Over/Under 2.5, BTTS and likely correct scores from user-supplied expected goals.
- Displays clear limitations so estimates are not mistaken for verified predictions.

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

4. Enter your API-Football key in the sidebar when prompted.

## Deploy free with Streamlit Community Cloud

1. Open https://share.streamlit.io/ and sign in with GitHub.
2. Deploy this repository: `davidlesion05-dev/football-intelligence-ai`.
3. Set the main file path to `app.py`.
4. In the app's **Settings → Secrets**, add:

   ```toml
   API_FOOTBALL_KEY = "YOUR_API_FOOTBALL_KEY"
   ```

Keep the real key private. Never commit it to this repository or paste it into public issues.

## Model limitations and roadmap

The current expected-goals calculator is an initial prototype, not a fully automated prediction engine. It does not yet estimate team attack/defence strength from historical results, verify lineups or injuries, compare bookmaker odds, rank daily picks, model corners/cards, store results, or run scheduled daily jobs.

Those features should be added in stages and validated with chronological out-of-sample backtesting, calibration, Brier score and log loss. No prediction is guaranteed and no betting profit is promised.
