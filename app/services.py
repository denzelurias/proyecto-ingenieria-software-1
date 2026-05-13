from __future__ import annotations

import shutil
import sqlite3
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.models import (
    FotoInspeccion,
    Inspeccion,
    Mantenimiento,
    Prestamo,
    Prestatario,
    SesionCarga,
    Usuario,
    Vehiculo,
)
from app.security import hash_password, new_public_token, token_hash


DEFAULT_ADMIN_EMAIL = "secretaria.geologia@unison.mx"
DEFAULT_ADMIN_PASSWORD = "admin1234"


class ServiceError(ValueError):
    pass


class DuplicateVehicleError(ServiceError):
    pass


class DateRangeError(ServiceError):
    pass


@dataclass(frozen=True)
class Alert:
    kind: str
    severity: str
    title: str
    detail: str
    target_url: str


def bootstrap_database(db: Session) -> None:
    if db.scalar(select(func.count(Usuario.id_usuario))) == 0:
        db.add(
            Usuario(
                nombre_completo="Secretaria Departamento de Geologia",
                correo=DEFAULT_ADMIN_EMAIL,
                password_hash=hash_password(DEFAULT_ADMIN_PASSWORD),
            )
        )
        db.commit()

    if settings.legacy_db_path.exists() and db.scalar(select(func.count(Vehiculo.id_vehiculo))) == 0:
        import_legacy_database(db, settings.legacy_db_path)


def import_legacy_database(db: Session, legacy_path: Path) -> None:
    connection = sqlite3.connect(legacy_path)
    connection.row_factory = sqlite3.Row
    try:
        for row in connection.execute("SELECT * FROM Vehiculo"):
            db.add(
                Vehiculo(
                    id_vehiculo=row["id_vehiculo"],
                    placa=str(row["placa"]).upper(),
                    marca=row["marca"],
                    modelo=row["modelo"],
                    anio=row["anio"],
                    kilometraje=row["kilometraje"],
                    estado_disponibilidad=_normalize_vehicle_status(row["estado_disponibilidad"]),
                )
            )

        for row in connection.execute("SELECT * FROM Prestatario"):
            db.add(
                Prestatario(
                    id_prestatario=row["id_prestatario"],
                    num_empleado=row["num_empleado"],
                    nombre_completo=row["nombre_completo"],
                    telefono=row["telefono"],
                )
            )

        db.flush()

        for row in connection.execute("SELECT * FROM Prestamo"):
            estado = "devuelto" if row["fecha_devolucion_real"] else "activo"
            db.add(
                Prestamo(
                    id_prestamo=row["id_prestamo"],
                    id_vehiculo=row["id_vehiculo"],
                    id_prestatario=row["id_prestatario"],
                    fecha_salida=_parse_date(row["fecha_salida"]),
                    fecha_regreso_esperada=_parse_date(row["fecha_regreso_esperada"]),
                    fecha_devolucion_real=_parse_optional_date(row["fecha_devolucion_real"]),
                    estado=estado,
                )
            )

        db.flush()

        for row in connection.execute("SELECT * FROM Inspeccion"):
            db.add(
                Inspeccion(
                    id_inspeccion=row["id_inspeccion"],
                    id_prestamo=row["id_prestamo"],
                    tipo_inspeccion=_normalize_inspection_type(row["tipo_inspeccion"]),
                    fecha_inspeccion=_parse_datetime(row["fecha_inspeccion"]),
                    nivel_combustible=row["nivel_combustible"],
                    estado_llantas=row["estado_llantas"],
                    observacion_dano=row["observacion_dano"],
                )
            )

        for row in connection.execute("SELECT * FROM Mantenimiento"):
            db.add(
                Mantenimiento(
                    id_mantenimiento=row["id_mantenimiento"],
                    id_vehiculo=row["id_vehiculo"],
                    tipo=row["tipo"],
                    descripcion=row["descripcion"],
                    estado=_normalize_maintenance_status(row["estado"]),
                )
            )

        db.commit()
    finally:
        connection.close()


