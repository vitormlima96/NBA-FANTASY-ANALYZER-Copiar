
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict

from config import TEAM_ID, STARTER_COUNT

NY = ZoneInfo("America/New_York")


def num(value, default=0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def status(p):
    return str(p.get("status") or "ACTIVE").upper()


def player_value(p):
    return num(p.get("value"))


def game_datetime(game):
    raw = game.get("date")
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=NY)
        return dt.astimezone(NY)
    except (ValueError, TypeError):
        return None


def week_window():
    now = datetime.now(NY)
    start = now.date()
    end = start + timedelta(days=6)
    return now, start, end


def player_games_in_window(player, now, start, end):
    games = []
    schedule = player.get("schedule") or {}
    if not isinstance(schedule, dict):
        return games

    if status(player) not in ("ACTIVE", "DAY_TO_DAY"):
        return games
    if str(player.get("slot") or "").upper() == "IR":
        return games

    for game in schedule.values():
        if not isinstance(game, dict):
            continue
        dt = game_datetime(game)
        if not dt:
            continue
        if start <= dt.date() <= end and dt >= now:
            games.append(dt)

    return sorted(games)


def get_daily_projection(roster, now, start, end):
    daily = defaultdict(list)
    daily_games = defaultdict(int)

    for p in roster:
        value = player_value(p)
        for dt in player_games_in_window(p, now, start, end):
            day = dt.date().isoformat()
            daily[day].append(value)
            daily_games[day] += 1

    result = {}
    current = start
    while current <= end:
        day = current.isoformat()
        values = sorted(daily.get(day, []), reverse=True)
        result[day] = {
            "games": daily_games.get(day, 0),
            "top_players": min(STARTER_COUNT, len(values)),
            "projection": round(sum(values[:STARTER_COUNT]), 2)
        }
        current += timedelta(days=1)

    return result


def team_projection(roster, now, start, end):
    daily = get_daily_projection(roster, now, start, end)
    return {
        "daily": daily,
        "total": round(sum(x["projection"] for x in daily.values()), 2),
        "games": sum(x["games"] for x in daily.values())
    }


def find_own_matchup(matchup_data):
    for m in matchup_data:
        if m.get("home_team_id") == TEAM_ID:
            return m, "home"
        if m.get("away_team_id") == TEAM_ID:
            return m, "away"
    return None, None


