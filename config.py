import os
from dotenv import load_dotenv

load_dotenv()

LEAGUE_ID = os.getenv("ESPN_LEAGUE_ID", "")
SEASON = int(os.getenv("ESPN_SEASON", "2027"))
TEAM_ID = int(os.getenv("ESPN_TEAM_ID", "1"))
ESPN_S2 = os.getenv("ESPN_S2", "")
SWID = os.getenv("SWID", "")

def validate_config():
    if not LEAGUE_ID:
        print("League ID não configurado.")
        return False
    return True
