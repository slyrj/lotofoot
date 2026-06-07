"""
Collecteur API-Football (api-football.com via RapidAPI ou direct)
Plan gratuit : 100 req/jour, toutes compétitions
Inscription : https://www.api-football.com/
"""
import httpx
import logging
from datetime import date, timedelta
from config.settings import settings

logger = logging.getLogger("lotofoot.collector")

BASE_URL = "https://v3.football.api-sports.io"
HEADERS = {
    "x-apisports-key": settings.FOOTBALL_API_KEY,
}

# Ligues européennes principales
LIGUES = {
    61:  "Ligue 1",
    39:  "Premier League",
    140: "La Liga",
    135: "Serie A",
    78:  "Bundesliga",
    2:   "Champions League",
    3:   "Europa League",
    848: "Conference League",
    4:   "Euro 2024",
}


def _get(endpoint: str, params: dict) -> dict | None:
    if not settings.FOOTBALL_API_KEY:
        logger.warning("FOOTBALL_API_KEY manquante")
        return None
    try:
        with httpx.Client(timeout=15.0, headers=HEADERS) as client:
            r = client.get(f"{BASE_URL}/{endpoint}", params=params)
            if r.status_code == 200:
                return r.json()
            logger.warning(f"API-Football {r.status_code} sur /{endpoint}")
            return None
    except Exception as e:
        logger.error(f"Erreur API-Football : {e}")
        return None


def fetch_matchs_prochains(jours: int = 3) -> list:
    """
    Récupère tous les matchs des 3 prochains jours pour les ligues ciblées.
    Retourne une liste de dicts normalisés.
    """
    matchs = []
    today = date.today()

    for delta in range(jours):
        jour = today + timedelta(days=delta)
        date_str = jour.strftime("%Y-%m-%d")
        data = _get("fixtures", {"date": date_str, "timezone": "Europe/Paris"})
        if not data:
            continue
        for fix in data.get("response", []):
            league_id = fix.get("league", {}).get("id")
            if league_id not in LIGUES:
                continue
            matchs.append(_normalise_fixture(fix))

    logger.info(f"Matchs récupérés : {len(matchs)}")
    return matchs


def fetch_stats_equipe(team_id: int, league_id: int, saison: int = 2024) -> dict:
    """Récupère stats + forme d'une équipe pour une saison."""
    data = _get("teams/statistics", {
        "team": team_id,
        "league": league_id,
        "season": saison,
    })
    if not data:
        return {}
    r = data.get("response", {})
    if not r:
        return {}

    fixtures = r.get("fixtures", {})
    goals = r.get("goals", {})
    form_str = r.get("form", "")

    played = fixtures.get("played", {}).get("total", 1) or 1
    goals_for = goals.get("for", {}).get("total", {}).get("total", 0) or 0
    goals_against = goals.get("against", {}).get("total", {}).get("total", 0) or 0

    return {
        "forme": form_str[-5:] if form_str else "",
        "buts_marques_moy": round(goals_for / played, 2),
        "buts_encaisses_moy": round(goals_against / played, 2),
    }


def fetch_classement(league_id: int, saison: int = 2024) -> dict:
    """Retourne un dict {team_id: {rang, points}}."""
    data = _get("standings", {"league": league_id, "season": saison})
    if not data:
        return {}
    result = {}
    try:
        standings = data["response"][0]["league"]["standings"][0]
        for entry in standings:
            tid = entry["team"]["id"]
            result[tid] = {
                "rang": entry["rank"],
                "points": entry["points"],
            }
    except (KeyError, IndexError):
        pass
    return result


def _normalise_fixture(fix: dict) -> dict:
    league = fix.get("league", {})
    teams = fix.get("teams", {})
    goals = fix.get("goals", {})
    fixture = fix.get("fixture", {})
    venue = fixture.get("venue", {}) or {}

    # Date/heure
    date_raw = fixture.get("date", "")
    date_part = date_raw[:10] if date_raw else ""
    heure_part = date_raw[11:16] if len(date_raw) > 15 else ""

    return {
        "api_id": fixture.get("id"),
        "competition": league.get("name", ""),
        "competition_id": league.get("id"),
        "saison": str(league.get("season", "")),
        "journee": league.get("round", ""),
        "equipe_dom": teams.get("home", {}).get("name", ""),
        "equipe_dom_id": teams.get("home", {}).get("id"),
        "equipe_dom_logo": teams.get("home", {}).get("logo", ""),
        "equipe_ext": teams.get("away", {}).get("name", ""),
        "equipe_ext_id": teams.get("away", {}).get("id"),
        "equipe_ext_logo": teams.get("away", {}).get("logo", ""),
        "date_match": date_part,
        "heure": heure_part,
        "stade": venue.get("name", ""),
        "score_dom": goals.get("home"),
        "score_ext": goals.get("away"),
        "statut": fix.get("fixture", {}).get("status", {}).get("short", "NS"),
    }
