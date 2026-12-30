import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")

LEAGUE_ID = int(os.getenv("ESPN_LEAGUE_ID", "41791233"))
SEASON = int(os.getenv("ESPN_SEASON", "2027"))
TEAM_ID = int(os.getenv("ESPN_TEAM_ID", "1"))

ESPN_S2 = os.getenv("ESPN_S2", "")
SWID = os.getenv("SWID", "") or os.getenv("ESPN_SWID", "")

TEAM_NAME = "Coringas do Gansola"
TIMEZONE = "America/New_York"

DATA_DIR = ROOT / "data"
REPORTS_DIR = ROOT / "reports"
STATE_FILE = DATA_DIR / "state.json"

FREE_AGENT_LIMIT = 100
STREAMING_MIN_VALUE = 18
STREAMING_MIN_GAIN = 8
MAX_ADDS_PER_WEEK = 10
STARTER_COUNT = 10

def validate_config():
    if not LEAGUE_ID:
        raise ValueError("ESPN_LEAGUE_ID ausente.")
    if not ESPN_S2 or not SWID:
        raise ValueError("Cookies ESPN ausentes no ambiente local.")
    return True
