import math
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo
import requests
import streamlit as st
import pandas as pd


st.set_page_config(page_title="Football Intelligence AI", page_icon="⚽", layout="wide")

API_URL = "https://v3.football.api-sports.io"
TIMEZONE = "Africa/Dar_es_Salaam"
EAT = ZoneInfo(TIMEZONE)
COMPLETED_STATUSES = {"FT", "AET", "PEN"}


def api_get(api_key: str, endpoint: str, params: dict):
    response = requests.get(
        f"{API_URL}/{endpoint}",
        headers={"x-apisports-key": api_key},
        params=params,
        timeout=25,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("errors"):
        raise RuntimeError(str(payload["errors"]))
    return payload.get("response", [])


@st.cache_data(ttl=900, show_spinner=False)
def load_fixtures(api_key: str, match_date: date):
    return api_get(
        api_key,
        "fixtures",
        {"date": match_date.isoformat(), "timezone": TIMEZONE},
    )


def format_kickoff_eat(value: str):
    """Convert an API ISO timestamp to the official EAT timezone."""
    if not value:
        return "Time unavailable"
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=ZoneInfo("UTC"))
    return parsed.astimezone(EAT).strftime("%d %b %Y, %H:%M EAT")


@st.cache_data(ttl=3600, show_spinner=False)
def load_recent_matches(api_key: str, team_id: int):
    # Free-plan compatible: use a date range instead of the premium "last" filter.
    # Retrieve a rolling 120-day window, then select the latest completed matches locally.
    today_eat = datetime.now(EAT).date()
    from_date = today_eat - timedelta(days=120)
    # API-Football requires a season parameter for team fixture queries.
    # Use the conventional July-to-June season start year.
    season = today_eat.year if today_eat.month >= 7 else today_eat.year - 1
    matches = api_get(
        api_key,
        "fixtures",
        {
            "team": team_id,
            "season": season,
            "from": from_date.isoformat(),
            "to": today_eat.isoformat(),
            "timezone": TIMEZONE,
        },
    )
    completed = [
        item for item in matches
        if item.get("fixture", {}).get("status", {}).get("short") in COMPLETED_STATUSES
        and item.get("goals", {}).get("home") is not None
        and item.get("goals", {}).get("away") is not None
        and "friendly" not in str(item.get("league", {}).get("name", "")).lower()
    ]
    completed.sort(
        key=lambda item: item.get("fixture", {}).get("timestamp", 0),
        reverse=True,
    )
    return completed[:10]


API_NINJAS_URL = "https://api.api-ninjas.com/v1/soccermatches"
API_NINJAS_TEAMS_URL = "https://api.api-ninjas.com/v1/sportsteams"
API_NINJAS_CLUBS_URL = "https://api.api-ninjas.com/v1/soccerclubs"


def normalize_team_name(value: str):
    """Normalize accents and common club prefixes for safe team-name matching."""
    import re
    import unicodedata
    value = unicodedata.normalize("NFKD", str(value or ""))
    value = "".join(char for char in value if not unicodedata.combining(char))
    value = re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()
    tokens = [token for token in value.split() if token not in {
        "fc", "cf", "afc", "sc", "sv", "ac", "as", "cd", "ud", "fk", "sk", "nk", "bk"
    }]
    return " ".join(tokens)


def ninjas_league_slug(league_name: str):
    """Map only explicit competition names to API Ninjas league codes; never guess from generic labels."""
    name = normalize_team_name(league_name)
    mappings = [
        (("english premier league", "premier league england", "premier league"), "epl"),
        (("spanish la liga", "la liga", "laliga"), "laliga"),
        (("2 bundesliga", "bundesliga 2"), "bundesliga2"),
        (("bundesliga",), "bundesliga"),
        (("italian serie b", "serie b italy"), "serieb"),
        (("serie a italy", "italian serie a"), "seriea"),
        (("ligue 2 france",), "ligue2"),
        (("ligue 1 france", "french ligue 1"), "ligue1"),
        (("english championship", "efl championship"), "championship"),
        (("league one england",), "leagueone"),
        (("league two england",), "leaguetwo"),
        (("scottish premiership",), "scottishpremiership"),
        (("eredivisie",), "eredivisie"),
        (("primeira liga", "liga portugal"), "primeiraliga"),
        (("turkish super lig", "super lig turkey"), "superlig"),
        (("belgian pro league", "jupiler pro league"), "belgianproleague"),
        (("austrian bundesliga",), "austrianbundesliga"),
        (("danish superliga",), "danishsuperliga"),
        (("allsvenskan",), "allsvenskan"),
        (("eliteserien norway", "norwegian eliteserien"), "eliteserien"),
        (("russian premier league",), "rpl"),
        (("saudi pro league", "saudi professional league", "roshn saudi league"), "saudiproleague"),
        (("brasileirao", "brazil serie a"), "brasileirao"),
        (("liga mx", "mexican liga mx"), "ligamx"),
        (("argentina liga profesional", "argentine primera division"), "ligaprofesional"),
        (("major league soccer", "mls"), "mls"),
        (("j1 league",), "j1league"),
        (("uefa champions league", "champions league"), "ucl"),
        (("uefa europa league", "europa league"), "uel"),
        (("uefa conference league", "conference league"), "uecl"),
        (("fa cup",), "facup"),
        (("efl cup", "carabao cup"), "eflcup"),
        (("copa del rey",), "copadelrey"),
        (("dfb pokal",), "dfbpokal"),
        (("coppa italia",), "coppaitalia"),
        (("coupe de france",), "coupedefrance"),
        (("afcon", "africa cup of nations"), "afcon"),
        (("asian cup",), "asiancup"),
        (("fifa world cup", "world cup"), "worldcup"),
        (("copa america",), "copaamerica"),
        (("concacaf champions cup",), "concacafcc"),
        (("copa libertadores", "libertadores"), "libertadores"),
        (("copa sudamericana", "sudamericana"), "sudamericana"),
        (("senegal ligue 1", "ligue 1 senegal", "premier league senegal"), "premiereligue"),
        (("ligue 1", "french ligue 1"), "ligue1"),
    ]
    for phrases, slug in mappings:
        if any(phrase in name for phrase in phrases):
            return slug
    return ""

def _team_candidates(payload):
    if isinstance(payload, dict):
        payload = [payload]
    return payload if isinstance(payload, list) else []


