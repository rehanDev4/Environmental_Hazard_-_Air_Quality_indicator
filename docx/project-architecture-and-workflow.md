# Project Architecture & Complete Workflow Documentation

**Project:** Environmental Hazards & Air Quality Tracker (EcoSense)  
**File:** `docx/project-architecture-and-workflow.md`  
**Source of truth:** Actual repository code (frontend, backend, Docker, migrations, `.env.example`)  
**Rule:** Anything not found or only partial in the repo is marked `[Unverified / Not found in codebase]`.

---

## Table of contents

1. [Project Overview & High-Level Workflow](#1-project-overview--high-level-workflow)
2. [System Flowcharts (Mermaid)](#2-system-flowcharts-mermaid)
3. [Tech Stack Breakdown](#3-tech-stack-breakdown)
4. [APIs & SDKs Inventory](#4-apis--sdks-inventory)
5. [Data Flow Walkthrough](#5-data-flow-walkthrough-fetch-store-retrieve--response)
6. [Folder & File Reference](#6-folder--file-reference)
7. [Appendix: Environment, ER, Gaps](#7-appendix-environment-er-gaps)

---

## 1. Project Overview & High-Level Workflow

### 1.1 Purpose (what this system is)

EcoSense is a **full-stack environmental intelligence platform** that:

| Capability | How it works in this repo |
|------------|---------------------------|
| World city catalog | Seed loads GeoNames `cities15000` (fallback: `world_cities.json`) into PostgreSQL `cities` |
| Live air quality | OpenAQ + OpenWeather → `locations` + `air_quality_data` (+ weather `forecasts`) |
| Multi-standard AQI | Local engines: US EPA 2024, EEA, Punjab PEQS, India CPCB (`app/aqi_engine`) |
| Hazards | USGS earthquakes, NASA EONET events, NASA FIRMS fires → `environmental_hazards` |
| GIS map | Leaflet + OSM tiles; stations/hazards/reports from API |
| Personal alerts | User **watchpoints** + scheduled evaluation → **notifications** |
| Citizen reports | Authenticated multipart create; moderator/admin approve/reject |
| EcoSense AI | Gemini with **DB-only** context; non-AI fallback if Gemini fails/unconfigured |
| Auth | Email/password → JWT Bearer HS256; roles: user / moderator / admin |

**Not a redesign:** Routes stay thin → services hold logic → integrations talk to external HTTP APIs → SQLAlchemy/PostGIS persist data. React pages stay thin → hooks → `api.ts`.

### 1.2 Runtime topology

| Process | Port | Role |
|---------|------|------|
| Vite React SPA | `5173` | UI; proxies `/api`, `/health`, `/uploads`, `/docs` → API |
| FastAPI (Uvicorn) | `8000` | REST API, static uploads, OpenAPI `/docs` |
| PostgreSQL + PostGIS | `5432` | Durable data |

Started typically via `.\start.cmd` / `docker compose up` + `npm run dev` (see `README.md`).

### 1.3 Step-by-step end-to-end narrative

**A. System boot**

1. Docker starts `eh_aqi_db` (PostGIS). First boot runs `database/init/01-postgis.sql`.
2. Docker starts `eh_aqi_api`: `alembic upgrade head` → `seed(skip_create=True)` → `uvicorn --reload`.
3. Seed upserts providers, admin/demo users, GeoNames cities (featured = capitals / pop≥1M / curated list). If `DEMO_MODE=false`, demo locations/hazards are deactivated/closed.
4. FastAPI lifespan starts **APScheduler** (OpenAQ, OpenWeather, USGS, EONET, FIRMS, watchpoint eval + boot kick jobs).

**B. User opens the website**

1. Browser loads SPA from Vite.
2. `AuthProvider` checks `localStorage` key `eh_aqi_token`; if present, calls `GET /api/v1/auth/me`.
3. User navigates sidebar routes (dashboard, map, AQ, hazards, watchpoints, notifications, reports, EcoSense; admin if role allows).
4. Each page uses React Query hooks → `api()` → Vite proxy → FastAPI.

**C. Data keeps updating**

1. **Scheduled:** Featured cities get OpenAQ/OpenWeather; hazards from USGS/EONET/FIRMS.
2. **On demand:** Opening a city / AQ current|history / EcoSense city mention → `ensure_live_readings_for_city` if no recent non-demo readings.
3. **Watchpoints (~15 min):** Nearby hazards + nearest-city AQI thresholds → notifications with dedupe/cooldown.

**D. AI answers**

1. User sends chat message (guest or logged-in).
2. Backend resolves city from catalog text match → ensure live readings → build context from DB.
3. Gemini generates reply (context-only rules) or `_fallback_reply`.
4. Frontend `ChatPanel` renders assistant Markdown (`react-markdown` + `remark-gfm`).

---

## 2. System Flowcharts (Mermaid)

### 2.1 End-to-end architecture & data flow

```mermaid
flowchart TB
  subgraph browser [Browser]
    SPA[React Vite SPA]
    RQ[React Query]
    APIJS[api.ts Bearer JWT]
    Leaf[Leaflet Map]
    ChatMD[ChatPanel Markdown]
    SPA --> RQ --> APIJS
    SPA --> Leaf
    SPA --> ChatMD
  end

  subgraph edge [Dev edge]
    Proxy[Vite proxy 5173 to 8000]
  end

  subgraph fastapi [FastAPI main.py]
    CORS[CORSMiddleware]
    Rtr["APIRouter /api/v1"]
    Health["GET /health"]
    Static["/uploads StaticFiles"]
    Life[Lifespan APScheduler]
  end

  subgraph domain [Services layer]
    AuthS[auth_service]
    AQS[air_quality_service]
    Ingest[ingest_service]
    ChatS[chat_service]
    HazS[hazard_service]
    WpS[watchpoint_service]
    CityS[city_service]
    DashS[dashboard_service]
    AQI[aqi_engine]
  end

  subgraph ext [External HTTP via httpx]
    OpenAQ[OpenAQ v3]
    OW[OpenWeather]
    USGS[USGS]
    EONET[NASA EONET]
    FIRMS[NASA FIRMS]
    Gemini[Google Gemini]
    GeoNames[GeoNames cities15000]
  end

  subgraph db [PostgreSQL PostGIS]
    TCities[(cities)]
    TLoc[(locations)]
    TAQ[(air_quality_data)]
    TFc[(forecasts)]
    THaz[(environmental_hazards)]
    TUsers[(users)]
    TWp[(watchpoints)]
    TNotif[(notifications)]
    TRep[(reports)]
    TChat[(chat_conversations messages)]
  end

  APIJS --> Proxy --> CORS --> Rtr
  Life --> Ingest
  Life --> HazS
  Life --> WpS
  Rtr --> domain
  Ingest --> OpenAQ
  Ingest --> OW
  HazS --> USGS
  HazS --> EONET
  HazS --> FIRMS
  ChatS --> Gemini
  Seed[seed.py] --> GeoNames
  Seed --> TCities
  domain --> db
  AQS --> AQI
```

### 2.2 API request lifecycle (fetch → store → read → response)

```mermaid
sequenceDiagram
  participant U as User Browser
  participant V as Vite Proxy
  participant R as FastAPI Route
  participant A as Auth deps
  participant S as Service
  participant E as ensure_live_readings
  participant X as External API
  participant D as PostgreSQL

  U->>V: fetch /api/v1/...
  V->>R: forward :8000
  R->>A: optional or required JWT
  alt needs live AQ
    R->>E: ensure_live_readings_for_city
    alt no readings in 48h
      E->>X: OpenWeather and OpenAQ
      X-->>E: payloads
      E->>D: upsert locations readings forecasts
    end
  end
  R->>S: business logic
  S->>D: SELECT or INSERT
  D-->>S: rows
  S-->>R: dict JSON-ready
  R-->>U: HTTP JSON
  Note over U: React Query caches ~30s client-side
  Note over D: No Redis server cache found in repo
```

### 2.3 Application boot & scheduler

```mermaid
flowchart LR
  start[docker compose up] --> dbUp[PostGIS healthy]
  dbUp --> migrate[alembic upgrade head]
  migrate --> seed[seed skip_create]
  seed --> uv[uvicorn app.main]
  uv --> life[lifespan start_scheduler]
  life --> j1[OpenAQ interval]
  life --> j2[OpenWeather interval]
  life --> j3[USGS interval]
  life --> j4[EONET interval]
  life --> j5[FIRMS interval]
  life --> j6[Watchpoints every 900s]
  life --> boot[One-shot boot jobs after ~8s]
```

### 2.4 Authentication & authorization

```mermaid
flowchart TD
  reg[POST /auth/register] --> hash[bcrypt hash_password]
  hash --> userRow[Insert users]
  userRow --> jwt[create_access_token HS256]
  login[POST /auth/login] --> auth[authenticate email password]
  auth -->|inactive or bad| e401[401 Invalid credentials]
  auth -->|ok| jwt
  jwt --> ls[Browser localStorage eh_aqi_token]
  ls --> bearer[Authorization Bearer]
  bearer --> me[GET /auth/me]
  bearer --> prot[Watchpoints Notifications Reports Admin]
  prot --> roles[require_roles moderator admin]
```

**Roles in code (`UserRole`):** `guest`, `user`, `moderator`, `admin`.  
Admin bypasses role checks inside `require_roles` (admin always allowed).

### 2.5 Public vs login-required UI

```mermaid
flowchart TB
  subgraph public [Public browse]
    Land["/"]
    Dash["/dashboard"]
    MapP["/map"]
    AQP["/air-quality"]
    Haz["/hazards"]
    City["/cities/:slug"]
    Asst["/assistant guest chat OK"]
  end
  subgraph gated [RequireAuth pages]
    WP["/watchpoints"]
    Notif["/notifications"]
    Rep["/reports"]
    Adm["/admin + role"]
  end
  gated -->|no user| Login["/login"]
```

### 2.6 Scheduled AQ ingest (featured cities)

```mermaid
flowchart TD
  sched[APScheduler job] --> feat[_featured_cities is_featured true]
  feat --> ow[ingest_openweather_for_city each]
  feat --> oq[ingest_openaq_for_city each up to 5 stations]
  ow --> locOW[Location modeled_grid]
  oq --> locST[Location station]
  locOW --> aqRows[air_quality_data]
  locST --> aqRows
  ow --> fc[forecasts weather and aq observation]
```

### 2.7 On-demand AQ (cold city)

```mermaid
flowchart TD
  trigger[current history city detail or chat city] --> has{Recent non-demo readings 48h?}
  has -->|yes| read[get_current_for_city or get_history]
  has -->|no| pull[OpenWeather + OpenAQ for that city]
  pull --> store[commit locations readings]
  store --> read
  read --> aqi[calculate_all_standards]
  aqi --> json[JSON to client or Gemini context]
```

### 2.8 EcoSense AI workflow

```mermaid
sequenceDiagram
  participant UI as ChatPanel
  participant API as POST /chat/message
  participant CS as chat_service
  participant EN as ensure_live_readings
  participant DB as PostgreSQL
  participant G as GeminiClient

  UI->>API: message + optional conversation_id
  API->>CS: send_message optional user
  CS->>CS: sanitize injection patterns
  CS->>CS: _resolve_city from cities table
  opt city resolved
    CS->>EN: ensure_live_readings_for_city
    EN->>DB: store if needed
  end
  CS->>DB: _build_context AQ hazards standards
  alt GEMINI_API_KEY set
    CS->>G: system + context JSON + question
    G-->>CS: markdown text
  else missing or error
    CS->>CS: _fallback_reply from context
  end
  CS->>DB: save chat_messages
  CS-->>UI: conversation_id + message.content
  UI->>UI: ReactMarkdown remark-gfm
```

### 2.9 Hazards + watchpoint alerts

```mermaid
flowchart LR
  USGS --> upsert[hazard_service.upsert_hazard]
  EONET --> upsert
  FIRMS --> upsert
  upsert --> hazTable[(environmental_hazards)]
  schedWP[every 900s] --> eval[evaluate_watchpoints]
  eval --> near[nearby_hazards radius]
  eval --> nearest[nearest city AQI]
  near --> notif[(notifications)]
  nearest --> notif
  hazTable --> mapAPI[GET /map/hazards]
  hazTable --> near
```

### 2.10 Citizen reports

```mermaid
flowchart TD
  form[ReportsPage FormData] --> post[POST /api/v1/reports JWT]
  post --> upload[optional save_upload]
  upload --> rep[(reports pending)]
  rep --> mod[PATCH moderate moderator or admin]
  mod --> status[approved rejected]
  status --> publicList[GET reports guests see approved]
```

### 2.11 Layered architecture (design rule)

```mermaid
flowchart TB
  subgraph fe [Frontend]
    P[Pages] --> H[Hooks] --> C[api.ts]
  end
  subgraph be [Backend]
    RT[api/v1 routes thin] --> SV[services] --> INT[integrations httpx]
    SV --> MD[models ORM]
    SV --> ENG[aqi_engine]
  end
  C --> RT
  INT --> EXT[External APIs]
  MD --> PG[(PostGIS)]
```

### 2.12 Entity relationship (database)

```mermaid
erDiagram
  users ||--o{ watchpoints : owns
  users ||--o{ notifications : receives
  users ||--o{ reports : submits
  users ||--o{ chat_conversations : has
  cities ||--o{ locations : contains
  data_providers ||--o{ locations : supplies
  data_providers ||--o{ data_provider_licenses : has
  locations ||--o{ air_quality_data : measures
  cities ||--o{ forecasts : forecasts
  chat_conversations ||--o{ chat_messages : contains
  environmental_hazards
```

**Spatial columns (from docs/models):**

- `cities.geom`, `locations.geom`, `watchpoints.geom`, `reports.geom` → `GEOGRAPHY(Point, 4326)`
- `environmental_hazards.geom` → geometry/geography as modeled
- Nearby queries use PostGIS `ST_DWithin` with coordinate fallback in `hazard_service`

---

## 3. Tech Stack Breakdown

### 3.1 Frontend stack

| Area | Technology | Location |
|------|------------|----------|
| UI library | React 19 | `frontend/package.json` |
| Language | TypeScript | `tsconfig*.json` |
| Bundler / dev | Vite 8 | `vite.config.ts` |
| Routing | react-router-dom 7 | `src/app/router.tsx` |
| Server state | TanStack Query 5 | `src/app/providers.tsx`, `hooks/queries.ts` |
| HTTP | `fetch` + Bearer | `src/services/api.ts` |
| Auth UI state | Context + localStorage | `contexts/AuthContext.tsx` |
| Theme / AQI standard | Contexts | `ThemeContext`, `AqiStandardContext` |
| CSS | Tailwind 4 via `@tailwindcss/vite` | Vite plugins |
| Map | Leaflet + react-leaflet | `components/map/` |
| Charts | Recharts | `components/charts/` |
| Chat render | react-markdown + remark-gfm | `components/chatbot/ChatPanel.tsx` |
| Forms / validation | react-hook-form, zod, resolvers | dependencies |
| Icons | lucide-react | layout / chat |
| Lint | oxlint | `frontend/.oxlintrc.json` |

**Frontend conventions**

- Pages are thin wrappers.
- Shared UI → `components/shared`.
- Feature UI → `components/{dashboard,map,air-quality,chatbot,charts,...}`.
- Data access only via hooks + `api.ts` (no provider keys in the browser).

### 3.2 Backend stack

| Area | Technology | Location |
|------|------------|----------|
| Language / image | Python 3.12 | `Dockerfile` |
| Framework | FastAPI | `app/main.py` |
| Server | Uvicorn | compose / Dockerfile |
| Config | pydantic-settings | `app/core/config.py` |
| Auth | JWT HS256 (`python-jose`), bcrypt | `app/core/security.py` |
| Dependencies | HTTPBearer, roles | `app/core/deps.py` |
| ORM | SQLAlchemy 2 + GeoAlchemy2 | `app/models`, `core/database.py` |
| DB driver | psycopg | `DATABASE_URL` |
| Migrations | Alembic | `migrations/versions/0001_initial.py` |
| Jobs | APScheduler | `app/workers/scheduler.py` |
| HTTP out | httpx | `app/integrations/*` |
| Uploads | python-multipart | reports + `/uploads` |

### 3.3 APIs stack & implementation

| Aspect | Detail |
|--------|--------|
| Style | REST JSON (+ multipart for report create) |
| Mount | `APIRouter(prefix="/api/v1")` in `router.py` |
| Docs | FastAPI Swagger `/docs` |
| CORS | From `CORS_ORIGINS` |
| Call path | Route → Depends(db/auth) → service → ORM/integration → JSON |

**Not in repo:** GraphQL, gRPC, Next.js route handlers, WebSockets — `[Unverified / Not found in codebase]`.

**Internal API call workflow**

1. Client `api(path)` sets JSON Content-Type (unless FormData) and Bearer token.
2. Vite proxies to Uvicorn.
3. FastAPI matches route; injects DB session; optionally validates JWT / roles.
4. Handler calls service; may `await ensure_live_readings_for_city`.
5. Service reads/writes PostGIS; may call httpx clients.
6. Handler returns dict/list → JSON response (204 supported in client).

### 3.4 Database & DB stack

| Aspect | Detail |
|--------|--------|
| Engine | PostgreSQL 16 + PostGIS (`postgis/postgis:16-3.4`) |
| Connection | `postgresql+psycopg://...` |
| Schema evolution | Alembic `0001_initial` |
| Bootstrap SQL | `database/init/01-postgis.sql` |
| Seed | `app/seed.py` + `geonames_catalog.py` |

**Core tables:** `users`, `data_providers`, `data_provider_licenses`, `cities`, `locations`, `air_quality_data`, `environmental_hazards`, `forecasts`, `watchpoints`, `notifications`, `reports`, `chat_conversations`, `chat_messages`.

---

## 4. APIs & SDKs Inventory

### 4.1 Internal REST APIs

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET | `/health` | Public | demo_mode + provider key flags |
| POST | `/api/v1/auth/register` | Public | JWT + user |
| POST | `/api/v1/auth/login` | Public | Inactive → 401 |
| GET | `/api/v1/auth/me` | Bearer | |
| GET | `/api/v1/cities` | Public | `q`, `country`, `limit`, `offset` |
| GET | `/api/v1/cities/rankings` | Public | Featured rankings |
| GET | `/api/v1/cities/{slug}` | Public | Ensure + detail |
| GET | `/api/v1/air-quality/current` | Public | Ensure + current |
| GET | `/api/v1/air-quality/history` | Public | Ensure + history |
| GET | `/api/v1/air-quality/forecast` | Public | Derived from stored current |
| GET | `/api/v1/air-quality/standards` | Public | Sample calculation |
| GET | `/api/v1/hazards` | Public | |
| GET | `/api/v1/hazards/nearby` | Public | |
| GET | `/api/v1/hazards/{id}` | Public | |
| GET | `/api/v1/map/stations` | Public | Optional bbox; demo filtered off when not demo_mode |
| GET | `/api/v1/map/hazards` | Public | |
| GET | `/api/v1/map/reports` | Public | |
| CRUD | `/api/v1/watchpoints` | Bearer | Own resources |
| GET/PATCH | `/api/v1/notifications...` | Bearer | |
| GET/POST/... | `/api/v1/reports...` | Mixed | Create needs auth; list guests → approved |
| POST/GET/DELETE | `/api/v1/chat/...` | Optional | Ownership on user threads |
| GET | `/api/v1/dashboard/summary` | Public | Lahore focus + rankings + weather Forecast |
| GET/PATCH | `/api/v1/admin/...` | Admin/Moderator | Stats + moderation |
| GET | `/uploads/*` | Public | Uploaded images |

### 4.2 External APIs consumed

| Provider | Client module | Used for | Key env |
|----------|---------------|----------|---------|
| OpenAQ v3 | `integrations/openaq` | Stations + latest readings | `OPENAQ_API_KEY` |
| OpenWeather | `integrations/openweather` | Pollution + current weather | `OPENWEATHER_API_KEY` |
| USGS | `integrations/usgs` | Earthquakes M≥4.5 | None |
| NASA EONET | `integrations/nasa_eonet` | Open natural events | None |
| NASA FIRMS | `integrations/nasa_firms` | Active fires CSV | `NASA_FIRMS_MAP_KEY` |
| Google Gemini | `integrations/gemini` | EcoSense replies | `GEMINI_API_KEY` |
| GeoNames | `geonames_catalog` | City seed dump | Network at seed |
| OSM tiles | Leaflet URL | Map tiles only | Browser |

`OpenWeatherClient.air_pollution_forecast` exists but is **not** called by scheduler/ingest — `[Unverified as used / method present unused]`.

### 4.3 SDKs / libraries (roles)

**Backend:** fastapi, uvicorn, sqlalchemy, geoalchemy2, psycopg, alembic, pydantic-settings, python-jose, bcrypt, httpx, apscheduler, python-multipart, email-validator, pytest.

**Frontend:** react, react-router-dom, @tanstack/react-query, leaflet, react-leaflet, recharts, react-markdown, remark-gfm, zod, react-hook-form, tailwindcss, lucide-react, vite.

**Not found:** Stripe, Firebase, AWS SDK, Sentry, Redis client, Socket.IO, OAuth social SDKs.

---

## 5. Data Flow Walkthrough (Fetch, Store, Retrieve & Response)

### 5.1 Login

1. **Send:** `POST /auth/login` JSON email/password.  
2. **Validate/store:** Verify bcrypt hash; require `is_active`; issue JWT (no server session table).  
3. **Client store:** `localStorage.eh_aqi_token`.  
4. **Later retrieve:** Bearer on each `api()` call → `get_current_user`.  
5. **Response:** `{ access_token, user }`.

### 5.2 Dashboard summary

1. **Send:** `GET /dashboard/summary`.  
2. **Read:** Lahore current AQ; featured rankings; active hazards; cities list (limited); latest weather `Forecast` for Lahore.  
3. **Response:** JSON consumed by `DashboardPage` / `DashboardPanels`.  
4. **Cache:** React Query only.

### 5.3 Cold city AQ (UI)

1. User searches city on Air Quality page → selects slug.  
2. `useCurrentAirQuality` / `useAirQualityHistory` hit API.  
3. Route `ensure_live_readings_for_city` → providers if needed → DB.  
4. Preferred non-demo location + `calculate_all_standards` → UI badges/charts.

### 5.4 EcoSense

1. User asks e.g. “AQI in Tokyo?”.  
2. Resolve `tokyo` from `cities` → ensure readings → context JSON.  
3. Gemini (or fallback) → persist messages → Markdown bubble.

### 5.5 Watchpoint alert

1. User creates watchpoint (lat/lon, radius, AQI threshold).  
2. Scheduler evaluates hazards nearby + AQI of nearest city with locations.  
3. Inserts `notifications` with dedupe keys / cooldown.  
4. UI loads via authenticated notifications API.

### 5.6 Report with image

1. Multipart POST with JWT.  
2. Image saved under `UPLOAD_DIR`; served at `/uploads/...`.  
3. Row in `reports` status `pending` until moderated.

---

## 6. Folder & File Reference

| Path | Purpose |
|------|---------|
| `frontend/src/pages/` | Route screens |
| `frontend/src/components/` | UI by domain |
| `frontend/src/hooks/queries.ts` | React Query API hooks |
| `frontend/src/services/api.ts` | Fetch + JWT + FormData |
| `frontend/src/app/router.tsx` | Client routes |
| `frontend/vite.config.ts` | Proxy + `@` alias |
| `backend/app/main.py` | App, CORS, lifespan, health |
| `backend/app/api/v1/` | REST routers |
| `backend/app/services/` | Business logic, ingest, GeoNames |
| `backend/app/integrations/` | External HTTP clients |
| `backend/app/aqi_engine/` | AQI standards |
| `backend/app/models/` | ORM tables |
| `backend/app/schemas/` | Pydantic IO |
| `backend/app/core/` | config, db, security, deps |
| `backend/app/workers/scheduler.py` | Background jobs |
| `backend/app/seed.py` | Bootstrap data |
| `backend/app/data/world_cities.json` | Curated priority cities |
| `backend/migrations/` | Alembic |
| `database/init/` | PostGIS extensions |
| `docker-compose.yml` | db + api |
| `.env.example` | Env template |
| `docs/` | Additional human docs |
| `docx/project-architecture-and-workflow.md` | **This complete architecture doc** |
| `start.ps1` / `start.cmd` | One-command local run |

---

## 7. Appendix: Environment, ER, Gaps

### 7.1 Environment (`.env.example`)

| Variable | Purpose |
|----------|---------|
| `SECRET_KEY` | JWT signing |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime (default 1440) |
| `CORS_ORIGINS` | Allowed frontends |
| `DATABASE_URL` | SQLAlchemy URL (Compose overrides host to `db`) |
| `DEMO_MODE` | Demo seed on/off; live mode hides demo stations |
| `OPENAQ_API_KEY` | OpenAQ |
| `OPENWEATHER_API_KEY` | OpenWeather |
| `NASA_FIRMS_MAP_KEY` | FIRMS |
| `GEMINI_API_KEY` / `GEMINI_MODEL` | EcoSense |
| `INGEST_*_SECONDS` | Scheduler intervals |
| `UPLOAD_DIR` / `MAX_UPLOAD_MB` | Report files |

### 7.2 Frontend routes (router)

| Path | Page | Gate |
|------|------|------|
| `/` | Landing | Public |
| `/dashboard` | Dashboard | Public |
| `/map` | Map | Public |
| `/air-quality` | AQ explorer | Public |
| `/hazards` | Hazards | Public |
| `/cities/:slug` | City detail | Public |
| `/watchpoints` | Watchpoints | `RequireAuth` |
| `/notifications` | Notifications | `RequireAuth` |
| `/reports` | Reports | `RequireAuth` |
| `/assistant` | EcoSense | Public (guest chat OK) |
| `/admin` | Admin | `RequireAuth` + role |
| `/login`, `/register` | Auth | Public |

### 7.3 Scheduler intervals (defaults)

| Job | Default seconds | Config key |
|-----|-----------------|------------|
| OpenAQ | 1800 | `INGEST_AIR_QUALITY_SECONDS` |
| OpenWeather | 3600 | `INGEST_WEATHER_SECONDS` |
| USGS | 600 | `INGEST_EARTHQUAKES_SECONDS` |
| EONET | 900 | `INGEST_EONET_SECONDS` |
| FIRMS | 3600 | `INGEST_FIRMS_SECONDS` |
| Watchpoints | 900 | Hardcoded in scheduler |

### 7.4 Explicit gaps

| Topic | Status |
|-------|--------|
| Redis / server response cache | Not found |
| WebSockets / SSE push notifications | Not found |
| OAuth / refresh tokens / cookie sessions | Not found (JWT only) |
| OpenWeather pollution **forecast** ingest | Client method unused by jobs |
| Payment / email / SMS / analytics SDKs | Not found |
| K8s / cloud IaC beyond Compose | Not found in repo (see `docs/deployment.md` for notes) |

---

## Short summary (Roman Urdu)

Yeh system **React frontend + FastAPI backend + PostGIS DB** hai. Data pehle **external APIs** se aata hai (OpenAQ, OpenWeather, USGS, EONET, FIRMS), **database mein store** hota hai, phir website aur **EcoSense AI** usi DB se padhte hain. Featured cities schedule par update hoti hain; baaki cities **on-demand** fetch → store → display. Login **JWT** se hai. Architecture hamesha **thin routes → services → integrations → DB** follow karti hai.

---

*Document grounded in repository inspection. Prefer this file + source code if older notes disagree.*
