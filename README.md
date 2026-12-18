# Sports Edge Finder

NBA projection / edge / parlay toolkit with:

- **FastAPI** backend (`api/main.py`) – mobile + desktop via browser
- **Static mobile UI** (`static/index.html`)
- **Streamlit** dashboard (`dashboard/app.py`) – optional local rich charts
- **Agents**: data, injury, modeling, matchup, parlay, live update
- **Free-tier deploy**: Railway / Render / local Docker

## Run locally (API + phone-friendly UI)

```bash
pip install -r requirements.txt
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

Open http://localhost:8000 (phone on same Wi-Fi: http://YOUR_PC_IP:8000)

API docs: http://localhost:8000/docs

## Streamlit (optional)

```bash
streamlit run dashboard/app.py
```

## 24/7 updater (local)

```bash
python scripts/continuous_updater.py --interval 5
```

## Deploy free tier

### Render
1. Push this repo to GitHub
2. Render → New → Blueprint → select `render.yaml`
3. Or New Web Service → connect repo → start command:
   `uvicorn api.main:app --host 0.0.0.0 --port $PORT`

### Railway
1. Push to GitHub
2. Railway → New Project → Deploy from GitHub
3. Uses Dockerfile / railway.toml

### Streamlit Community Cloud
1. Push to GitHub
2. share.streamlit.io → New app → `dashboard/app.py`

## Key API routes

- `GET /health`
- `GET /api/slate`
- `GET /api/players?q=`
- `GET /api/edges`
- `GET /api/markets`  (Over % and Under % per line)
- `GET /api/parlays`
- `GET /api/paper`
- `POST /api/refresh`

## Notes

- Free hosts may sleep after idle; first request can be slow.
- Full live NBA stats need an API key (balldontlie free tier, etc.) – plug into LiveUpdateAgent later.
- Prop lines are sample/seeded until a props feed is connected.
