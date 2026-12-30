def calculate_player_value(season_avg, last15=None, projection=None,
                           games_last15=None, early_season=False):
    """
    Modelo do guia:
    valor = 65% media de 15 dias + 35% media da temporada.
    Nas primeiras semanas combina dados reais e projecao ESPN.
    """
    season_avg = float(season_avg or 0)
    projection = float(projection or 0)

    if early_season:
        base = (season_avg + projection) / 2
        if last15 is not None and games_last15:
            return 0.5 * float(last15) + 0.5 * base
        return base if base > 0 else projection

    if last15 is not None and games_last15:
        return 0.65 * float(last15) + 0.35 * season_avg

    if season_avg > 0:
        return season_avg

    return projection


def calculate_scoring(stats, scoring_rules):
    total = 0.0
    details = []

    for rule in scoring_rules:
        stat_id = str(rule["stat_id"])
        value = float(stats.get(stat_id, 0) or 0)
        weight = float(rule["points"])
        contribution = value * weight
        total += contribution
        details.append({
            "stat_id": stat_id,
            "value": value,
            "weight": weight,
            "points": contribution
        })

    return {"total": total, "details": details}
