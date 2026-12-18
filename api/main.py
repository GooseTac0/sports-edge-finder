"""Sports Edge Finder FastAPI backend."""
from __future__ import annotations
import json
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Optional
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
DATA_PROCESSED = ROOT / "data" / "processed"

app = FastAPI(title="Sports Edge Finder API", version="0.3.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
static_dir = ROOT / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

def _load(path: Path) -> Any:
    if not path.exists():
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def _latest() -> dict:
    data = _load(DATA_PROCESSED / "latest.json")
    if data:
        return data
    return {"active_date": date.today().isoformat(), "updated_at": datetime.now(timezone.utc).isoformat(), "nba": {}}

def _first_existing(*rels: str) -> Optional[Path]:
    for r in rels:
        p = ROOT / r
        if p.exists():
            return p
    return None

@app.get("/health")
def health():
    latest = _latest()
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat(), "active_date": latest.get("active_date")}

@app.get("/api/latest")
def api_latest():
    return _latest()

@app.get("/api/slate")
def api_slate(day: Optional[str] = None):
    day = day or _latest().get("active_date") or date.today().isoformat()
    path = _first_existing(f"data/raw/nba/{day}_slate.json", "data/raw/nba/2026-12-17_slate.json", "data/raw/nba/2026-12-14_slate.json")
    if not path:
        raise HTTPException(404, "No slate found")
    data = _load(path)
    data["_file"] = str(path.relative_to(ROOT))
    return data

@app.get("/api/players")
def api_players(q: Optional[str] = None, limit: int = Query(500, le=1000)):
    path = _first_existing("data/processed/nba/player_baselines_2026-12-14.json")
    if not path:
        raise HTTPException(404, "No player baselines")
    data = _load(path)
    players = data.get("players", [])
    if q:
        ql = q.lower()
        players = [p for p in players if ql in p.get("name", "").lower() or ql in p.get("team", "").lower()]
    return {"count": len(players[:limit]), "players": players[:limit]}

@app.get("/api/edges")
def api_edges(limit: int = Query(50, le=200)):
    path = _first_existing("data/processed/nba/full_slate_2026-12-14.json", "data/processed/nba/edges_with_matchups_2026-12-14.json", "data/processed/nba/edges_2026-12-14.json")
    if not path:
        raise HTTPException(404, "No edges")
    data = _load(path)
    edges = data.get("edges", data if isinstance(data, list) else [])
    edges = sorted(edges, key=lambda e: e.get("edge", 0), reverse=True)
    return {"count": len(edges[:limit]), "edges": edges[:limit]}

@app.get("/api/markets")
def api_markets(limit: int = Query(100, le=500)):
    path = _first_existing("data/processed/nba/full_market_board.json")
    if path:
        data = _load(path)
        markets = data.get("markets", [])
        return {"count": len(markets[:limit]), "markets": markets[:limit]}
    edges_resp = api_edges(limit=limit)
    markets = []
    for e in edges_resp["edges"]:
        side = e.get("side", "over")
        edge = float(e.get("edge", 0))
        model_prob = float(e.get("model_prob", 0.5 + edge))
        markets.append({
            "player": e.get("player"), "market": e.get("market"), "line": e.get("line"),
            "projected_mean": e.get("projected_mean"),
            "prob_over": model_prob if side == "over" else 1 - model_prob,
            "prob_under": model_prob if side == "under" else 1 - model_prob,
            "recommended_side": side, "recommended_edge": edge, "opponent": e.get("opponent"),
        })
    return {"count": len(markets), "markets": markets, "source": "derived_from_edges"}

@app.get("/api/parlays")
def api_parlays(limit: int = Query(10, le=30)):
    path = _first_existing("data/processed/parlays_2026-12-14.json")
    if not path:
        raise HTTPException(404, "No parlays")
    data = _load(path)
    top = data.get("top_parlays", data.get("parlays", []))[:limit]
    return {"count": len(top), "parlays": top}

@app.get("/api/paper")
def api_paper():
    path = _first_existing("data/processed/paper_log_2026-12-14.json")
    if not path:
        return {"status": "empty", "tickets": []}
    return _load(path)

@app.post("/api/refresh")
def api_refresh():
    try:
        import sys
        sys.path.insert(0, str(ROOT))
        from agents.live_update_agent import LiveUpdateAgent
        return {"ok": True, "result": LiveUpdateAgent().run_once()}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/", response_class=HTMLResponse)
def home():
    index = ROOT / "static" / "index.html"
    if index.exists():
        return FileResponse(index)
    return HTMLResponse("<h1>Sports Edge Finder API</h1><p><a href='/docs'>/docs</a></p>")