def generate_intelligence(snapshot):
    teams = snapshot.get("teams", [])
    free_agents = snapshot.get("free_agents", [])
    transactions = snapshot.get("transactions", [])
    matchup_data = snapshot.get("matchups", [])

    own_team = next(
        (t for t in teams if int(t.get("id", -1)) == TEAM_ID), None
    )
    if not own_team:
        raise ValueError("Seu time nao foi encontrado.")

    roster = own_team.get("roster", [])
    eligible = [
        p for p in roster
        if str(p.get("slot") or "").upper() != "IR"
    ]

    now, start, end = week_window()

    injured = [
        p for p in roster
        if status(p) not in ("ACTIVE", "AVAILABLE", "")
    ]
    weakest = sorted(eligible, key=player_value)[:3]

    own_week = team_projection(roster, now, start, end)
    weakest_week = {}
    for p in weakest:
        weakest_week[p.get("id")] = (
            player_value(p) *
            len(player_games_in_window(p, now, start, end))
        )

    replacement_week = min(weakest_week.values(), default=0)

    candidates = []
    for p in free_agents:
        nba_team = str(p.get("nba_team") or "").upper()
        st = status(p)
        if not p.get("id") or nba_team in ("", "FA", "NONE"):
            continue
        if st not in ("ACTIVE", "DAY_TO_DAY"):
            continue

        games = player_games_in_window(p, now, start, end)
        weekly_points = player_value(p) * len(games)
        gain = weekly_points - replacement_week

        if player_value(p) < 18 or gain < 8:
            continue

        candidates.append({
            "name": p.get("name"),
            "nba_team": nba_team,
            "status": st,
            "value": player_value(p),
            "games": len(games),
            "weekly_points": round(weekly_points, 2),
            "gain": round(gain, 2),
            "positions": p.get("positions", [])
        })

    candidates.sort(
        key=lambda x: (x["gain"], x["weekly_points"]), reverse=True
    )
    candidates = candidates[:5]

    matchup, side = find_own_matchup(matchup_data)
    matchup_report = None

    if matchup:
        if side == "home":
            opponent_name = matchup.get("away_team_name")
            opponent_roster = matchup.get("away_roster", [])
            own_score = matchup.get("home_score")
            opponent_score = matchup.get("away_score")
        else:
            opponent_name = matchup.get("home_team_name")
            opponent_roster = matchup.get("home_roster", [])
            own_score = matchup.get("away_score")
            opponent_score = matchup.get("home_score")

        opponent_week = team_projection(
            opponent_roster, now, start, end
        )

        daily_comparison = []
        for day in sorted(set(own_week["daily"]) | set(opponent_week["daily"])):
            a = own_week["daily"].get(day, {})
            b = opponent_week["daily"].get(day, {})
            daily_comparison.append({
                "date": day,
                "own_games": a.get("games", 0),
                "opponent_games": b.get("games", 0),
                "own_projection": a.get("projection", 0),
                "opponent_projection": b.get("projection", 0),
                "advantage": round(
                    a.get("projection", 0) -
                    b.get("projection", 0), 2
                )
            })

        matchup_report = {
            "opponent": opponent_name,
            "own_score": num(own_score, None),
            "opponent_score": num(opponent_score, None),
            "own_daily": own_week,
            "opponent_daily": opponent_week,
            "daily_comparison": daily_comparison
        }

    lines = [
        "NBA FANTASY - ANALISE SEMANAL",
        f"Time: {own_team.get('name')}",
        f"Data: {now.strftime('%d/%m/%Y %H:%M')} ET",
        f"Periodo analisado: {start.isoformat()} a {end.isoformat()}",
        "",
        "1. SITUACAO DO ELENCO",
        f"Jogadores: {len(roster)}",
        f"Jogadores fora do IR: {len(eligible)}",
        f"Jogos restantes do elenco: {own_week['games']}",
        ""
    ]

    lines.append("3 jogadores de menor valor:")
    for p in weakest:
        lines.append(f"- {p.get('name')}: {player_value(p):.2f} FP")

    lines += ["", "2. LESOES E DISPONIBILIDADE"]
    if injured:
        for p in injured:
            lines.append(f"- {p.get('name')}: {status(p)}")
    else:
        lines.append("Nenhuma lesao identificada.")

    lines += ["", "3. MERCADO DE AGENTES LIVRES"]
    if candidates:
        for p in candidates:
            lines.append(
                f"- {p['name']} ({p['nba_team']}): "
                f"{p['value']:.2f} FP/media | {p['games']} jogos | "
                f"{p['weekly_points']:.1f} FP estimados na semana | "
                f"ganho vs. reposicao: {p['gain']:+.1f} FP"
            )
    else:
        lines.append("Nenhuma oportunidade passou pelos filtros.")

    lines += ["", "4. ANALISE DO CONFRONTO"]
    if matchup_report:
        m = matchup_report
        lines.append(f"Adversario: {m['opponent']}")
        if m["own_score"] is not None and m["opponent_score"] is not None:
            diff = m["own_score"] - m["opponent_score"]
            lines.append(
                f"Placar atual: {m['own_score']:.1f} x "
                f"{m['opponent_score']:.1f} "
                f"({'voce na frente' if diff >= 0 else 'voce atras'} "
                f"por {abs(diff):.1f})"
            )
        else:
            lines.append("Placar atual indisponivel.")

        lines.append(
            f"Projecao restante do seu elenco: {m['own_daily']['total']:.1f} FP"
        )
        lines.append(
            f"Projecao restante do adversario: "
            f"{m['opponent_daily']['total']:.1f} FP"
        )
        diff = m["own_daily"]["total"] - m["opponent_daily"]["total"]
        lines.append(f"Diferenca projetada: {diff:+.1f} FP")
        lines.append("")
        lines.append("VANTAGEM POR DIA")

        for d in m["daily_comparison"]:
            lines.append(
                f"- {d['date']}: voce {d['own_games']} jogos / "
                f"adversario {d['opponent_games']} | "
                f"saldo {d['advantage']:+.1f} FP"
            )

        days = m["daily_comparison"]
        if days:
            best = max(days, key=lambda x: x["advantage"])
            worst = min(days, key=lambda x: x["advantage"])
            lines += [
                "",
                "5. DICA ESTRATEGICA",
                f"Melhor dia: {best['date']} ({best['advantage']:+.1f} FP)",
                f"Dia mais desfavoravel: {worst['date']} "
                f"({worst['advantage']:+.1f} FP)"
            ]
        if candidates:
            lines.append(
                f"Avalie {candidates[0]['name']}: "
                f"{candidates[0]['games']} jogos restantes no periodo."
            )
        lines.append(
            "A projecao considera ate 10 jogadores por dia, "
            "usando a media fantasy individual."
        )
    else:
        lines.append("Nao foi possivel identificar o confronto atual.")

    valid_transactions = [t for t in transactions if t.get("actions")]
    lines += [
        "",
        "6. MOVIMENTACOES DA LIGA",
        f"{len(valid_transactions)} atividades com acoes identificadas "
        f"de {len(transactions)} coletadas.",
        "",
        "LIMITACOES",
        "Projecao estimada por media fantasy x jogos restantes. "
        "Nao considera minutos, adversario, probabilidade de lesao "
        "ou limites reais de escalação. Nao e probabilidade calibrada "
        "de vitoria e nao executa transacoes."
    ]

    return {
        "text": "\n".join(lines),
        "candidates": candidates,
        "matchup": matchup_report,
        "injured": injured,
        "weakest": weakest
    }
