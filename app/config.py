from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    app_name: str = "GeoFleet"
    data_dir: Path = Path(os.getenv("GEOFLEET_DATA_DIR", BASE_DIR / "data"))
    secret_key: str = os.getenv(
        "GEOFLEET_SECRET_KEY",
        "dev-change-this-secret-before-real-use",
    )
    session_cookie: str = "geofleet_session"
    session_max_age_seconds: int = 8 * 60 * 60
    max_upload_bytes: int = 8 * 1024 * 1024
    allowed_image_mimes: tuple[str, ...] = ("image/jpeg", "image/png", "image/webp")

    @property
    def database_path(self) -> Path:
        return self.data_dir / "geofleet.sqlite3"

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path}"

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads" / "inspecciones"

    @property
    def backup_dir(self) -> Path:
        return self.data_dir / "backups"

    @property
    def legacy_db_path(self) -> Path:
        return self.data_dir / "legacy" / "CarRent.db"


settings = Settings()


def ensure_data_dirs() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.backup_dir.mkdir(parents=True, exist_ok=True)