def create_vehicle(
    db: Session,
    placa: str,
    marca: str,
    modelo: str,
    anio: int,
    kilometraje: int,
) -> Vehiculo:
    normalized_plate = placa.strip().upper()
    if not normalized_plate:
        raise ServiceError("Captura una placa valida.")
    if db.scalar(select(Vehiculo).where(Vehiculo.placa == normalized_plate)):
        raise DuplicateVehicleError("La placa ya esta registrada. Captura otra placa valida.")

    vehicle = Vehiculo(
        placa=normalized_plate,
        marca=marca.strip(),
        modelo=modelo.strip(),
        anio=anio,
        kilometraje=kilometraje,
        estado_disponibilidad="disponible",
    )
    db.add(vehicle)
    db.commit()
    db.refresh(vehicle)
    return vehicle


def deactivate_vehicle(db: Session, vehicle_id: int, motivo: str) -> None:
    vehicle = db.get(Vehiculo, vehicle_id)
    if not vehicle:
        return
    vehicle.activo = False
    vehicle.estado_disponibilidad = "baja"
    vehicle.fecha_baja = date.today()
    vehicle.motivo_baja = motivo.strip() or "Baja administrativa"
    db.commit()


def create_borrower(db: Session, num_empleado: int, nombre: str, telefono: str) -> Prestatario:
    borrower = Prestatario(
        num_empleado=num_empleado,
        nombre_completo=nombre.strip(),
        telefono=telefono.strip(),
    )
    db.add(borrower)
    db.commit()
    db.refresh(borrower)
    return borrower


def create_loan(
    db: Session,
    vehicle_id: int,
    borrower_id: int,
    fecha_salida: date,
    fecha_regreso_esperada: date,
    proposito: str | None = None,
    destino: str | None = None,
) -> Prestamo:
    if fecha_regreso_esperada < fecha_salida:
        raise DateRangeError("La fecha de regreso no puede ser anterior a la fecha de salida.")

    vehicle = db.get(Vehiculo, vehicle_id)
    if not vehicle or not vehicle.activo or vehicle.estado_disponibilidad != "disponible":
        raise ServiceError("El vehiculo no esta disponible para prestamo.")

    loan = Prestamo(
        id_vehiculo=vehicle_id,
        id_prestatario=borrower_id,
        fecha_salida=fecha_salida,
        fecha_regreso_esperada=fecha_regreso_esperada,
        proposito=proposito,
        destino=destino,
        estado="activo",
    )
    vehicle.estado_disponibilidad = "en_prestamo"
    db.add(loan)
    db.commit()
    db.refresh(loan)
    return loan


def close_loan(db: Session, loan_id: int, kilometraje: int | None = None) -> None:
    loan = db.scalar(
        select(Prestamo)
        .options(joinedload(Prestamo.vehiculo))
        .where(Prestamo.id_prestamo == loan_id)
    )
    if not loan:
        return
    loan.fecha_devolucion_real = date.today()
    loan.estado = "devuelto"
    loan.vehiculo.estado_disponibilidad = "disponible"
    if kilometraje is not None and kilometraje > loan.vehiculo.kilometraje:
        loan.vehiculo.kilometraje = kilometraje
    db.commit()


