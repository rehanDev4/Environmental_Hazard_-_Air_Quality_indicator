# Deployment notes (free / local first)

## Local

1. Prefer `.\start.cmd` (or `docker compose up -d` + `cd frontend && npm run dev`)
2. Stop with `.\stop.cmd` — this runs `docker compose down` **without** `-v` so the `postgres_data` volume (users, readings, reports) is kept
3. After changing `.env` API keys or `DEMO_MODE`, recreate the API container: `docker compose up -d --force-recreate api`
4. Never run `docker compose down -v` unless you intentionally want a full database wipe

## Production-ish free options

- Frontend: Cloudflare Pages / Netlify / Vercel static build (`npm run build`)
- API: Railway / Render / Fly.io free tiers (attach managed Postgres with PostGIS if available)
- Database: prefer a PostGIS-enabled Postgres instance

Set secrets via host environment variables. Never commit `.env`.

CORS: set `CORS_ORIGINS` to your frontend origin.
