from __future__ import annotations

from datetime import date, timedelta

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Inspeccion
from app.services import (
    DateRangeError,
    DuplicateVehicleError,
    close_loan,
    complete_maintenance,
    create_borrower,
    create_loan,
    create_maintenance,
    create_upload_session,
    create_vehicle,
    find_valid_upload_session,
    list_alerts,
)


@pytest.fixture()
def db():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    with Session() as session:
        yield session


def test_loan_changes_vehicle_availability(db):
    vehicle = create_vehicle(db, "geo-001", "Toyota", "Hilux", 2022, 42000)
    borrower = create_borrower(db, 1001, "Persona de prueba", "6620000000")

    loan = create_loan(
        db,
        vehicle.id_vehiculo,
        borrower.id_prestatario,
        date.today(),
        date.today() + timedelta(days=2),
    )

    assert loan.estado == "activo"
    assert vehicle.estado_disponibilidad == "en_prestamo"

    close_loan(db, loan.id_prestamo, kilometraje=42500)

    assert loan.estado == "devuelto"
    assert loan.fecha_devolucion_real == date.today()
    assert vehicle.estado_disponibilidad == "disponible"
    assert vehicle.kilometraje == 42500


def test_unavailable_vehicle_cannot_be_loaned_twice(db):
    vehicle = create_vehicle(db, "geo-002", "Nissan", "Frontier", 2021, 21000)
    borrower = create_borrower(db, 1002, "Otra persona", "6621111111")
    create_loan(db, vehicle.id_vehiculo, borrower.id_prestatario, date.today(), date.today())

    with pytest.raises(ValueError):
        create_loan(db, vehicle.id_vehiculo, borrower.id_prestatario, date.today(), date.today())


def test_vehicle_plate_must_be_unique(db):
    create_vehicle(db, "geo-010", "Toyota", "Hilux", 2022, 42000)

    with pytest.raises(DuplicateVehicleError):
        create_vehicle(db, " GEO-010 ", "Toyota", "Hilux", 2022, 42000)


def test_loan_return_date_cannot_be_before_start(db):
    vehicle = create_vehicle(db, "geo-011", "Toyota", "Hilux", 2022, 42000)
    borrower = create_borrower(db, 1011, "Persona de prueba", "6620000000")

    with pytest.raises(DateRangeError):
        create_loan(
            db,
            vehicle.id_vehiculo,
            borrower.id_prestatario,
            date.today(),
            date.today() - timedelta(days=1),
        )


def test_maintenance_due_generates_alert(db):
    vehicle = create_vehicle(db, "geo-003", "Ford", "Ranger", 2020, 30000)
    create_maintenance(
        db,
        vehicle.id_vehiculo,
        "aceite",
        "Cambio preventivo",
        "alta",
        date.today() - timedelta(days=1),
        None,
        1200,
    )

    alerts = list_alerts(db)

    assert any(alert.kind == "mantenimiento" and alert.severity == "alta" for alert in alerts)


def test_critical_inspection_alert_resolves_when_related_maintenance_is_completed(db):
    vehicle = create_vehicle(db, "geo-012", "Ford", "Ranger", 2020, 30000)
    borrower = create_borrower(db, 1012, "Responsable de campo", "6623333333")
    loan = create_loan(db, vehicle.id_vehiculo, borrower.id_prestatario, date.today(), date.today())
    inspection = Inspeccion(
        id_prestamo=loan.id_prestamo,
        tipo_inspeccion="entrega",
        estado_llantas="danada",
        observacion_dano="Llanta danada",
        dano_critico=True,
    )
    db.add(inspection)
    db.commit()
    db.refresh(inspection)

    assert any(alert.kind == "inspeccion" for alert in list_alerts(db))

    maintenance = create_maintenance(
        db,
        vehicle.id_vehiculo,
        "llantas",
        "Cambio de llanta por dano critico",
        "alta",
        date.today(),
        None,
        1500,
        inspection_id=inspection.id_inspeccion,
    )
    complete_maintenance(db, maintenance.id_mantenimiento, kilometraje=vehicle.kilometraje)

    assert not any(alert.kind == "inspeccion" for alert in list_alerts(db))


def test_upload_session_token_lookup(db):
    vehicle = create_vehicle(db, "geo-004", "Chevrolet", "Colorado", 2023, 15000)
    borrower = create_borrower(db, 1004, "Responsable de campo", "6622222222")
    loan = create_loan(db, vehicle.id_vehiculo, borrower.id_prestatario, date.today(), date.today())

    session, raw_token = create_upload_session(db, "salida", loan_id=loan.id_prestamo)

    found = find_valid_upload_session(db, raw_token)

    assert found is not None
    assert found.id_sesion == session.id_sesion
    assert found.prestamo.vehiculo.placa == "GEO-004"
