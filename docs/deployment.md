# Deployment notes (free / local first)

## Local

1. `docker compose up --build`
2. `cd frontend && npm run dev`

## Production-ish free options

- Frontend: Cloudflare Pages / Netlify / Vercel static build (`npm run build`)
- API: Railway / Render / Fly.io free tiers (attach managed Postgres with PostGIS if available)
- Database: prefer a PostGIS-enabled Postgres instance

Set secrets via host environment variables. Never commit `.env`.

CORS: set `CORS_ORIGINS` to your frontend origin.
