"""Bootstrap local Postgres without PostGIS (stores WKT in TEXT geom columns)."""

from __future__ import annotations

from sqlalchemy import Text

from app import models  # noqa: F401
from app.core.database import Base, engine


def prepare_metadata_without_postgis() -> None:
    for table in Base.metadata.tables.values():
        if "geom" in table.c:
            table.c["geom"].type = Text()
        # Drop GiST spatial indexes that require PostGIS types
        for index in list(table.indexes):
            using = (index.kwargs or {}).get("postgresql_using")
            if using == "gist" or any(getattr(col, "name", None) == "geom" for col in index.columns):
                table.indexes.remove(index)


def main() -> None:
    prepare_metadata_without_postgis()
    Base.metadata.create_all(bind=engine)
    print("Tables created (PostGIS-free local mode).")

    import app.seed as seed_mod

    class _WKT(str):
        def __new__(cls, wkt: str, srid: int = 4326):
            return str.__new__(cls, wkt)

    seed_mod.WKTElement = _WKT  # type: ignore[attr-defined]
    seed_mod.seed(skip_create=True)


if __name__ == "__main__":
    main()
