
from datetime import datetime, date, timedelta, timezone


def safe_value(obj, *names, default=None):
    for name in names:
        try:
            value = getattr(obj, name)
            if value is not None:
                return value
        except Exception:
            pass
    return default


def json_safe(value, depth=0):
    if depth > 5:
        return str(value)

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, dict):
        return {
            str(k): json_safe(v, depth + 1)
            for k, v in value.items()
        }

    if isinstance(value, (list, tuple, set)):
        return [json_safe(v, depth + 1) for v in value]

    if hasattr(value, "__dict__"):
        return {
            str(k): json_safe(v, depth + 1)
            for k, v in vars(value).items()
            if not str(k).startswith("_")
        }

    return str(value)


def extract_last15(stats):
    cutoff = datetime.now(timezone.utc) - timedelta(days=15)
    values = []

    if not isinstance(stats, dict):
        return None, 0

    for key, item in stats.items():
        if not isinstance(item, dict):
            continue

        game_date = item.get("date")
        avg = item.get("applied_avg")

        if not isinstance(game_date, (datetime, date)):
            continue

        if avg is None:
            continue

        if isinstance(game_date, date) and not isinstance(game_date, datetime):
            game_date = datetime.combine(
                game_date, datetime.min.time(), tzinfo=timezone.utc
            )

        if game_date.tzinfo is None:
            game_date = game_date.replace(tzinfo=timezone.utc)

        if cutoff <= game_date <= datetime.now(timezone.utc):
            try:
                values.append(float(avg))
            except (TypeError, ValueError):
                pass

    if not values:
        return None, 0

    return round(sum(values) / len(values), 2), len(values)


def normalize_player(player, fantasy_team=None, slot=None):
    player_id = safe_value(player, "playerId", "id")
    stats = safe_value(player, "stats", default={}) or {}

    season_avg = safe_value(player, "avg_points", default=0) or 0
    projection = safe_value(
        player, "projected_avg_points", default=0
    ) or 0

    last15, games_last15 = extract_last15(stats)

    try:
        season_avg = float(season_avg)
    except (TypeError, ValueError):
        season_avg = 0.0

    try:
        projection = float(projection)
    except (TypeError, ValueError):
        projection = 0.0

    if last15 is not None:
        value = 0.65 * last15 + 0.35 * season_avg
    elif season_avg > 0:
        value = season_avg
    else:
        value = projection

    positions = safe_value(player, "eligibleSlots", default=[]) or []
    position = safe_value(player, "position")

    if not positions and position:
        positions = [position]

    return {
        "id": str(player_id) if player_id is not None else None,
        "name": safe_value(player, "name", "fullName", default="Unknown"),
        "nba_team": safe_value(player, "proTeam"),
        "positions": json_safe(positions),
        "position": position,
        "status": safe_value(player, "injuryStatus", default="ACTIVE"),
        "injured": bool(safe_value(player, "injured", default=False)),
        "return_date": json_safe(
            safe_value(player, "expected_return_date")
        ),
        "fantasy_team": fantasy_team,
        "slot": slot,
        "value": round(value, 2),
        "season_avg": round(season_avg, 2),
        "projection": round(projection, 2),
        "last15": last15,
        "games_last15": games_last15,
        "mpg": None,
        "stats": json_safe(stats),
    }
