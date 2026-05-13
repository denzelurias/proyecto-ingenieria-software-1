from __future__ import annotations

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR, ensure_data_dirs, settings
from app.database import SessionLocal, init_db
from app.routers import admin, api, auth, uploads
from app.services import bootstrap_database


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name)
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "app" / "static")), name="static")

    @app.on_event("startup")
    def startup() -> None:
        ensure_data_dirs()
        init_db()
        with SessionLocal() as db:
            bootstrap_database(db)

    app.include_router(auth.router)
    app.include_router(admin.router)
    app.include_router(uploads.router)
    app.include_router(api.router)
    return app


app = create_app()

