# AQI calculation engines

All four engines consume the same normalized pollutant map and return independent indices.

## US EPA 2024

- Piecewise-linear interpolation
- Revised PM2.5 breakpoints (May 2024)
- Overall AQI = maximum valid sub-index

## EEA

- Six hourly categories: Good → Extremely Poor
- Pollutants: PM2.5, PM10, NO2, O3, SO2
- Incomplete coverage is reported in `limitations`

## Punjab / PEQS

- Statutory ratio: `(measured / PEQS limit) × 100`
- Operational 7-band dashboard scale 0–500 kept distinct in metadata
- Limit table is configurable; verify against official gazette before regulatory use

## India CPCB

- National AQI breakpoints for PM10, PM2.5, NO2, SO2, CO, O3, NH3, Pb
- Overall = max sub-index

## Regression fixture

Lahore PM2.5 = 112 µg/m³ is covered by unit tests in `backend/app/aqi_engine/tests/`.