@st.cache_data(ttl=3600, show_spinner=False)
def load_ninjas_recent_matches(api_key: str, team_name: str, league_slug: str = ""):
    """Resolve a verified API Ninjas soccer club and retrieve its current-season matches."""
    headers = {"X-Api-Key": api_key}
    wanted = normalize_team_name(team_name)
    aliases = {
        "bayern munchen": ["Bayern Munich", "FC Bayern Munich", "FC Bayern München"],
        "bayern munich": ["Bayern München", "FC Bayern München", "FC Bayern Munich"],
        "toulouse": ["Toulouse FC", "Toulouse Football Club", "TOU"],
        "penarol": ["Peñarol", "Club Atlético Peñarol"],
        "liverpool montevideo": ["Liverpool FC (Montevideo)", "Liverpool Fútbol Club"],
        "al ahli jeddah": ["Al-Ahli Saudi FC", "Al Ahli Saudi", "Al-Ahli", "Al Ahli"],
        "al-ahli jeddah": ["Al Ahli Jeddah", "Al-Ahli Saudi FC", "Al Ahli Saudi", "Al-Ahli"],
    }
    search_names = list(dict.fromkeys([team_name] + aliases.get(wanted, [])))
    wanted_names = {normalize_team_name(name) for name in search_names}
    resolved_id = None
    resolved_name = team_name
    lookup_errors = []

    # Use the dedicated soccer-club endpoint documented for this API.
    for search_name in search_names:
        try:
            response = requests.get(
                API_NINJAS_CLUBS_URL, headers=headers,
                params={"team": search_name}, timeout=25
            )
            if response.ok:
                for club in _team_candidates(response.json()):
                    if not isinstance(club, dict) or not club.get("team_id"):
                        continue
                    names = [club.get("name"), club.get("short_name"), club.get("abbreviation")]
                    if any(normalize_team_name(name) in wanted_names for name in names if name):
                        resolved_id = club["team_id"]
                        resolved_name = club.get("name") or team_name
                        break
            else:
                lookup_errors.append(
                    f"soccerclubs team lookup HTTP {response.status_code}: {response.text[:250]}"
                )
        except requests.RequestException as exc:
            lookup_errors.append(f"soccerclubs team lookup: {exc}")
        if resolved_id:
            break

    # The provider recommends the unified sportsteams directory for some clubs.
    if not resolved_id:
        for search_name in search_names:
            try:
                response = requests.get(
                    API_NINJAS_TEAMS_URL, headers=headers,
                    params={"sport": "soccer", "team": search_name}, timeout=25
                )
                if response.ok:
                    for club in _team_candidates(response.json()):
                        if not isinstance(club, dict) or club.get("sport") != "soccer" or not club.get("team_id"):
                            continue
                        names = [club.get("name"), club.get("short_name"), club.get("abbreviation")]
                        if any(normalize_team_name(name) in wanted_names for name in names if name):
                            resolved_id = club["team_id"]
                            resolved_name = club.get("name") or team_name
                            break
                else:
                    lookup_errors.append(
                        f"sportsteams team lookup HTTP {response.status_code}: {response.text[:250]}"
                    )
            except requests.RequestException as exc:
                lookup_errors.append(f"sportsteams team lookup: {exc}")
            if resolved_id:
                break

    # If direct lookup misses, inspect the supported competition roster.
    if not resolved_id and league_slug:
        try:
            response = requests.get(
                API_NINJAS_CLUBS_URL, headers=headers,
                params={"league": league_slug}, timeout=25
            )
            if response.ok:
                exact = []
                for club in _team_candidates(response.json()):
                    if not isinstance(club, dict) or not club.get("team_id"):
                        continue
                    names = [club.get("name"), club.get("short_name"), club.get("abbreviation")]
                    if any(normalize_team_name(name) in wanted_names for name in names if name):
                        exact.append(club)
                unique_ids = {club["team_id"] for club in exact}
                if len(unique_ids) == 1:
                    resolved_id = exact[0]["team_id"]
                    resolved_name = exact[0].get("name") or team_name
            else:
                lookup_errors.append(
                    f"soccerclubs {league_slug} roster HTTP {response.status_code}: {response.text[:250]}"
                )
        except requests.RequestException as exc:
            lookup_errors.append(f"soccerclubs roster: {exc}")

    # Last directory fallback: scan the unified soccer roster for the mapped competition.
    if not resolved_id and league_slug:
        try:
            response = requests.get(
                API_NINJAS_TEAMS_URL, headers=headers,
                params={"sport": "soccer", "league": league_slug}, timeout=25
            )
            if response.ok:
                exact = []
                for club in _team_candidates(response.json()):
                    if not isinstance(club, dict) or club.get("sport") != "soccer" or not club.get("team_id"):
                        continue
                    names = [club.get("name"), club.get("short_name"), club.get("abbreviation")]
                    if any(normalize_team_name(name) in wanted_names for name in names if name):
                        exact.append(club)
                unique_ids = {club["team_id"] for club in exact}
                if len(unique_ids) == 1:
                    resolved_id = exact[0]["team_id"]
                    resolved_name = exact[0].get("name") or team_name
            else:
                lookup_errors.append(
                    f"sportsteams {league_slug} roster HTTP {response.status_code}: {response.text[:250]}"
                )
        except requests.RequestException as exc:
            lookup_errors.append(f"sportsteams roster: {exc}")

    if not resolved_id:
        detail = "; ".join(lookup_errors) or "No exact team match in the provider's soccer-club directory."
        raise RuntimeError(
            f"FIA could not resolve '{team_name}' to a verified API Ninjas soccer team ID. "
            f"Competition code checked: {league_slug or 'not supported/mapped'}. "
            f"Provider lookup detail: {detail}"
        )

    params = {"team": resolved_id}
    response = requests.get(API_NINJAS_URL, headers=headers, params=params, timeout=25)
    if not response.ok:
        detail = response.text[:700].strip()
        raise RuntimeError(
            f"API Ninjas could not return recent matches for '{team_name}' "
            f"(HTTP {response.status_code}). Provider message: {detail or 'No details returned.'} "
            f"Verified team ID: {resolved_id}; competition code: {league_slug or 'none'}."
        )
    payload = response.json()
    if isinstance(payload, dict) and payload.get("error"):
        raise RuntimeError(str(payload["error"]))
    if not isinstance(payload, list):
        raise RuntimeError("API Ninjas returned an unexpected match-history response.")
    completed = [
        item for item in payload
        if item.get("status") == "final"
        and isinstance(item.get("home_score"), (int, float))
        and isinstance(item.get("away_score"), (int, float))
        and item.get("league") != "friendlies"
    ]
    completed.sort(key=lambda item: item.get("start_time", ""), reverse=True)
    return completed[:10], resolved_name


def poisson_probs(lam: float, max_goals: int = 10):
    lam = max(0.05, min(float(lam), 5.0))
    probs = [
        math.exp(-lam) * lam**k / math.factorial(k)
        for k in range(max_goals + 1)
    ]
    total = sum(probs)
    return [p / total for p in probs]


def analyse(home_xg: float, away_xg: float):
    hp, ap = poisson_probs(home_xg), poisson_probs(away_xg)
    home = draw = away = over15 = over25 = over35 = under35 = under45 = btts = 0.0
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
            if h + a >= 2:
                over15 += p
            if h + a >= 3:
                over25 += p
            if h + a >= 4:
                over35 += p
            if h + a <= 3:
                under35 += p
            if h + a <= 4:
                under45 += p
            if h > 0 and a > 0:
                btts += p
            scorelines.append((p, f"{h}-{a}"))
    scorelines.sort(reverse=True)
    return {
        "Home win": home,
        "Draw": draw,
        "Away win": away,
        "Over 1.5": over15,
        "Over 2.5": over25,
        "Under 2.5": 1 - over25,
        "Over 3.5": over35,
        "Under 3.5": under35,
        "Under 4.5": under45,
        "Double Chance 1X": home + draw,
        "Double Chance X2": away + draw,
        "BTTS Yes": btts,
        "BTTS No": 1 - btts,
        "Top scores": scorelines[:5],
    }


