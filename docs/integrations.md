# External API integrations

| Provider | Purpose | Auth | Notes |
|----------|---------|------|-------|
| OpenAQ v3 | Station measurements | `X-API-Key` | ~60/min, 2000/hr |
| OpenWeather | Weather + air pollution | `appid` | Modeled grid ≠ station |
| USGS | Earthquakes | none | GeoJSON feed |
| NASA EONET | Natural events | none | Open events |
| NASA FIRMS | Active fires | `MAP_KEY` | CSV area API |
| Gemini | EcoSense AI | API key backend-only | Free-tier model configurable |
| OpenStreetMap | Map tiles | none | Attribution required |

All credentialed calls happen on the backend. Missing keys enable labeled demonstration mode.
