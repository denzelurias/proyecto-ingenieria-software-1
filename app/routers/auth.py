from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request, Response
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import current_user, template_context, templates
from app.models import Usuario
from app.security import create_session_token, verify_password


router = APIRouter()


@router.get("/login")
def login_page(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if user:
        return RedirectResponse("/dashboard", status_code=303)
    return templates.TemplateResponse(
        request,
        "login.html",
        template_context(request, error=None),
    )


@router.post("/login")
def login(
    request: Request,
    response: Response,
    correo: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    user = db.scalar(select(Usuario).where(Usuario.correo == correo.strip().lower(), Usuario.activo.is_(True)))
    if not user or not verify_password(password, user.password_hash):
        return templates.TemplateResponse(
            request,
            "login.html",
            template_context(request, error="Correo o contrasena incorrectos."),
            status_code=400,
        )

    redirect = RedirectResponse("/registro", status_code=303)
    redirect.set_cookie(
        settings.session_cookie,
        create_session_token(user.id_usuario),
        httponly=True,
        samesite="lax",
        max_age=settings.session_max_age_seconds,
    )
    return redirect


@router.post("/logout")
def logout():
    redirect = RedirectResponse("/login", status_code=303)
    redirect.delete_cookie(settings.session_cookie)
    return redirect