def team_form(matches, team_id: int):
    scored, conceded, wins, draws, losses = [], [], 0, 0, 0
    home_scored, home_conceded, away_scored, away_conceded = [], [], [], []
    clean_sheets = failed_to_score = 0
    rows = []
    for item in matches:
        teams = item.get("teams", {})
        goals = item.get("goals", {})
        is_home = teams.get("home", {}).get("id") == team_id
        gf = goals.get("home") if is_home else goals.get("away")
        ga = goals.get("away") if is_home else goals.get("home")
        if gf is None or ga is None:
            continue
        gf, ga = float(gf), float(ga)
        scored.append(gf)
        conceded.append(ga)
        if is_home:
            home_scored.append(gf)
            home_conceded.append(ga)
        else:
            away_scored.append(gf)
            away_conceded.append(ga)
        clean_sheets += int(ga == 0)
        failed_to_score += int(gf == 0)
        if gf > ga:
            outcome = "W"
            wins += 1
        elif gf == ga:
            outcome = "D"
            draws += 1
        else:
            outcome = "L"
            losses += 1
        opponent = teams.get("away" if is_home else "home", {}).get("name", "Opponent")
        rows.append({
            "Date": format_kickoff_eat(item.get("fixture", {}).get("date", "")),
            "Opponent": opponent,
            "Venue": "Home" if is_home else "Away",
            "Score": f"{int(goals.get('home'))}-{int(goals.get('away'))}",
            "Result": outcome,
        })
    if not scored:
        raise ValueError("No completed matches with score data were returned for this team.")
    mean = lambda values: sum(values) / len(values) if values else None
    return {
        "played": len(scored),
        "gf": mean(scored),
        "ga": mean(conceded),
        "record": f"{wins}W {draws}D {losses}L",
        "clean_sheet_rate": clean_sheets / len(scored),
        "failed_to_score_rate": failed_to_score / len(scored),
        "home_gf": mean(home_scored),
        "home_ga": mean(home_conceded),
        "away_gf": mean(away_scored),
        "away_ga": mean(away_conceded),
        "rows": rows,
    }


def team_form_ninjas(matches, team_name: str):
    """Summarise API Ninjas matches; team identity is matched by normalized name."""
    target = normalize_team_name(team_name)
    scored, conceded, wins, draws, losses = [], [], 0, 0, 0
    home_scored, home_conceded, away_scored, away_conceded = [], [], [], []
    clean_sheets = failed_to_score = 0
    rows = []
    for item in matches:
        home = item.get("home_team", {}) or {}
        away = item.get("away_team", {}) or {}
        is_home = normalize_team_name(home.get("name", "")) == target
        is_away = normalize_team_name(away.get("name", "")) == target
        if not (is_home or is_away):
            continue
        home_goals, away_goals = item.get("home_score"), item.get("away_score")
        if not isinstance(home_goals, (int, float)) or not isinstance(away_goals, (int, float)):
            continue
        gf, ga = (float(home_goals), float(away_goals)) if is_home else (float(away_goals), float(home_goals))
        scored.append(gf)
        conceded.append(ga)
        if is_home:
            home_scored.append(gf)
            home_conceded.append(ga)
        else:
            away_scored.append(gf)
            away_conceded.append(ga)
        clean_sheets += int(ga == 0)
        failed_to_score += int(gf == 0)
        if gf > ga:
            outcome = "W"
            wins += 1
        elif gf == ga:
            outcome = "D"
            draws += 1
        else:
            outcome = "L"
            losses += 1
        opponent = (away if is_home else home).get("name", "Opponent")
        start_time = item.get("start_time", "")
        rows.append({
            "Date": format_kickoff_eat(start_time),
            "Competition": item.get("league", "Unknown"),
            "Opponent": opponent,
            "Venue": "Home" if is_home else "Away",
            "Score": f"{int(home_goals)}-{int(away_goals)}",
            "Result": outcome,
        })
    if not scored:
        raise ValueError(f"API Ninjas returned no completed current-season matches matching '{team_name}'. Check competition coverage or team-name matching.")
    mean = lambda values: sum(values) / len(values) if values else None
    return {
        "played": len(scored),
        "gf": mean(scored),
        "ga": mean(conceded),
        "record": f"{wins}W {draws}D {losses}L",
        "clean_sheet_rate": clean_sheets / len(scored),
        "failed_to_score_rate": failed_to_score / len(scored),
        "home_gf": mean(home_scored),
        "home_ga": mean(home_conceded),
        "away_gf": mean(away_scored),
        "away_ga": mean(away_conceded),
        "rows": rows,
    }


def estimate_goal_rates(home_form, away_form):
    # Goal-based proxy with modest league-average shrinkage and home advantage.
    # These are NOT provider xG values.
    home_rate = (
        0.40 * home_form["gf"]
        + 0.40 * away_form["ga"]
        + 0.20 * 1.40
    ) * 1.06
    away_rate = (
        0.40 * away_form["gf"]
        + 0.40 * home_form["ga"]
        + 0.20 * 1.15
    )
    return max(0.10, min(home_rate, 4.5)), max(0.10, min(away_rate, 4.5))


def select_market_from_form(home_stats, away_stats):
    """Create transparent goal-rate probabilities and rank common pre-match markets."""
    home_rate, away_rate = estimate_goal_rates(home_stats, away_stats)
    probabilities = analyse(home_rate, away_rate)
    candidates = [
        ("Double Chance 1X", probabilities["Double Chance 1X"]),
        ("Double Chance X2", probabilities["Double Chance X2"]),
        ("Home Win", probabilities["Home win"]),
        ("Away Win", probabilities["Away win"]),
        ("Over 1.5 Goals", probabilities["Over 1.5"]),
        ("Over 2.5 Goals", probabilities["Over 2.5"]),
        ("Under 2.5 Goals", probabilities["Under 2.5"]),
        ("Under 3.5 Goals", probabilities["Under 3.5"]),
        ("Under 4.5 Goals", probabilities["Under 4.5"]),
        ("BTTS — Yes", probabilities["BTTS Yes"]),
        ("BTTS — No", probabilities["BTTS No"]),
    ]
    candidates.sort(key=lambda item: item[1], reverse=True)
    return {
        "home_rate": home_rate,
        "away_rate": away_rate,
        "probabilities": probabilities,
        "ranked_markets": candidates,
        "selected_market": candidates[0][0],
        "selected_probability": candidates[0][1],
        "fair_odds": (1 / candidates[0][1]) if candidates[0][1] > 0 else None,
    }


