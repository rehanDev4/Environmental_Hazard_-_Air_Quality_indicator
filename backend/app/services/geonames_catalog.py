"""Load GeoNames cities15000 catalog for seed (all countries, pop >= 15k)."""

from __future__ import annotations

import io
import json
import logging
import re
import zipfile
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
GEONAMES_TXT = DATA_DIR / "cities15000.txt"
GEONAMES_URL = "https://download.geonames.org/export/dump/cities15000.zip"
WORLD_CITIES_JSON = DATA_DIR / "world_cities.json"

_SLUG_RE = re.compile(r"[^a-z0-9]+")


def _slugify(text: str) -> str:
    s = _SLUG_RE.sub("-", (text or "").lower().strip()).strip("-")
    return s[:120] or "city"


def world_cities_priority_slugs() -> set[str]:
    """Slugs from hand-curated world_cities.json (always featured)."""
    if not WORLD_CITIES_JSON.exists():
        return set()
    try:
        rows = json.loads(WORLD_CITIES_JSON.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    return {str(r.get("slug") or "").lower() for r in rows if r.get("slug")}


def ensure_cities15000_file() -> Path | None:
    """Return path to cities15000.txt, downloading GeoNames zip once if needed."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if GEONAMES_TXT.exists() and GEONAMES_TXT.stat().st_size > 0:
        return GEONAMES_TXT
    logger.info("Downloading GeoNames cities15000.zip …")
    try:
        with httpx.Client(timeout=120.0, follow_redirects=True) as client:
            resp = client.get(GEONAMES_URL)
            resp.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
                member = next((n for n in zf.namelist() if n.endswith("cities15000.txt")), None)
                if not member:
                    logger.error("cities15000.txt not found in GeoNames zip")
                    return None
                GEONAMES_TXT.write_bytes(zf.read(member))
        logger.info("Saved %s (%s bytes)", GEONAMES_TXT, GEONAMES_TXT.stat().st_size)
        return GEONAMES_TXT
    except Exception:
        logger.exception("Failed to download GeoNames cities15000; will fall back to world_cities.json")
        return None


def iter_geonames_cities(path: Path) -> list[dict]:
    """
    Parse GeoNames cities15000 TSV into city dicts ready for City upsert.

    Featured if: population >= 1_000_000 OR feature code PPLC OR in world_cities.json slugs.
    Slugs disambiguated with country_code on collision.
    """
    priority = world_cities_priority_slugs()
    used_slugs: set[str] = set()
    cities: list[dict] = []

    with path.open(encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if not line.strip():
                continue
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 15:
                continue
            name = cols[1].strip()
            asciiname = (cols[2] or name).strip()
            try:
                lat = float(cols[4])
                lon = float(cols[5])
            except ValueError:
                continue
            feature_code = (cols[7] or "").strip()
            country_code = (cols[8] or "XX").strip().upper()[:3]
            admin1 = (cols[10] or "").strip()
            try:
                population = int(cols[14] or 0)
            except ValueError:
                population = 0

            base = _slugify(asciiname)
            slug = base
            if slug in used_slugs:
                slug = f"{base}-{country_code.lower()}"
            # still collide (same name in same country) — append geonameid
            if slug in used_slugs:
                slug = f"{base}-{cols[0]}"
            used_slugs.add(slug)

            featured = population >= 1_000_000 or feature_code == "PPLC" or slug in priority or base in priority
            cities.append(
                {
                    "name": name[:120],
                    "slug": slug[:140],
                    "country_code": country_code,
                    "region": admin1[:120] if admin1 else None,
                    "latitude": lat,
                    "longitude": lon,
                    "population": population,
                    "is_featured": featured,
                    "description": f"GeoNames populated place ({feature_code or 'P'}) in {country_code}.",
                }
            )
    return cities


def load_catalog_cities() -> list[dict]:
    """
    Preferred: GeoNames cities15000.
    Fallback: world_cities.json rows as dicts.
    """
    path = ensure_cities15000_file()
    if path is not None:
        rows = iter_geonames_cities(path)
        if rows:
            logger.info("Loaded %s cities from GeoNames cities15000", len(rows))
            return rows

    # Fallback curated JSON
    if WORLD_CITIES_JSON.exists():
        try:
            raw = json.loads(WORLD_CITIES_JSON.read_text(encoding="utf-8"))
            out = []
            for row in raw:
                out.append(
                    {
                        "name": row["name"],
                        "slug": row["slug"],
                        "country_code": row["country_code"],
                        "region": row.get("region"),
                        "latitude": float(row["lat"]),
                        "longitude": float(row["lon"]),
                        "population": int(row.get("population") or 0),
                        "is_featured": bool(row.get("featured", True)),
                        "description": row.get("description") or "",
                    }
                )
            logger.info("Loaded %s cities from world_cities.json fallback", len(out))
            return out
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError):
            logger.exception("world_cities.json fallback failed")
    return []
