from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import current_user, template_context, templates
from app.models import Inspeccion, Mantenimiento, Prestamo, Prestatario, Vehiculo
from app.services import (
    DateRangeError,
    DuplicateVehicleError,
    ServiceError,
    close_loan,
    complete_maintenance,
    create_borrower,
    create_loan,
    create_maintenance,
    create_upload_session,
    create_vehicle,
    critical_inspection_resolved,
    dashboard_counts,
    deactivate_vehicle,
    list_alerts,
)


router = APIRouter()


def _login_redirect() -> RedirectResponse:
    return RedirectResponse("/login", status_code=303)


@router.get("/")
def home(request: Request, db: Session = Depends(get_db)):
    if not current_user(request, db):
        return _login_redirect()
    return RedirectResponse("/registro", status_code=303)


@router.get("/registro")
def loan_register(request: Request, upload_link: str | None = None, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    return _render_loan_register(request, db, user, upload_link=upload_link)


def _render_loan_register(
    request: Request,
    db: Session,
    user,
    upload_link: str | None = None,
    error: str | None = None,
):
    loan_rows = db.scalars(
        select(Prestamo)
        .options(joinedload(Prestamo.vehiculo), joinedload(Prestamo.prestatario))
        .order_by(Prestamo.estado, Prestamo.fecha_salida.desc())
        .limit(12)
    ).all()
    vehicle_rows = db.scalars(
        select(Vehiculo)
        .where(Vehiculo.activo.is_(True), Vehiculo.estado_disponibilidad == "disponible")
        .order_by(Vehiculo.placa)
    ).all()
    borrower_rows = db.scalars(
        select(Prestatario).where(Prestatario.activo.is_(True)).order_by(Prestatario.nombre_completo)
    ).all()
    return templates.TemplateResponse(
        request,
        "loan_register.html",
        template_context(
            request,
            user,
            active="registro",
            loans=loan_rows,
            vehicles=vehicle_rows,
            borrowers=borrower_rows,
            today=date.today(),
            upload_link=upload_link,
            error=error,
        ),
    )


@router.get("/dashboard")
def dashboard(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    recent_loans = db.scalars(
        select(Prestamo)
        .options(joinedload(Prestamo.vehiculo), joinedload(Prestamo.prestatario))
        .order_by(Prestamo.creado_en.desc())
        .limit(6)
    ).all()
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        template_context(
            request,
            user,
            active="dashboard",
            counts=dashboard_counts(db),
            alerts=list_alerts(db),
            recent_loans=recent_loans,
        ),
    )


@router.get("/vehiculos")
def vehicles(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    return _render_vehicles(request, db, user)


def _render_vehicles(request: Request, db: Session, user, error: str | None = None):
    active_rows = db.scalars(
        select(Vehiculo)
        .where(Vehiculo.activo.is_(True))
        .order_by(Vehiculo.placa)
    ).all()
    inactive_rows = db.scalars(
        select(Vehiculo)
        .where(Vehiculo.activo.is_(False))
        .order_by(Vehiculo.fecha_baja.desc(), Vehiculo.placa)
    ).all()
    return templates.TemplateResponse(
        request,
        "vehicles.html",
        template_context(
            request,
            user,
            active="vehiculos",
            active_vehicles=active_rows,
            inactive_vehicles=inactive_rows,
            error=error,
        ),
    )


@router.post("/vehiculos")
def create_vehicle_route(
    request: Request,
    placa: str = Form(""),
    marca: str = Form(""),
    modelo: str = Form(""),
    anio: str = Form(""),
    kilometraje: str = Form("0"),
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    if not placa.strip() or not marca.strip() or not modelo.strip() or not anio.strip():
        return _render_vehicles(
            request,
            db,
            user,
            error="Captura placa, marca, modelo y anio antes de guardar.",
        )
    try:
        parsed_year = int(anio)
        parsed_mileage = int(kilometraje or "0")
    except ValueError:
        return _render_vehicles(
            request,
            db,
            user,
            error="Anio y kilometraje deben ser numeros validos.",
        )
    try:
        create_vehicle(db, placa, marca, modelo, parsed_year, parsed_mileage)
    except DuplicateVehicleError as exc:
        return _render_vehicles(request, db, user, error=str(exc))
    except ServiceError as exc:
        return _render_vehicles(request, db, user, error=str(exc))
    return RedirectResponse("/vehiculos", status_code=303)


@router.post("/vehiculos/{vehicle_id}/baja")
def deactivate_vehicle_route(
    request: Request,
    vehicle_id: int,
    motivo: str = Form(""),
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    if not motivo.strip():
        return _render_vehicles(request, db, user, error="Captura la razon de la baja antes de confirmar.")
    deactivate_vehicle(db, vehicle_id, motivo)
    return RedirectResponse("/vehiculos", status_code=303)


@router.get("/prestatarios")
def borrowers(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    borrower_rows = db.scalars(select(Prestatario).order_by(Prestatario.nombre_completo)).all()
    return templates.TemplateResponse(
        request,
        "borrowers.html",
        template_context(request, user, active="prestatarios", borrowers=borrower_rows),
    )


@router.post("/prestatarios")
def create_borrower_route(
    num_empleado: int = Form(...),
    nombre_completo: str = Form(...),
    telefono: str = Form(...),
    db: Session = Depends(get_db),
):
    create_borrower(db, num_empleado, nombre_completo, telefono)
    return RedirectResponse("/prestatarios", status_code=303)


@router.get("/prestamos")
def loans(request: Request, upload_link: str | None = None, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    loan_rows = db.scalars(
        select(Prestamo)
        .options(joinedload(Prestamo.vehiculo), joinedload(Prestamo.prestatario))
        .order_by(Prestamo.estado, Prestamo.fecha_salida.desc())
    ).all()
    return templates.TemplateResponse(
        request,
        "loans.html",
        template_context(
            request,
            user,
            active="prestamos",
            loans=loan_rows,
            upload_link=upload_link,
        ),
    )


@router.get("/prestamos/{loan_id}")
def loan_detail(
    loan_id: int,
    request: Request,
    upload_link: str | None = None,
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    loan = db.scalars(
        select(Prestamo)
        .options(
            joinedload(Prestamo.vehiculo),
            joinedload(Prestamo.prestatario),
            joinedload(Prestamo.inspecciones).joinedload(Inspeccion.fotos),
        )
        .where(Prestamo.id_prestamo == loan_id)
    ).unique().first()
    if not loan:
        return RedirectResponse("/prestamos", status_code=303)
    unresolved_critical_ids = {
        inspection.id_inspeccion
        for inspection in loan.inspecciones
        if inspection.dano_critico and not critical_inspection_resolved(db, inspection.id_inspeccion)
    }
    return templates.TemplateResponse(
        request,
        "loan_detail.html",
        template_context(
            request,
            user,
            active="prestamos",
            loan=loan,
            upload_link=upload_link,
            unresolved_critical_ids=unresolved_critical_ids,
        ),
    )


@router.post("/prestamos")
def create_loan_route(
    request: Request,
    id_vehiculo: int = Form(...),
    id_prestatario: int = Form(...),
    fecha_salida: date = Form(...),
    fecha_regreso_esperada: date = Form(...),
    proposito: str = Form(""),
    destino: str = Form(""),
    db: Session = Depends(get_db),
):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    try:
        create_loan(db, id_vehiculo, id_prestatario, fecha_salida, fecha_regreso_esperada, proposito, destino)
    except (DateRangeError, ServiceError) as exc:
        return _render_loan_register(request, db, user, error=str(exc))
    return RedirectResponse("/registro", status_code=303)


@router.post("/prestamos/{loan_id}/cerrar")
def close_loan_route(
    request: Request,
    loan_id: int,
    kilometraje: int | None = Form(None),
    db: Session = Depends(get_db),
):
    close_loan(db, loan_id, kilometraje)
    return RedirectResponse(_return_after_loan_action(request), status_code=303)


@router.post("/prestamos/{loan_id}/sesiones-carga")
def create_loan_upload_session(
    request: Request,
    loan_id: int,
    tipo_evidencia: str = Form(...),
    db: Session = Depends(get_db),
):
    _, raw_token = create_upload_session(db, tipo_evidencia=tipo_evidencia, loan_id=loan_id)
    upload_link = str(request.url_for("upload_page", token=raw_token))
    target = _return_after_loan_action(request)
    return RedirectResponse(f"{target}?upload_link={upload_link}", status_code=303)


def _return_to_register_or_loans(request: Request) -> str:
    referer = request.headers.get("referer", "")
    if "/registro" in referer:
        return "/registro"
    return "/prestamos"


def _return_after_loan_action(request: Request) -> str:
    referer = request.headers.get("referer", "")
    if "/registro" in referer:
        return "/registro"
    marker = "/prestamos/"
    if marker in referer:
        path = referer.split(marker, 1)[1].split("?", 1)[0].split("#", 1)[0]
        loan_id = path.split("/", 1)[0]
        if loan_id.isdigit():
            return f"/prestamos/{loan_id}"
    return "/prestamos"


@router.get("/mantenimiento")
def maintenance(request: Request, inspeccion_id: int | None = None, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    maintenance_rows = db.scalars(
        select(Mantenimiento)
        .options(
            joinedload(Mantenimiento.vehiculo),
            joinedload(Mantenimiento.inspeccion_origen).joinedload(Inspeccion.prestamo),
        )
        .order_by(Mantenimiento.estado, Mantenimiento.fecha_programada)
    ).all()
    vehicle_rows = db.scalars(select(Vehiculo).where(Vehiculo.activo.is_(True)).order_by(Vehiculo.placa)).all()
    selected_inspection = None
    if inspeccion_id is not None:
        selected_inspection = db.scalar(
            select(Inspeccion)
            .options(joinedload(Inspeccion.prestamo).joinedload(Prestamo.vehiculo))
            .where(Inspeccion.id_inspeccion == inspeccion_id)
        )
    return templates.TemplateResponse(
        request,
        "maintenance.html",
        template_context(
            request,
            user,
            active="mantenimiento",
            maintenances=maintenance_rows,
            vehicles=vehicle_rows,
            alerts=list_alerts(db),
            selected_inspection=selected_inspection,
        ),
    )


@router.post("/mantenimiento")
def create_maintenance_route(
    id_vehiculo: int = Form(...),
    tipo: str = Form(...),
    descripcion: str = Form(...),
    prioridad: str = Form("media"),
    fecha_programada: date | None = Form(None),
    kilometraje_programado: int | None = Form(None),
    costo: float | None = Form(None),
    id_inspeccion_origen: int | None = Form(None),
    db: Session = Depends(get_db),
):
    create_maintenance(
        db,
        id_vehiculo,
        tipo,
        descripcion,
        prioridad,
        fecha_programada,
        kilometraje_programado,
        costo,
        inspection_id=id_inspeccion_origen,
    )
    return RedirectResponse("/mantenimiento", status_code=303)


@router.post("/mantenimiento/{maintenance_id}/completar")
def complete_maintenance_route(
    maintenance_id: int,
    kilometraje_realizado: int | None = Form(None),
    db: Session = Depends(get_db),
):
    complete_maintenance(db, maintenance_id, kilometraje_realizado)
    return RedirectResponse("/mantenimiento", status_code=303)


@router.get("/inspecciones")
def inspections(request: Request, db: Session = Depends(get_db)):
    user = current_user(request, db)
    if not user:
        return _login_redirect()
    inspection_rows = db.scalars(
        select(Inspeccion)
        .options(joinedload(Inspeccion.prestamo).joinedload(Prestamo.vehiculo), joinedload(Inspeccion.fotos))
        .order_by(Inspeccion.fecha_inspeccion.desc())
        .limit(80)
    ).unique().all()
    return templates.TemplateResponse(
        request,
        "inspections.html",
        template_context(request, user, active="inspecciones", inspections=inspection_rows),
    )