def render_match_card(competition, country, kickoff, home, away, market, odds, status="", probability=None):
    """Render a compact betting-pick card inspired by the user's reference screenshot."""
    import html
    values = [competition, country, kickoff, home, away, market, odds, status]
    competition, country, kickoff, home, away, market, odds, status = [
        html.escape(str(value or "")) for value in values
    ]
    status_html = f'<div class="fia-card-status">{status}</div>' if status else ""
    safety_html = ('<div class="fia-safety-badge">ULTRA SAFETY ✅🎯</div>' if probability is not None and float(probability) >= 80.0 else "")
    card = f"""
    <div class="fia-match-card">
      <div class="fia-card-top">
        <div><div class="fia-league">{competition}</div><div class="fia-country">{country}</div></div>
        <div class="fia-kickoff">◷ &nbsp;{kickoff}</div>
      </div>
      <div class="fia-card-match">
        <div class="fia-team">{home}</div>
        <div class="fia-vs">– : –</div>
        <div class="fia-team">{away}</div>
        <div class="fia-odds"><strong>{odds}</strong><span>odds</span></div>
      </div>
      <div class="fia-market">{market}</div>
      {safety_html}
      {status_html}
    </div>
    """
    st.markdown(card, unsafe_allow_html=True)


def inject_match_card_style():
    st.markdown("""
    <style>
    .fia-match-card {
      background: linear-gradient(145deg, #132747 0%, #10213e 100%);
      border: 1px solid #314665;
      border-radius: 22px;
      padding: 22px 24px 18px;
      margin: 12px 0 22px;
      color: #f4f7ff;
      box-shadow: 0 5px 18px rgba(0,0,0,.16);
    }
    .fia-card-top {display:flex; justify-content:space-between; align-items:center; gap:12px;
      padding-bottom:16px; border-bottom:1px solid #344967;}
    .fia-league {font-size:1.2rem; font-weight:700; color:#f5f7fc;}
    .fia-country {font-size:.98rem; color:#b8c5d9; margin-top:2px;}
    .fia-kickoff {font-size:1rem; color:#d5dfef; white-space:nowrap;}
    .fia-card-match {display:grid; grid-template-columns:minmax(0,1fr) auto minmax(0,1fr) 116px;
      align-items:center; gap:12px; padding:22px 0 14px;}
    .fia-team {font-size:1.05rem; font-weight:650; text-align:center; overflow-wrap:anywhere;}
    .fia-vs {font-size:1.25rem; font-weight:700; color:#dce6f5; white-space:nowrap;}
    .fia-odds {background:#7899df; color:white; border-radius:16px; min-height:92px;
      display:flex; flex-direction:column; justify-content:center; align-items:center;}
    .fia-odds strong {font-size:1.55rem; line-height:1.3;}
    .fia-odds span {font-size:.95rem; opacity:.95;}
    .fia-market {text-align:center; font-size:1.12rem; font-weight:650; color:#f5f8ff;
      background:rgba(28,65,106,.42); border-radius:10px; padding:12px 8px; margin-top:2px;}
    .fia-card-status {text-align:center; font-size:.82rem; color:#c4d0e3; padding-top:10px;}
    .fia-safety-badge {display:table; margin:12px auto 0; padding:7px 14px;
      border-radius:999px; background:rgba(20,145,91,.20); border:1px solid #31c48d;
      color:#74f0b6; font-size:.9rem; font-weight:800; letter-spacing:.35px;}
    @media(max-width:640px) {
      .fia-match-card {padding:16px 14px;}
      .fia-card-match {grid-template-columns:1fr auto 1fr; gap:7px; padding:18px 0 12px;}
      .fia-odds {grid-column:1 / -1; min-height:58px; margin:5px auto 0; width:125px;}
      .fia-team {font-size:.92rem;}
      .fia-vs {font-size:1rem;}
    }
    </style>
    """, unsafe_allow_html=True)


def get_ninjas_secret_key():
    try:
        return st.secrets.get("API_NINJAS_KEY", "")
    except Exception:
        return ""


def get_secret_key():
    try:
        return st.secrets.get("API_FOOTBALL_KEY", "")
    except Exception:
        return ""


st.title("⚽ Football Intelligence AI")
st.caption("Evidence-led football analytics • Transparent estimates, not guarantees")

with st.sidebar:
    now_eat = datetime.now(EAT)
    st.header("FIA clock — EAT")
    st.caption(now_eat.strftime("%A, %d %B %Y • %H:%M:%S EAT"))
    st.divider()
    st.header("Data connection")
    secret_key = get_secret_key()
    api_key = st.text_input(
        "API-Football key",
        value=secret_key,
        type="password",
        help="Store as API_FOOTBALL_KEY in Streamlit Secrets.",
    )
    ninjas_key = get_ninjas_secret_key()
    st.caption("Recent team results: API Ninjas (team-ID lookup)")
    if ninjas_key:
        st.success("API Ninjas key detected")
    else:
        st.warning("Add API_NINJAS_KEY in Streamlit Secrets to enable current-season team form.")
    date_mode = st.radio("Fixture date", ["Today", "Tomorrow", "Choose date"], index=0)
    if date_mode == "Today":
        selected_date = now_eat.date()
    elif date_mode == "Tomorrow":
        selected_date = now_eat.date() + timedelta(days=1)
    else:
        selected_date = st.date_input("Select fixture date", value=now_eat.date())
    st.caption(f"Selected date: {selected_date.strftime('%A, %d %B %Y')} (EAT)")
    fetch = st.button("Load fixtures", type="primary", use_container_width=True)
    st.divider()
    st.caption("Keep your API key private. Never commit it to GitHub.")

tab_fixtures, tab_model, tab_vip, tab_report, tab_method = st.tabs(
    ["Fixtures", "Match intelligence", "Daily VIP", "Imported VIP report", "Method & limitations"]
)

if "fia_fixtures" not in st.session_state:
    st.session_state.fia_fixtures = []
if "fia_fixture_date" not in st.session_state:
    st.session_state.fia_fixture_date = None

if fetch:
    if not api_key:
        st.error("Add your API-Football key in Streamlit Secrets or the sidebar.")
    else:
        try:
            with st.spinner("Retrieving fixtures..."):
                st.session_state.fia_fixtures = load_fixtures(api_key, selected_date)
                st.session_state.fia_fixture_date = selected_date
        except requests.HTTPError as exc:
            st.error(f"API request failed: {exc}. Check your key, subscription limits and API status.")
        except Exception as exc:
            st.error(f"Could not load fixtures: {exc}")

