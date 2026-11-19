# System architecture

```
Browser (React/Vite)
  -> /api/v1/* (proxied)
FastAPI
  -> Domain services
  -> AQI engines
  -> PostgreSQL/PostGIS
  -> External providers (HTTPX)
APScheduler workers
  -> USGS / EONET / FIRMS ingest
  -> Watchpoint evaluation
```

## Frontend rules

- Pages are thin wrappers.
- Shared UI lives in `components/shared`.
- Feature UI lives in `components/{dashboard,map,air-quality,hazards,reports,chatbot,charts}`.
- Data access only via hooks + `services/api.ts`.

## Backend rules

- Route handlers stay thin.
- Business logic in `app/services`.
- Provider clients in `app/integrations`.
- Spatial queries use PostGIS (`ST_DWithin`, `ST_Distance`) with coordinate fallback.
