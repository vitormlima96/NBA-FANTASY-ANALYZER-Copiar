import json

with open("data/league_snapshot.json", encoding="utf-8") as f:
    data = json.load(f)

settings = data.get("settings", {})
scoring = settings.get("scoringSettings", {})
roster = settings.get("rosterSettings", {})

print("\n========== REGRAS DA LIGA ==========")

print("\nNOME:", settings.get("name"))
print("TIPO DE PONTUACAO:", scoring.get("scoringType"))

print("\n--- PONTUACAO ---")
for item in scoring.get("scoringItems", []):
    print(item)

print("\n--- VAGAS DOS ELENCOS ---")
for slot, count in roster.get("lineupSlotCounts", {}).items():
    print(f"Slot {slot}: {count}")

teams = data.get("teams", [])

print("\n========== ELENCOS ==========")

for team in teams:
    entries = team.get("roster", {}).get("entries", [])
    print(f"{team.get('name')}: {len(entries)} jogadores")

print("\n========== SEU TIME ==========")

mine = next((t for t in teams if t.get("id") == 1), None)

if mine:
    for entry in mine.get("roster", {}).get("entries", []):
        player = entry.get("playerPoolEntry", {}).get("player", {})
        print(
            player.get("fullName"),
            "| ID:", player.get("id"),
            "| Posição:", player.get("eligibleSlots"),
            "| Status:", player.get("injuryStatus")
        )
else:
    print("Time ID 1 não encontrado.")

print("\n========== FIM DO RELATORIO ==========")
