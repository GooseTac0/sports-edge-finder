#!/usr/bin/env python3
"""24/7 continuous updater."""
from __future__ import annotations
import sys
import time
from pathlib import Path
from datetime import datetime
from loguru import logger

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agents.live_update_agent import LiveUpdateAgent

def run_cycle():
    logger.info(f"--- Live cycle @ {datetime.now()} ---")
    try:
        LiveUpdateAgent().run_once()
        logger.success("Cycle OK")
    except Exception as e:
        logger.exception(f"Cycle error: {e}")

def main(interval_minutes: int = 5):
    logger.remove()
    logger.add(sys.stderr, level="INFO")
    (ROOT / "logs").mkdir(exist_ok=True)
    logger.info(f"24/7 updater started (every {interval_minutes} min)")
    while True:
        run_cycle()
        time.sleep(interval_minutes * 60)

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--interval", type=int, default=5)
    args = p.parse_args()
    main(args.interval)
