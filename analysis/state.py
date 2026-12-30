import json
from datetime import datetime, timezone
from config import STATE_FILE

def empty_state():
    return {
        "initialized": False,
        "last_run": None,
        "players": {},
        "sent_alerts": [],
        "last_transaction_id": None,
        "health": {
            "status": "unknown",
            "last_error": None
        }
    }

def load_state():
    if not STATE_FILE.exists():
        return empty_state()
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return empty_state()

def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    state["last_run"] = datetime.now(timezone.utc).isoformat()
    STATE_FILE.write_text(
        json.dumps(state, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8"
    )
