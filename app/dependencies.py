from __future__ import annotations

from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.config import BASE_DIR, settings
from app.models import Usuario
from app.security import verify_session_token


templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


def current_user(request: Request, db: Session) -> Usuario | None:
    identity = verify_session_token(request.cookies.get(settings.session_cookie))
    if not identity:
        return None
    user = db.get(Usuario, identity.user_id)
    if not user or not user.activo:
        return None
    return user


def template_context(request: Request, user: Usuario | None = None, **extra):
    context = {"request": request, "user": user, "app_name": settings.app_name}
    context.update(extra)
    return context


def upload_file_path(stored_name: str) -> Path:
    return settings.upload_dir / stored_name

