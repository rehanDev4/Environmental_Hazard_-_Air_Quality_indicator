"""PostGIS geometry helpers."""

from __future__ import annotations

import math

from geoalchemy2 import WKTElement


def point_wkt(lon: float, lat: float, *, srid: int = 4326) -> WKTElement:
    return WKTElement(f"POINT({lon} {lat})", srid=srid)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometers between two WGS84 points."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))
