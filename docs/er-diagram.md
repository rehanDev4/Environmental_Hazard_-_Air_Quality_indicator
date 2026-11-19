# Database ER overview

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

Spatial columns:

- `cities.geom`, `locations.geom`, `watchpoints.geom`, `reports.geom` → `GEOGRAPHY(Point, 4326)`
- `environmental_hazards.geom` → `GEOMETRY(Geometry, 4326)`
- GiST indexes on geometry/geography columns
