import json
import csv
from pathlib import Path
from datetime import datetime, timezone

def export_league(data):
    output = Path("data")
    output.mkdir(exist_ok=True)

    # Snapshot completo da resposta
    snapshot = output / "league_snapshot.json"
    snapshot.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    teams = data.get("teams", [])
    team_rows = []
    player_rows = []

    for team in teams:
        team_id = team.get("id")
        team_name = team.get("name", "Sem nome")

        team_rows.append({
            "team_id": team_id,
            "team_name": team_name,
            "abbreviation": team.get("abbrev", ""),
            "wins": team.get("record", {}).get("overall", {}).get("wins", ""),
            "losses": team.get("record", {}).get("overall", {}).get("losses", "")
        })

        entries = team.get("roster", {}).get("entries", [])

        for entry in entries:
            player = entry.get("playerPoolEntry", {}).get("player", {})

            player_rows.append({
                "team_id": team_id,
                "team_name": team_name,
                "player_id": player.get("id", ""),
                "player_name": player.get("fullName", "Nome indisponível"),
                "position": ", ".join(
                    str(p) for p in player.get("eligibleSlots", [])
                ),
                "lineup_slot_id": entry.get("lineupSlotId", ""),
                "acquisition_type": entry.get("acquisitionType", ""),
                "injury_status": player.get("injuryStatus", ""),
                "pro_team_id": player.get("proTeamId", "")
            })

    def write_csv(filename, rows):
        if not rows:
            print(f"Sem dados para {filename}")
            return

        with open(output / filename, "w", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    write_csv("teams.csv", team_rows)
    write_csv("rosters.csv", player_rows)

    report = {
        "collected_at": datetime.now(timezone.utc).isoformat(),
        "teams": len(teams),
        "players": len(player_rows),
        "snapshot": str(snapshot)
    }

    (output / "collection_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    print("\n========== RESULTADO DA COLETA ==========")
    print(f"Times encontrados: {len(teams)}")
    print(f"Jogadores encontrados: {len(player_rows)}")
    print("Arquivos salvos:")
    print("- data/league_snapshot.json")
    print("- data/teams.csv")
    print("- data/rosters.csv")
    print("- data/collection_report.json")
