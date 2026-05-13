from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Vehiculo
from app.services import dashboard_counts, list_alerts


router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/vehiculos")
def api_vehicles(db: Session = Depends(get_db)):
    rows = db.scalars(select(Vehiculo).order_by(Vehiculo.placa)).all()
    return [
        {
            "id_vehiculo": row.id_vehiculo,
            "placa": row.placa,
            "marca": row.marca,
            "modelo": row.modelo,
            "anio": row.anio,
            "kilometraje": row.kilometraje,
            "estado": row.estado_disponibilidad,
            "activo": row.activo,
        }
        for row in rows
    ]


@router.get("/alertas")
def api_alerts(db: Session = Depends(get_db)):
    return [alert.__dict__ for alert in list_alerts(db)]


@router.get("/dashboard")
def api_dashboard(db: Session = Depends(get_db)):
    return dashboard_counts(db)

