"""PostGIS geometry helpers."""

from __future__ import annotations

from geoalchemy2 import WKTElement


def point_wkt(lon: float, lat: float, *, srid: int = 4326) -> WKTElement:
    return WKTElement(f"POINT({lon} {lat})", srid=srid)