def create_upload_session(
    db: Session,
    tipo_evidencia: str,
    loan_id: int | None = None,
    maintenance_id: int | None = None,
    hours_valid: int = 24,
) -> tuple[SesionCarga, str]:
    raw_token = new_public_token()
    session = SesionCarga(
        token_hash=token_hash(raw_token),
        id_prestamo=loan_id,
        id_mantenimiento=maintenance_id,
        tipo_evidencia=tipo_evidencia,
        expira_en=_utcnow() + timedelta(hours=hours_valid),
        usos_maximos=10,
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session, raw_token


def find_valid_upload_session(db: Session, raw_token: str) -> SesionCarga | None:
    session = db.scalar(
        select(SesionCarga)
        .options(joinedload(SesionCarga.prestamo).joinedload(Prestamo.vehiculo))
        .where(SesionCarga.token_hash == token_hash(raw_token))
    )
    if not session:
        return None
    if not session.activa or session.expira_en < _utcnow() or session.usos >= session.usos_maximos:
        return None
    return session


def save_inspection_upload(
    db: Session,
    upload_session: SesionCarga,
    file: BinaryIO,
    original_filename: str,
    content_type: str,
    file_size: int,
    kilometraje: int | None,
    nivel_combustible: int | None,
    estado_llantas: str,
    observacion: str | None,
    dano_critico: bool,
) -> Inspeccion:
    if content_type not in settings.allowed_image_mimes:
        raise ValueError("Formato no permitido. Usa JPG, PNG o WebP.")
    if file_size > settings.max_upload_bytes:
        raise ValueError("La imagen excede el tamano maximo permitido.")
    if not upload_session.id_prestamo:
        raise ValueError("La sesion no esta asociada a un prestamo.")

    inspection = Inspeccion(
        id_prestamo=upload_session.id_prestamo,
        tipo_inspeccion=upload_session.tipo_evidencia,
        kilometraje=kilometraje,
        nivel_combustible=nivel_combustible,
        estado_llantas=estado_llantas,
        observacion_dano=observacion,
        dano_critico=dano_critico,
    )
    db.add(inspection)
    db.flush()

    suffix = _safe_image_suffix(content_type)
    stored_name = f"{new_public_token()}{suffix}"
    target = settings.upload_dir / stored_name
    with target.open("wb") as output:
        shutil.copyfileobj(file, output)

    db.add(
        FotoInspeccion(
            id_inspeccion=inspection.id_inspeccion,
            nombre_original=Path(original_filename or "evidencia").name,
            nombre_guardado=stored_name,
            ruta_relativa=f"uploads/inspecciones/{stored_name}",
            content_type=content_type,
            tamano_bytes=file_size,
            observacion=observacion,
        )
    )
    upload_session.usos += 1
    db.commit()
    db.refresh(inspection)
    return inspection


def create_maintenance(
    db: Session,
    vehicle_id: int,
    tipo: str,
    descripcion: str,
    prioridad: str,
    fecha_programada: date | None,
    kilometraje_programado: int | None,
    costo: float | None,
    inspection_id: int | None = None,
) -> Mantenimiento:
    maintenance = Mantenimiento(
        id_vehiculo=vehicle_id,
        id_inspeccion_origen=inspection_id,
        tipo=tipo.strip(),
        descripcion=descripcion.strip(),
        prioridad=prioridad,
        fecha_programada=fecha_programada,
        kilometraje_programado=kilometraje_programado,
        costo=costo,
        estado="pendiente",
    )
    db.add(maintenance)
    db.commit()
    db.refresh(maintenance)
    return maintenance


def complete_maintenance(db: Session, maintenance_id: int, kilometraje: int | None = None) -> None:
    maintenance = db.get(Mantenimiento, maintenance_id)
    if not maintenance:
        return
    maintenance.estado = "completado"
    maintenance.fecha_realizada = date.today()
    maintenance.kilometraje_realizado = kilometraje
    if kilometraje is not None and maintenance.vehiculo and kilometraje > maintenance.vehiculo.kilometraje:
        maintenance.vehiculo.kilometraje = kilometraje
    db.commit()


def dashboard_counts(db: Session) -> dict[str, int]:
    active_loans = db.scalar(select(func.count(Prestamo.id_prestamo)).where(Prestamo.estado == "activo")) or 0
    available = db.scalar(
        select(func.count(Vehiculo.id_vehiculo)).where(
            Vehiculo.activo.is_(True),
            Vehiculo.estado_disponibilidad == "disponible",
        )
    ) or 0
    maintenance = db.scalar(
        select(func.count(Mantenimiento.id_mantenimiento)).where(Mantenimiento.estado.in_(["pendiente", "programado"]))
    ) or 0
    critical = unresolved_critical_inspection_count(db)
    return {
        "prestamos_activos": active_loans,
        "vehiculos_disponibles": available,
        "mantenimientos_pendientes": maintenance,
        "danos_criticos": critical,
    }


def list_alerts(db: Session) -> list[Alert]:
    today = date.today()
    soon = today + timedelta(days=7)
    alerts: list[Alert] = []

    loans = db.scalars(
        select(Prestamo)
        .options(joinedload(Prestamo.vehiculo), joinedload(Prestamo.prestatario))
        .where(Prestamo.estado == "activo", Prestamo.fecha_regreso_esperada < today)
        .order_by(Prestamo.fecha_regreso_esperada)
    ).all()
    for loan in loans:
        alerts.append(
            Alert(
                kind="prestamo",
                severity="alta",
                title=f"Prestamo vencido: {loan.vehiculo.placa}",
                detail=f"{loan.prestatario.nombre_completo} debia devolver el vehiculo el {loan.fecha_regreso_esperada}.",
                target_url="/prestamos",
            )
        )

    maintenances = db.scalars(
        select(Mantenimiento)
        .options(joinedload(Mantenimiento.vehiculo))
        .where(
            Mantenimiento.estado.in_(["pendiente", "programado"]),
            Mantenimiento.fecha_programada.is_not(None),
            Mantenimiento.fecha_programada <= soon,
        )
        .order_by(Mantenimiento.fecha_programada)
    ).all()
    for maintenance in maintenances:
        severity = "alta" if maintenance.fecha_programada and maintenance.fecha_programada < today else "media"
        alerts.append(
            Alert(
                kind="mantenimiento",
                severity=severity,
                title=f"{maintenance.tipo}: {maintenance.vehiculo.placa}",
                detail=f"Programado para {maintenance.fecha_programada}.",
                target_url="/mantenimiento",
            )
        )

    km_maintenances = db.scalars(
        select(Mantenimiento)
        .options(joinedload(Mantenimiento.vehiculo))
        .where(
            Mantenimiento.estado.in_(["pendiente", "programado"]),
            Mantenimiento.kilometraje_programado.is_not(None),
        )
    ).all()
    for maintenance in km_maintenances:
        if maintenance.kilometraje_programado and maintenance.vehiculo.kilometraje >= maintenance.kilometraje_programado:
            alerts.append(
                Alert(
                    kind="mantenimiento",
                    severity="alta",
                    title=f"Kilometraje alcanzado: {maintenance.vehiculo.placa}",
                    detail=f"{maintenance.vehiculo.kilometraje} km de {maintenance.kilometraje_programado} km programados.",
                    target_url="/mantenimiento",
                )
            )

    critical_inspections = db.scalars(
        select(Inspeccion)
        .options(joinedload(Inspeccion.prestamo).joinedload(Prestamo.vehiculo))
        .where(Inspeccion.dano_critico.is_(True))
        .order_by(Inspeccion.fecha_inspeccion.desc())
        .limit(5)
    ).all()
    for inspection in critical_inspections:
        if critical_inspection_resolved(db, inspection.id_inspeccion):
            continue
        alerts.append(
            Alert(
                kind="inspeccion",
                severity="alta",
                title=f"Dano critico reportado: {inspection.prestamo.vehiculo.placa}",
                detail=inspection.observacion_dano or "Inspeccion marcada como critica.",
                target_url=f"/prestamos/{inspection.prestamo.id_prestamo}",
            )
        )

    return alerts[:12]


def unresolved_critical_inspection_count(db: Session) -> int:
    inspections = db.scalars(select(Inspeccion).where(Inspeccion.dano_critico.is_(True))).all()
    return sum(
        1
        for inspection in inspections
        if not critical_inspection_resolved(db, inspection.id_inspeccion)
    )


def critical_inspection_resolved(db: Session, inspection_id: int) -> bool:
    completed = db.scalar(
        select(func.count(Mantenimiento.id_mantenimiento)).where(
            Mantenimiento.id_inspeccion_origen == inspection_id,
            Mantenimiento.estado == "completado",
        )
    )
    return bool(completed)


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


def _parse_optional_date(value: str | None) -> date | None:
    return _parse_date(value) if value else None


def _parse_datetime(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return datetime.combine(_parse_date(value), datetime.min.time())


def _normalize_vehicle_status(value: str) -> str:
    normalized = (value or "").strip().lower()
    if normalized in {"disponible", "available"}:
        return "disponible"
    if normalized in {"mantenimiento", "maintenance"}:
        return "mantenimiento"
    if normalized in {"en_prestamo", "prestado", "in use", "no disponible"}:
        return "en_prestamo"
    return "disponible"


def _normalize_inspection_type(value: str) -> str:
    normalized = (value or "").strip().lower()
    if normalized in {"salida", "entrega"}:
        return normalized
    return "salida"


def _normalize_maintenance_status(value: str) -> str:
    normalized = (value or "").strip().lower()
    if normalized in {"completado", "completed"}:
        return "completado"
    if normalized in {"programado", "scheduled"}:
        return "programado"
    if normalized in {"cancelado", "cancelled"}:
        return "cancelado"
    return "pendiente"


def _safe_image_suffix(content_type: str) -> str:
    return {
        "image/jpeg": ".jpg",
        "image/png": ".png",
        "image/webp": ".webp",
    }[content_type]


def _utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)