with tab_fixtures:
    st.subheader("Worldwide fixtures")
    fixtures = st.session_state.fia_fixtures
    if st.session_state.fia_fixture_date:
        st.caption(f"Showing provider coverage for {st.session_state.fia_fixture_date.strftime('%A, %d %B %Y')} (EAT)")
    if fixtures:
        rows = []
        for item in fixtures:
            teams = item.get("teams", {})
            league = item.get("league", {})
            fixture = item.get("fixture", {})
            status = fixture.get("status", {})
            rows.append({
                "Date & kick-off (EAT)": format_kickoff_eat(fixture.get("date", "")),
                "League": league.get("name", ""),
                "Home": teams.get("home", {}).get("name", ""),
                "Away": teams.get("away", {}).get("name", ""),
                "Status": status.get("long", ""),
            })
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.success(f"Retrieved {len(rows)} fixtures.")
    else:
        st.info("Choose a date in the sidebar and tap Load fixtures.")

with tab_model:
    st.subheader("Automatic team-form analysis")
    fixtures = st.session_state.fia_fixtures
    if not fixtures:
        st.info("Load fixtures first. Then select a match here for automatic recent-form analysis.")
    elif not api_key:
        st.warning("Your API-Football key is not available. Add it in Streamlit Secrets.")
    elif not ninjas_key:
        st.warning("Add API_NINJAS_KEY in Streamlit Secrets before analysing recent team form.")
    else:
        options = {}
        for index, item in enumerate(fixtures):
            teams = item.get("teams", {})
            league = item.get("league", {})
            home_name = teams.get("home", {}).get("name", "Home")
            away_name = teams.get("away", {}).get("name", "Away")
            label = f"{home_name} vs {away_name} — {league.get('name', 'Unknown league')}"
            options[label] = index
        selected_label = st.selectbox("Select a fixture", list(options.keys()))
        selected_fixture = fixtures[options[selected_label]]
        home_team = selected_fixture.get("teams", {}).get("home", {})
        away_team = selected_fixture.get("teams", {}).get("away", {})
        home_id, away_id = home_team.get("id"), away_team.get("id")

        if st.button("Analyse selected match", type="primary"):
            if not home_id or not away_id:
                st.error("The provider did not return valid team IDs for this fixture.")
            else:
                try:
                    with st.spinner("Retrieving each team's latest completed matches..."):
                        home_name = home_team.get("name", "")
                        away_name = away_team.get("name", "")
                        league_slug = ninjas_league_slug(selected_fixture.get("league", {}).get("name", ""))
                        home_matches, home_match_name = load_ninjas_recent_matches(ninjas_key, home_name, league_slug or "")
                        away_matches, away_match_name = load_ninjas_recent_matches(ninjas_key, away_name, league_slug or "")
                        home_stats = team_form_ninjas(home_matches, home_match_name)
                        away_stats = team_form_ninjas(away_matches, away_match_name)
                        home_rate, away_rate = estimate_goal_rates(home_stats, away_stats)
                        model = analyse(home_rate, away_rate)
                    st.markdown(f"### {home_team.get('name')} vs {away_team.get('name')}")
                    st.caption("Recent form source: API Ninjas current-season results. FIA requires a verified provider club ID and reports unsupported teams instead of guessing. Up to ten latest completed non-friendly matches.")
                    c1, c2 = st.columns(2)
                    with c1:
                        st.markdown(f"**{home_team.get('name')}**")
                        st.metric("Recent record", home_stats["record"])
                        st.metric("Goals scored / match", f"{home_stats['gf']:.2f}")
                        st.metric("Goals conceded / match", f"{home_stats['ga']:.2f}")
                        st.metric("Clean-sheet rate", f"{home_stats['clean_sheet_rate']:.0%}")
                        st.metric("Failed-to-score rate", f"{home_stats['failed_to_score_rate']:.0%}")
                        st.caption(f"Home GF/GA: {home_stats['home_gf'] if home_stats['home_gf'] is not None else 'n/a'} / {home_stats['home_ga'] if home_stats['home_ga'] is not None else 'n/a'} • Away GF/GA: {home_stats['away_gf'] if home_stats['away_gf'] is not None else 'n/a'} / {home_stats['away_ga'] if home_stats['away_ga'] is not None else 'n/a'}")
                        st.metric("Estimated goals", f"{home_rate:.2f}")
                        st.dataframe(pd.DataFrame(home_stats["rows"]), use_container_width=True, hide_index=True)
                    with c2:
                        st.markdown(f"**{away_team.get('name')}**")
                        st.metric("Recent record", away_stats["record"])
                        st.metric("Goals scored / match", f"{away_stats['gf']:.2f}")
                        st.metric("Goals conceded / match", f"{away_stats['ga']:.2f}")
                        st.metric("Clean-sheet rate", f"{away_stats['clean_sheet_rate']:.0%}")
                        st.metric("Failed-to-score rate", f"{away_stats['failed_to_score_rate']:.0%}")
                        st.caption(f"Home GF/GA: {away_stats['home_gf'] if away_stats['home_gf'] is not None else 'n/a'} / {away_stats['home_ga'] if away_stats['home_ga'] is not None else 'n/a'} • Away GF/GA: {away_stats['away_gf'] if away_stats['away_gf'] is not None else 'n/a'} / {away_stats['away_ga'] if away_stats['away_ga'] is not None else 'n/a'}")
                        st.metric("Estimated goals", f"{away_rate:.2f}")
                        st.dataframe(pd.DataFrame(away_stats["rows"]), use_container_width=True, hide_index=True)

                    st.markdown("#### Estimated market probabilities")
                    market_rows = [
                        ("1 — Home win", model["Home win"]),
                        ("X — Draw", model["Draw"]),
                        ("2 — Away win", model["Away win"]),
                        ("Over 1.5", model["Over 1.5"]),
                        ("Over 2.5", model["Over 2.5"]),
                        ("Under 2.5", model["Under 2.5"]),
                        ("Over 3.5", model["Over 3.5"]),
                        ("BTTS Yes", model["BTTS Yes"]),
                        ("BTTS No", model["BTTS No"]),
                    ]
                    metric_cols = st.columns(3)
                    for idx, (market, probability) in enumerate(market_rows):
                        metric_cols[idx % 3].metric(market, f"{probability:.1%}")
                    st.markdown("#### Most likely correct scores")
                    score_df = pd.DataFrame([
                        {"Score": score, "Model probability": f"{prob:.1%}"}
                        for prob, score in model["Top scores"]
                    ])
                    st.dataframe(score_df, use_container_width=True, hide_index=True)
                    st.warning(
                        "These are preliminary goal-based estimates derived from recent results, "
                        "not true xG, bookmaker odds or validated betting recommendations. "
                        "They do not yet account for injuries, lineups, opponent strength or competition context."
                    )
                except requests.HTTPError as exc:
                    response = getattr(exc, "response", None)
                    detail = response.text[:500].strip() if response is not None else str(exc)
                    st.error(f"Team data request failed: {detail or str(exc)}")
                except Exception as exc:
                    error_text = str(exc)
                    if "no completed current-season matches matching" in error_text:
                        st.error(error_text)
                        st.info("FIA has not generated a prediction. The selected team may not be covered by API Ninjas, or its name may not match the provider's club record.")
                    else:
                        st.error(f"Could not analyse this match: {exc}")

