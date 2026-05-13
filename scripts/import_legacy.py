from __future__ import annotations

from app.database import SessionLocal, init_db
from app.services import import_legacy_database
from app.config import settings


def main() -> None:
    if not settings.legacy_db_path.exists():
        raise SystemExit(f"No existe la base legacy: {settings.legacy_db_path}")

    init_db()
    with SessionLocal() as db:
        import_legacy_database(db, settings.legacy_db_path)
    print("Importacion legacy finalizada.")


if __name__ == "__main__":
    main()

