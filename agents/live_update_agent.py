"""Live Update Agent - date pointer and slate stubs."""
from __future__ import annotations
import json
from datetime import datetime, date, timezone
from pathlib import Path
from loguru import logger

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"

class LiveUpdateAgent:
    def __init__(self):
        self.sports = ["nba"]
        logger.info("LiveUpdateAgent initialized")

    def today(self) -> str:
        return date.today().isoformat()

    def ensure_dirs(self):
        for s in self.sports:
            (DATA_RAW / s).mkdir(parents=True, exist_ok=True)
            (DATA_PROCESSED / s).mkdir(parents=True, exist_ok=True)

    def write_latest_pointer(self, payload: dict):
        path = DATA_PROCESSED / "latest.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as f:
            json.dump(payload, f, indent=2, default=str)
        logger.info(f"Updated latest pointer -> {path}")

    def touch_slate_stub(self, sport: str, day: str):
        slate_path = DATA_RAW / sport / f"{day}_slate.json"
        if slate_path.exists():
            return
        stub = {
            "sport": sport,
            "date": day,
            "collected_at": datetime.now(timezone.utc).isoformat(),
            "games": [],
            "notes": "Stub created by LiveUpdateAgent",
        }
        slate_path.parent.mkdir(parents=True, exist_ok=True)
        with open(slate_path, "w") as f:
            json.dump(stub, f, indent=2)

    def run_once(self) -> dict:
        self.ensure_dirs()
        day = self.today()
        self.touch_slate_stub("nba", day)
        pointer = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "active_date": day,
            "nba": {
                "slate": f"data/raw/nba/{day}_slate.json",
                "baselines": "data/processed/nba/player_baselines_2026-12-14.json",
                "full_slate": "data/processed/nba/full_slate_2026-12-14.json",
                "parlays": "data/processed/parlays_2026-12-14.json",
                "team_defense": "data/processed/nba/team_defense_profiles.json",
            },
        }
        self.write_latest_pointer(pointer)
        return pointer

if __name__ == "__main__":
    print(json.dumps(LiveUpdateAgent().run_once(), indent=2))