with tab_vip:
    st.subheader("Daily VIP screening")
    report_date = st.session_state.fia_fixture_date or datetime.now(EAT).date()
    st.caption(f"Daily screening date: {report_date.strftime('%A, %d %B %Y')} • Africa/Dar_es_Salaam (EAT)")
    st.metric("Daily candidate games", f"{min(7, len(st.session_state.fia_fixtures))} / 7")

    st.markdown("### Automatic market analysis")
    current_fixtures = st.session_state.fia_fixtures
    if not current_fixtures:
        st.info("Load today's fixtures in the sidebar. FIA will then analyse the available matches.")
    elif not ninjas_key:
        st.warning(
            "Daily VIP recent-form analysis needs API_NINJAS_KEY in Streamlit Secrets. "
            "Add it privately in Streamlit Cloud; never paste the key into chat or GitHub."
        )
    else:
        ranked_fixtures = sorted(
            current_fixtures,
            key=lambda item: item.get("fixture", {}).get("timestamp", 0)
        )[:7]
        st.caption(
            "FIA analyses up to seven fixtures using each team's latest completed results "
            "from API Ninjas current-season results and its Poisson goal model. Markets are ranked by estimated probability. "
            "These are model estimates, not guarantees or bookmaker value signals."
        )
        inject_match_card_style()
        analysis_results = []
        progress = st.progress(0, text="Preparing match analysis...")
        for index, item in enumerate(ranked_fixtures):
            teams = item.get("teams", {})
            league = item.get("league", {})
            fixture = item.get("fixture", {})
            home_team = teams.get("home", {})
            away_team = teams.get("away", {})
            home_name = home_team.get("name", "Home")
            away_name = away_team.get("name", "Away")
            try:
                league_slug = ninjas_league_slug(league.get("name", ""))
                home_matches, home_match_name = load_ninjas_recent_matches(ninjas_key, home_name, league_slug or "")
                away_matches, away_match_name = load_ninjas_recent_matches(ninjas_key, away_name, league_slug or "")
                home_stats = team_form_ninjas(home_matches, home_match_name)
                away_stats = team_form_ninjas(away_matches, away_match_name)
                result = select_market_from_form(home_stats, away_stats)
                result.update({
                    "competition": league.get("name", "Competition"),
                    "country": league.get("country", ""),
                    "kickoff": format_kickoff_eat(fixture.get("date", "")),
                    "home": home_name,
                    "away": away_name,
                    "home_played": home_stats["played"],
                    "away_played": away_stats["played"],
                    "home_form": home_stats["record"],
                    "away_form": away_stats["record"],
                    "status": "MODEL ESTIMATE • BOOKMAKER ODDS NOT CONNECTED",
                    "error": None,
                })
                analysis_results.append(result)
            except Exception as exc:
                analysis_results.append({
                    "competition": league.get("name", "Competition"),
                    "country": league.get("country", ""),
                    "kickoff": format_kickoff_eat(fixture.get("date", "")),
                    "home": home_name,
                    "away": away_name,
                    "error": str(exc),
                })
            progress.progress((index + 1) / max(1, len(ranked_fixtures)),
                               text=f"Analysing {index + 1} of {len(ranked_fixtures)} matches...")
        progress.empty()

        successful = [item for item in analysis_results if not item.get("error")]
        successful.sort(key=lambda item: item["selected_probability"], reverse=True)
        if successful:
            st.markdown("#### Ranked market selections")
            for rank, result in enumerate(successful, start=1):
                probability_pct = result["selected_probability"] * 100
                fair_odds = result["fair_odds"]
                render_match_card(
                    result["competition"], result["country"], result["kickoff"],
                    result["home"], result["away"], result["selected_market"],
                    "Odds unavailable",
                    f"MODEL ESTIMATE • {probability_pct:.1f}% • Fair odds {fair_odds:.2f} • Bookmaker price not connected",
                    probability=None,
                )
                with st.expander(f"Rank #{rank} — model evidence: {result['home']} vs {result['away']}"):
                    st.write(
                        f"Recent sample: {result['home']} {result['home_form']} "
                        f"({result['home_played']} matches); {result['away']} {result['away_form']} "
                        f"({result['away_played']} matches)."
                    )
                    st.write(
                        f"Estimated goals: {result['home']} {result['home_rate']:.2f}; "
                        f"{result['away']} {result['away_rate']:.2f}. "
                        "These are goal-average proxies, not provider xG."
                    )
                    market_table = [
                        {"Market": name, "Model probability": f"{prob * 100:.1f}%",
                         "Fair odds": f"{(1 / prob):.2f}" if prob > 0 else "—"}
                        for name, prob in result["ranked_markets"][:6]
                    ]
                    st.dataframe(pd.DataFrame(market_table), use_container_width=True, hide_index=True)
            st.warning(
                "Important: FIA now selects markets from its own form-based model, but live bookmaker odds, "
                "injuries, confirmed lineups and independent probability calibration are not yet integrated. "
                "Fair odds are model-implied prices, not prices offered by a bookmaker. The 80% badge is a "
                "numerical threshold only and does not mean a bet is safe."
            )
        failed = [item for item in analysis_results if item.get("error")]
        if failed:
            st.markdown("#### Matches FIA could not analyse")
            for item in failed:
                st.caption(
                    f"{item['home']} vs {item['away']} — analysis unavailable: {item['error']}"
                )
        if not successful:
            st.error("No match had enough usable recent-results data for FIA to calculate a market probability.")

    st.markdown("#### Required VIP report format")
    st.caption("Every approved or fallback selection must use this full report structure. Unknown or unavailable evidence is explicitly labelled; model estimates are never presented as verified facts.")
    report_template = [
        {"Section": "Header", "Required fields": "Quantitative Evaluation & Market Selection; report date (DD/MM/YYYY); competitions screened; model methods actually used"},
        {"Section": "Ranked pick", "Required fields": "Rank; match; competition; kick-off EAT; selected market; alternative market"},
        {"Section": "Recent form", "Required fields": "Last 5–10 competitive matches; home/away splits; goals for/against; clean sheets; failed-to-score"},
        {"Section": "H2H", "Required fields": "At least 5 relevant meetings where available; sample size and dates; otherwise state unavailable"},
        {"Section": "Chance quality", "Required fields": "xG, xGA, non-penalty xG, expected threat, attack/defence ratings; clearly distinguish unavailable data from goal-based proxies"},
        {"Section": "Context", "Required fields": "League position; competition; injuries; suspensions; probable/confirmed lineups; tactics; motivation; fatigue; rotation; first/second-half trends"},
        {"Section": "Quantitative metrics", "Required fields": "Model/ensemble probability; confidence interval; fair odds; bookmaker odds from up to 3+ verified books; overround; normalized implied probability; EV/value; CLV where available"},
        {"Section": "Risk", "Required fields": "Confidence tier; data reliability; model disagreement; correlation; main failure scenario; staking only after validation"},
        {"Section": "Rejected fixtures", "Required fields": "Match; rejection reason such as missing evidence, contradictory form, lineup uncertainty, poor price or negative EV"},
        {"Section": "7-day audit", "Required fields": "Settled picks; wins/losses/voids; hit rate; ROI/yield; closing-line value; Brier score; log loss; max drawdown; sample size"},
    ]
    st.dataframe(pd.DataFrame(report_template), use_container_width=True, hide_index=True)
    st.markdown("#### Rejected fixtures and reasons")
    st.info("The report must list notable rejected matches and the specific reason. This section remains empty until fixture research and market-price checks are connected; FIA must not invent rejection evidence.")
    st.markdown("#### Weekly performance tracking — rolling 7 days")
    st.write("Required weekly report: minimum and ideal targets are monitoring goals, not promised outcomes. Track settled sample size, wins, losses, voids, hit rate, net units, ROI/yield, CLV, Brier score, log loss and maximum drawdown. Do not claim a target was met without settled records.")
    
    st.markdown("#### Markets to evaluate when data is connected")
    st.write(
        "Double chance (1X, X2, 12), 1X2, draw-no-bet, team over 0.5 goals, "
        "Under 4.5, Over 1.5, team Under 2.5 and clean-sheet markets. "
        "Markets are listed for evaluation; no unverified market price or probability is represented as confirmed."
    )
    st.markdown("#### Model and risk-control roadmap")
    st.write(
        "Weighted/exponential form, attack and defence ratings, Elo, Poisson, "
        "bivariate Poisson, Dixon–Coles, Negative Binomial, Bayesian updating, "
        "logistic regression, Monte Carlo, opponent adjustment, model disagreement, "
        "correlation control and fractional Kelly are not yet implemented as a validated ensemble. "
        "No staking instruction or probability-of-ruin estimate will be issued without a validated "
        "model, verified odds, bankroll assumptions and settled historical records."
    )
    st.markdown("#### Reporting and performance audit")
    st.write(
        "Policy targets: publish the daily report at 09:00 EAT and audit the previous day's "
        "selections at 05:00 EAT. These are not yet automated jobs. Seven-day hit rate, "
        "yield, ROI, closing-line value, Brier score, log loss and maximum drawdown require "
        "durable pick records and settlement data; they are not currently being tracked."
    )
    st.caption(
        "FIA's daily board aims to display up to seven ranked selections whenever fixtures are available. "
        "It does not use a separate NO BET strategy or stop the board because a candidate misses an approval check. "
        "Candidates with missing research or odds remain visible and are clearly marked provisional or fallback; "
        "they must not be described as validated or ultra-safe. If fewer than seven fixtures are returned, "
        "FIA displays only those available."
    )


