
from datetime import datetime, timezone
import json

from config import TEAM_ID, FREE_AGENT_LIMIT, DATA_DIR
from espn.connection import ESPNConnection
from analysis.models import normalize_player, json_safe
from analysis.serialization import serialize_activity
from analysis.intelligence import generate_intelligence
from analysis.state import load_state, save_state


def serialize_roster(team):
    roster = []
    for player in getattr(team, "roster", []):
        item = normalize_player(
            player,
            fantasy_team=getattr(team, "team_name", None),
            slot=getattr(player, "lineupSlot", None)
        )
        item["schedule"] = json_safe(
            getattr(player, "schedule", {}) or {}
        )
        roster.append(item)
    return roster


def serialize_league(league):
    teams = []
    players = []

    for team in league.teams:
        roster = serialize_roster(team)
        players.extend(roster)

        teams.append({
            "id": team.team_id,
            "name": team.team_name,
            "wins": getattr(team, "wins", None),
            "losses": getattr(team, "losses", None),
            "points_for": getattr(team, "points_for", None),
            "roster": roster
        })

    return teams, players


def team_data(team):
    if team is None:
        return None

    if isinstance(team, int):
        return {"id": team, "name": str(team), "roster": []}

    return {
        "id": getattr(team, "team_id", None),
        "name": getattr(team, "team_name", None),
        "roster": serialize_roster(team)
    }


def read_attr(obj, *names):
    for name in names:
        try:
            value = getattr(obj, name)
            if value is not None:
                return value
        except Exception:
            pass
    return None


def collect_matchups(league):
    result = []

    period = getattr(league, "currentMatchupPeriod", None)
    if period is None:
        print("Periodo de confronto indisponivel.")
        return result

    print(f"Consultando confrontos do periodo {period}...")

    try:
        boxes = league.box_scores(matchup_period=period)
    except Exception as exc:
        print("Nao foi possivel consultar box scores:", exc)
        return result

    for box in boxes:
        home = team_data(read_attr(box, "home_team"))
        away = team_data(read_attr(box, "away_team"))

        if not home or not away:
            continue

        result.append({
            "home_team_id": home.get("id"),
            "home_team_name": home.get("name"),
            "home_roster": home.get("roster", []),
            "away_team_id": away.get("id"),
            "away_team_name": away.get("name"),
            "away_roster": away.get("roster", []),
            "home_score": read_attr(
                box, "home_score", "homeScore", "home_points"
            ),
            "away_score": read_attr(
                box, "away_score", "awayScore", "away_points"
            ),
            "home_projected": read_attr(
                box, "home_projected", "home_projected_score"
            ),
            "away_projected": read_attr(
                box, "away_projected", "away_projected_score"
            )
        })

    print(f"Confrontos coletados: {len(result)}")
    return result


def run_bot():
    DATA_DIR.mkdir(exist_ok=True)

    print("Conectando a ESPN...")
    api = ESPNConnection()
    league = api.get_league_client()

    print("Coletando elencos e calendarios...")
    teams, players = serialize_league(league)

    print("Coletando agentes livres...")
    free_agents = league.free_agents(size=FREE_AGENT_LIMIT)
    free_agents_data = []

    for p in free_agents:
        item = normalize_player(p, fantasy_team=None)
        item["schedule"] = json_safe(
            getattr(p, "schedule", {}) or {}
        )
        free_agents_data.append(item)

    print("Coletando movimentacoes...")
    try:
        activities = league.recent_activity(size=50)
        transactions = [
            serialize_activity(a) for a in activities
        ]
    except Exception as exc:
        transactions = []
        print("Aviso na coleta de movimentacoes:", exc)

    matchups = collect_matchups(league)

    snapshot = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "league_id": league.league_id,
        "season": league.year,
        "league_name": getattr(league.settings, "name", None),
        "current_week": getattr(league, "current_week", None),
        "current_matchup_period": getattr(
            league, "currentMatchupPeriod", None
        ),
        "teams": teams,
        "players": players,
        "free_agents": free_agents_data,
        "transactions": transactions,
        "matchups": matchups
    }

    (DATA_DIR / "bot_snapshot.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8"
    )

    print("Executando analise...")
    intelligence = generate_intelligence(snapshot)

    (DATA_DIR / "latest_alert.txt").write_text(
        intelligence["text"], encoding="utf-8"
    )

    with (DATA_DIR / "alerts_history.jsonl").open(
        "a", encoding="utf-8"
    ) as f:
        f.write(json.dumps({
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "alert": intelligence["text"]
        }, ensure_ascii=False) + "\n")

    state = load_state()
    state["initialized"] = True
    state["players"] = {
        p["id"]: p for p in players if p.get("id")
    }
    state["health"] = {"status": "ok", "last_error": None}
    save_state(state)

    print("\n" + "=" * 72)
    print(intelligence["text"])
    print("=" * 72)

    print("\nBoletim salvo em data/latest_alert.txt")
    return intelligence


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="NBA Fantasy Analyzer")
    parser.add_argument(
        "comando",
        nargs="?",
        default="completo",
        choices=[
            "completo", "semanal", "elenco",
            "mercado", "calendario", "movimentacoes", "status"
        ]
    )
    args = parser.parse_args()
    resultado = run_bot()

    if args.comando == "status":
        print("\\nStatus: coleta e analise concluidas.")
    elif args.comando != "completo":
        print(f"\\nComando '{args.comando}' executado. "
              "Consulte o boletim salvo em data/latest_alert.txt.")
