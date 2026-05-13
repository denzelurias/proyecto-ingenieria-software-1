from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.dependencies import current_user, template_context, templates, upload_file_path
from app.services import find_valid_upload_session, save_inspection_upload


router = APIRouter()


@router.get("/u/{token}", name="upload_page")
def upload_page(token: str, request: Request, db: Session = Depends(get_db)):
    upload_session = find_valid_upload_session(db, token)
    if not upload_session:
        return templates.TemplateResponse(
            request,
            "upload_expired.html",
            template_context(request, token=token),
            status_code=404,
        )
    return templates.TemplateResponse(
        request,
        "upload.html",
        template_context(request, upload_session=upload_session, token=token, error=None, success=False),
    )


@router.post("/u/{token}")
async def upload_evidence(
    token: str,
    request: Request,
    kilometraje: int | None = Form(None),
    nivel_combustible: int | None = Form(None),
    estado_llantas: str = Form("sin_evaluar"),
    observacion: str = Form(""),
    dano_critico: bool = Form(False),
    foto: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    upload_session = find_valid_upload_session(db, token)
    if not upload_session:
        return templates.TemplateResponse(
            request,
            "upload_expired.html",
            template_context(request, token=token),
            status_code=404,
        )

    content = await foto.read()
    if not content:
        return templates.TemplateResponse(
            request,
            "upload.html",
            template_context(
                request,
                upload_session=upload_session,
                token=token,
                error="Selecciona una imagen antes de enviar.",
                success=False,
            ),
            status_code=400,
        )

    try:
        from io import BytesIO

        save_inspection_upload(
            db,
            upload_session,
            BytesIO(content),
            foto.filename or "evidencia",
            foto.content_type or "",
            len(content),
            kilometraje,
            nivel_combustible,
            estado_llantas,
            observacion,
            dano_critico,
        )
    except ValueError as exc:
        return templates.TemplateResponse(
            request,
            "upload.html",
            template_context(
                request,
                upload_session=upload_session,
                token=token,
                error=str(exc),
                success=False,
            ),
            status_code=400,
        )

    upload_session = find_valid_upload_session(db, token)
    return templates.TemplateResponse(
        request,
        "upload.html",
        template_context(request, upload_session=upload_session, token=token, error=None, success=True),
    )


@router.get("/media/inspecciones/{stored_name}")
def inspection_media(stored_name: str, request: Request, db: Session = Depends(get_db)):
    if not current_user(request, db):
        return RedirectResponse("/login", status_code=303)
    path = upload_file_path(stored_name)
    if not path.exists() or settings.upload_dir not in path.resolve().parents:
        return RedirectResponse("/inspecciones", status_code=303)
    return FileResponse(path)
