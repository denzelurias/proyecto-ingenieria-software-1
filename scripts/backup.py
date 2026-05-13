from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from app.config import settings


def main() -> None:
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    target = settings.backup_dir / f"backup-{timestamp}"
    target.mkdir(parents=True, exist_ok=False)

    if settings.database_path.exists():
        shutil.copy2(settings.database_path, target / settings.database_path.name)

    uploads_target = target / "uploads"
    if settings.upload_dir.exists():
        shutil.copytree(settings.upload_dir, uploads_target, dirs_exist_ok=True)

    print(f"Respaldo creado en: {target}")


if __name__ == "__main__":
    main()

