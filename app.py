import math
from datetime import date
import requests
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Football Intelligence AI", page_icon="⚽", layout="wide")

API_URL = "https://v3.football.api-sports.io"

def poisson_probs(lam: float, max_goals: int = 10):
    probs = [math.exp(-lam) * lam**k / math.factorial(k) for k in range(max_goals + 1)]
    total = sum(probs)
    return [p / total for p in probs]

def analyse(home_xg: float, away_xg: float):
    hp, ap = poisson_probs(home_xg), poisson_probs(away_xg)
    home = draw = away = over25 = btts = 0.0
    scorelines = []
    for h, ph in enumerate(hp):
        for a, pa in enumerate(ap):
            p = ph * pa
            if h > a:
                home += p
            elif h == a:
                draw += p
            else:
                away += p
            if h + a >= 3:
                over25 += p
            if h > 0 and a > 0:
                btts += p
            scorelines.append((p, f"{h}-{a}"))
    scorelines.sort(reverse=True)
    return {
        "Home win": home, "Draw": draw, "Away win": away,
        "Over 2.5": over25, "Under 2.5": 1 - over25,
        "BTTS Yes": btts, "BTTS No": 1 - btts,
        "Top scores": scorelines[:5],
    }

def load_fixtures(api_key: str, match_date: date):
    response = requests.get(
        f"{API_URL}/fixtures",
        headers={"x-apisports-key": api_key},
        params={"date": match_date.isoformat(), "timezone": "Africa/Dar_es_Salaam"},
        timeout=25,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("errors"):
        raise RuntimeError(str(payload["errors"]))
    return payload.get("response", [])

st.title("⚽ Football Intelligence AI")
st.caption("Evidence-led football analytics • Probability estimates, not guarantees")

with st.sidebar:
    st.header("Data connection")
    secret_key = st.secrets.get("API_FOOTBALL_KEY", "") if hasattr(st, "secrets") else ""
    api_key = st.text_input("API-Football key", value=secret_key, type="password",
                            help="For deployment, store this as API_FOOTBALL_KEY in Streamlit Secrets.")
    selected_date = st.date_input("Fixture date", value=date.today())
    fetch = st.button("Load fixtures", type="primary", use_container_width=True)
    st.divider()
    st.caption("Never commit your API key to GitHub. Use Streamlit Secrets.")

tab_fixtures, tab_model, tab_method = st.tabs(["Fixtures", "Match model", "Method & limitations"])

with tab_fixtures:
    st.subheader("Fixtures")
    if fetch:
        if not api_key:
            st.error("Enter your API-Football key in the sidebar, or configure API_FOOTBALL_KEY in Streamlit Secrets.")
        else:
            try:
                with st.spinner("Retrieving fixtures..."):
                    fixtures = load_fixtures(api_key, selected_date)
                if not fixtures:
                    st.info("No fixtures were returned for this date in the provider's available coverage.")
                else:
                    rows = []
                    for item in fixtures:
                        teams = item.get("teams", {})
                        league = item.get("league", {})
                        status = item.get("fixture", {}).get("status", {})
                        rows.append({
                            "Kick-off": item.get("fixture", {}).get("date", ""),
                            "League": league.get("name", ""),
                            "Home": teams.get("home", {}).get("name", ""),
                            "Away": teams.get("away", {}).get("name", ""),
                            "Status": status.get("long", ""),
                        })
                    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
                    st.success(f"Retrieved {len(rows)} fixtures.")
            except requests.HTTPError as exc:
                st.error(f"API request failed: {exc}. Check your key, plan limits and API status.")
            except Exception as exc:
                st.error(f"Could not load fixtures: {exc}")
    else:
        st.info("Choose a date and tap **Load fixtures** to retrieve matches from API-Football.")

with tab_model:
    st.subheader("Individual fixture probability calculator")
    st.warning("This first model requires expected-goal inputs. It does not yet calculate team strengths automatically from historical data.")
    c1, c2 = st.columns(2)
    with c1:
        home_name = st.text_input("Home team", "Home team")
        home_xg = st.number_input("Home expected goals", min_value=0.05, max_value=5.0, value=1.45, step=0.05)
    with c2:
        away_name = st.text_input("Away team", "Away team")
        away_xg = st.number_input("Away expected goals", min_value=0.05, max_value=5.0, value=1.10, step=0.05)
    result = analyse(home_xg, away_xg)
    st.markdown("#### Estimated market probabilities")
    market_rows = [
        ("1", result["Home win"]), ("X", result["Draw"]), ("2", result["Away win"]),
        ("Over 2.5", result["Over 2.5"]), ("Under 2.5", result["Under 2.5"]),
        ("BTTS Yes", result["BTTS Yes"]), ("BTTS No", result["BTTS No"]),
    ]
    cols = st.columns(4)
    for idx, (label, probability) in enumerate(market_rows):
        cols[idx % 4].metric(label, f"{probability:.1%}")
    st.markdown("#### Most likely correct scores")
    score_df = pd.DataFrame(
        [{"Score": score, "Model probability": f"{prob:.1%}"} for prob, score in result["Top scores"]]
    )
    st.dataframe(score_df, use_container_width=True, hide_index=True)
    st.caption(f"Model fixture: {home_name} vs {away_name}. Probabilities are conditional on the supplied expected-goal inputs.")

with tab_method:
    st.subheader("What this version does")
    st.markdown("""
- Retrieves fixtures for a selected date from API-Football when a key is configured.
- Calculates 1X2, Over/Under 2.5, BTTS and likely correct scores from supplied expected goals.
- Keeps the API key out of source code when deployed with Streamlit Secrets.

**Not implemented yet:** automatic team-form and venue-weighted strength estimation, odds comparison, corners/cards models, lineup and injury adjustments, daily ranked selections, persistent history, backtesting and scheduled automation.

**Risk controls:** probabilities are estimates, not certainties. Do not treat a high model probability as a guaranteed bet. The model should be validated on historical out-of-sample data before being used for staking decisions.
""")