with tab_report:
    st.subheader("Quantitative Evaluation & Market Selection")
    st.caption("Imported report date: 03/12/2026 • All analysis below was supplied by the user and has not been independently verified by FIA.")
    st.warning(
        "Evidence-integrity notice: this is an imported historical report, not a live verified recommendation. "
        "The listed model methods, form records, team news, probabilities, bookmaker prices and weekly results "
        "have not been reproduced or audited by the current FIA code."
    )
    st.markdown("### Approved VIP selections — imported claims")
    imported_picks = [
        {"Rank": 1, "Kick-off (EAT)": "22:00 (verify; fixture source previously indicated 23:00)", "Competition": "Netherlands — KNVB Beker, Round 2", "Match": "Ajax vs FC Den Bosch", "Selected market": "Ajax Double Chance (1X) & Over 1.5 Goals", "Reported probability": "88.6%", "Fair odds": "1.13", "Exact combo odds": "Not verified", "Reference price supplied": "1.10 — Ajax straight win only"},
        {"Rank": 2, "Kick-off (EAT)": "20:30 (verify)", "Competition": "Saudi Pro League, Matchday 14", "Match": "Al-Hilal vs Al Diriyah", "Selected market": "Al-Hilal Double Chance (1X) & Over 1.5 Goals", "Reported probability": "85.4%", "Fair odds": "1.17", "Exact combo odds": "Not supplied", "Reference price supplied": "Not supplied"},
        {"Rank": 3, "Kick-off (EAT)": "23:00 (verify)", "Competition": "Italy — Coppa Italia, Round of 16", "Match": "Juventus vs Sassuolo", "Selected market": "Juventus Double Chance (1X) & Under 4.5 Goals", "Reported probability": "84.8%", "Fair odds": "1.18", "Exact combo odds": "Not verified", "Reference price supplied": "1.29–1.33 — Juventus straight win only"},
        {"Rank": 4, "Kick-off (EAT)": "20:00 (verify)", "Competition": "Croatian Football League (HNL)", "Match": "HNK Rijeka vs GNK Dinamo Zagreb", "Selected market": "GNK Dinamo Zagreb Double Chance (X2) & Under 4.5 Goals", "Reported probability": "82.5%", "Fair odds": "1.21", "Exact combo odds": "Not supplied", "Reference price supplied": "Not supplied"},
        {"Rank": 5, "Kick-off (EAT)": "23:00 (verify)", "Competition": "England — Premier League, Matchweek 13", "Match": "Tottenham Hotspur vs Fulham", "Selected market": "Tottenham Double Chance (1X) & Under 4.5 Goals", "Reported probability": "81.6%", "Fair odds": "1.23", "Exact combo odds": "Not verified", "Reference price supplied": "1.77–1.81 — Tottenham straight win only"},
        {"Rank": 6, "Kick-off (EAT)": "23:00 (verify)", "Competition": "Spain — Copa del Rey, Round 2", "Match": "SD Amorebieta vs CA Osasuna", "Selected market": "CA Osasuna Double Chance (X2) & Under 4.5 Goals", "Reported probability": "80.4%", "Fair odds": "1.24", "Exact combo odds": "Not verified", "Reference price supplied": "1.46 — Osasuna straight win only"},
        {"Rank": 7, "Kick-off (EAT)": "23:00 (verify)", "Competition": "Spain — Copa del Rey, Round 2", "Match": "Real Jaén CF vs Valencia CF", "Selected market": "Valencia Double Chance (X2) & Over 1.5 Goals", "Reported probability": "79.8%", "Fair odds": "1.25", "Exact combo odds": "Not verified", "Reference price supplied": "1.42 — Valencia straight win only"},
    ]
    inject_match_card_style()
    country_map = {
        "Netherlands — KNVB Beker, Round 2": ("KNVB Beker", "Netherlands"),
        "Saudi Pro League, Matchday 14": ("Saudi Pro League", "Saudi Arabia"),
        "Italy — Coppa Italia, Round of 16": ("Coppa Italia", "Italy"),
        "Croatian Football League (HNL)": ("Croatian HNL", "Croatia"),
        "England — Premier League, Matchweek 13": ("Premier League", "England"),
        "Spain — Copa del Rey, Round 2": ("Copa del Rey", "Spain"),
    }
    for pick in imported_picks:
        league, country = country_map.get(pick["Competition"], (pick["Competition"], ""))
        kickoff = pick["Kick-off (EAT)"].split(" (")[0] + " EAT"
        home, away = pick["Match"].split(" vs ", 1)
        # Only show a price in the odds tile if the exact selected market has a verified price.
        exact_odds = pick["Exact combo odds"]
        odds_display = exact_odds if exact_odds not in {"Not verified", "Not supplied"} else "—"
        render_match_card(
            league, country, kickoff, home, away,
            pick["Selected market"], odds_display,
            f'Rank #{pick["Rank"]} • Reported probability: {pick["Reported probability"]} • Fair odds: {pick["Fair odds"]} • Exact combined-market price: {exact_odds}',
            probability=float(pick["Reported probability"].rstrip("%"))
        )
    with st.expander("View all imported pricing details"):
        st.dataframe(pd.DataFrame(imported_picks), use_container_width=True, hide_index=True)
    st.caption("Critical pricing check: a straight-win price is not the price for a combined market such as 1X & Over 1.5. FIA therefore does not calculate or display EV for these combinations until the exact same market is priced.")
    imported_details = [
        ("1. Ajax vs FC Den Bosch", "Ajax unbeaten in 9 (as supplied); claimed 4 consecutive home wins and 4 home clean sheets; Den Bosch reportedly conceded 2.2 per match in its last 5. Claimed H2H: Ajax 18W-1D-0L at home. Claimed model: 88.6% for 1X & Over 1.5; main risk: cup rotation and a low-scoring 1–0 win."),
        ("2. Al-Hilal vs Al Diriyah", "Report describes Al-Hilal as league leaders and strong at home; Al Diriyah reportedly won 1 of its last 5. H2H sample described as limited. Claimed model: 85.4% for 1X & Over 1.5; main risk: away defensive block producing a 1–0 result."),
        ("3. Juventus vs Sassuolo", "Report states Juventus had lost 0–3 to Como, while Sassuolo were on a five-match losing run and scoreless in three. Claimed H2H: Juventus 17W-4D-5L overall. Claimed model: 84.8% for 1X & Under 4.5; main risk: Sassuolo scoring and an unusually high-scoring cup tie."),
        ("4. HNK Rijeka vs Dinamo Zagreb", "Report gives recent form Rijeka LWLDL and Dinamo WLWWW; projected goals were 1.2 and 1.6 respectively (these are reported estimates, not verified provider xG). Claimed model: 82.5% for X2 & Under 4.5; main risk: home upset or high-scoring derby."),
        ("5. Tottenham vs Fulham", "Report states Tottenham had won 5 of 6 league matches and Fulham were winless in 5; it also notes Fulham's claimed unbeaten run in the last 5 league H2Hs. Claimed model: 81.6% for 1X & Under 4.5; main risk: Fulham upset or an open high-scoring match."),
        ("6. Amorebieta vs Osasuna", "Report gives Amorebieta form W-D-L-L-W and Osasuna recent cup win 6–0; it states limited H2H evidence and expects cup rotation. Claimed model: 80.4% for X2 & Under 4.5; main risk: lower-division home upset or cup variance."),
        ("7. Real Jaén vs Valencia", "Report states Valencia were unbeaten in their last 5 away matches and Real Jaén had conceded in 7 straight. No recent H2H was reported. Claimed model: 79.8% for X2 & Over 1.5; main risk: low-scoring cup tie or home upset."),
    ]
    st.markdown("### Match-by-match notes")
    for heading, detail in imported_details:
        with st.expander(heading):
            st.write(detail)
    st.markdown("### Notable rejections — imported")
    st.write("- FC Emmen vs FC Utrecht: rejected in the supplied report for defensive volatility and possible Utrecht rotation.")
    st.write("- Real Ávila vs Getafe and Atlético Paso vs Sevilla: rejected in the supplied report due to cup variance and incomplete xG/lineup evidence.")
    st.markdown("### Weekly performance tracking — imported claims")
    w1, w2, w3 = st.columns(3)
    w1.metric("Reported record", "14W – 0D – 0L")
    w2.metric("Reported win rate", "100.0%")
    w3.metric("Reported Brier / Log Loss", "0.022 / 0.153")
    st.error("These weekly figures are user-supplied claims only. FIA has no settled-pick ledger or underlying prediction records to validate them. Do not treat this as audited performance.")
    st.markdown("### Validation required before treating these as VIP-approved")
    st.markdown(
        "- Verify every fixture, competition and kick-off time in EAT against the live fixture provider.\n"
        "- Retrieve the exact combined-market price for each selected market; straight-win odds cannot be substituted.\n"
        "- Independently verify recent form, H2H, injuries, suspensions, lineups and xG/xGA.\n"
        "- Reproduce model probabilities from stored inputs and a documented, backtested model.\n"
        "- Recalculate fair odds and EV using the exact same market and verified price.\n"
        "- Reconcile the 14–0–0 record, Brier score and log loss against dated picks and settled outcomes."
    )


