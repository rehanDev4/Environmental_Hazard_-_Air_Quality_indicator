# Environmental Hazards & Air Quality Tracker

Professional full-stack environmental intelligence platform focused on Pakistan (Lahore / Punjab) with global exploration.

**Stack:** React + TypeScript + Vite + Tailwind · FastAPI · PostgreSQL + PostGIS · Leaflet · Gemini (EcoSense AI)

## Features

- Multi-standard AQI (US EPA 2024, EEA, Punjab PEQS, India CPCB)
- Interactive GIS map (Leaflet + OpenStreetMap)
- Hazard feeds (USGS, NASA EONET, NASA FIRMS when keyed)
- Watchpoints, in-app notifications, citizen reports
- EcoSense AI chatbot with application-context retrieval + non-AI fallback
- Admin moderation and provider status

Demonstration seed data is clearly labeled when external API keys are missing.

## Quick start

### Prerequisites

- Docker Desktop (recommended for PostGIS — required for full local API+DB)
- Node.js 20+
- Python 3.12+ recommended for local API (Docker image uses 3.12). On Windows Python 3.14, set `PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1` before `pip install`.
- **Windows path note:** the parent folder name contains `&`, which breaks some npm scripts. A junction at `C:\eh-aqi` is recommended:

```powershell
cmd /c 'mklink /J C:\eh-aqi "C:\Users\HS TRADER\OneDrive\Documents\personal\environment Hazard & air quality indicator\Environmental_Hazard_-_Air_Quality_indicator"'
cd C:\eh-aqi
```

### 1. Configure environment

```bash
cp .env.example .env
```

Optional keys: `OPENAQ_API_KEY`, `OPENWEATHER_API_KEY`, `NASA_FIRMS_MAP_KEY`, `GEMINI_API_KEY`

### 2. Start database + API (Docker)

```bash
docker compose up --build
```

API: http://localhost:8000  
Swagger: http://localhost:8000/docs  
Health: http://localhost:8000/health

### 3. Start frontend

```bash
cd frontend
npm install
npm run dev
```

App: http://localhost:5173

### Demo accounts (seeded)

| Email | Password | Role |
|-------|----------|------|
| demo@eh-aqi.local | Demo1234! | user |
| admin@eh-aqi.local | Admin123! | admin |

### Local backend without Docker Compose API service

If Postgres/PostGIS is already running on `localhost:5432` with credentials from `.env`:

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
python -m app.seed
uvicorn app.main:app --reload --port 8000
```

### Tests

```bash
cd backend
pytest -q
```

AQI engine tests do not require a database.

## Project structure

```
frontend/   React thin pages + shared/feature components
backend/    FastAPI, AQI engines, integrations, workers
database/   PostGIS init SQL
docs/       Architecture, AQI, integrations, chatbot notes
```

## Documentation

- [Architecture](docs/architecture.md)
- [AQI engines](docs/aqi-engines.md)
- [External APIs](docs/integrations.md)
- [EcoSense AI](docs/chatbot.md)
- [Deployment](docs/deployment.md)
- [ER overview](docs/er-diagram.md)

## License / attribution

Respect provider terms (OpenAQ, OpenWeather, USGS, NASA, OSM). Do not redistribute restricted feeds without permission. WAQI is intentionally not used for persistent storage.