with tab_method:
    st.subheader("Current capabilities")
    st.markdown("""
- Retrieves fixtures for a selected date from API-Football.
- Retrieves up to ten latest completed non-friendly matches per team from API Ninjas' current-season dataset (where the competition and team are covered).
- Uses the current EAT date by default, with Today, Tomorrow and manual date selection.
- Converts fixture timestamps to Africa/Dar_es_Salaam and displays exact kick-off date/time in EAT.
- Summarises recent wins, draws, losses, goals scored and goals conceded.
- Produces preliminary 1X2, goal-total, BTTS and correct-score probabilities using a Poisson model.
- Caches recent data temporarily to reduce repeated API calls.

**Data-source boundary:** API-Football supplies the fixture list; API Ninjas supplies current-season completed match history for team-form calculations. The providers use different team identifiers, so FIA matches team records by normalized club name and refuses to predict if a matching sample is unavailable. API Ninjas' free plan does not provide in-progress match scores or permit commercial use.

**Important model boundary:** the current expected-goal inputs are estimates derived from recent actual goals. They are not StatsBomb xG or provider-supplied xG. This first version does not yet adjust for opponent strength, venue-specific form, injuries, suspensions, confirmed lineups, odds or market movement.

**Not implemented yet:** verified xG/xGA, non-penalty xG, expected threat, venue-adjusted opponent strength, H2H research, injury/lineup verification, Elo, bivariate Poisson, Dixon–Coles, Negative Binomial, Bayesian/logistic/Monte Carlo ensemble, corners/cards models, bookmaker comparison, expected value, probability calibration, daily VIP ranking, persistent pick history, settlement audits, backtesting and scheduled reports. The Daily VIP tab displays up to seven fixture candidates; incomplete candidates are labelled provisional or unrated rather than being presented as validated bets. The 09:00 EAT report and 05:00 EAT audit are policy targets only; automated jobs are not active yet.

**Risk controls:** a probability is not a guarantee. The system must be tested on chronological out-of-sample data and calibrated before betting recommendations or staking decisions are enabled. When evidence is incomplete, keep the selection visible but label it provisional and identify the missing information.
""")
