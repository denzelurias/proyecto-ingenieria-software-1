from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class TimestampMixin:
    creado_en: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime,
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )


class Usuario(TimestampMixin, Base):
    __tablename__ = "usuarios"

    id_usuario: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre_completo: Mapped[str] = mapped_column(String(160), nullable=False)
    correo: Mapped[str] = mapped_column(String(160), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Vehiculo(TimestampMixin, Base):
    __tablename__ = "vehiculos"

    id_vehiculo: Mapped[int] = mapped_column(Integer, primary_key=True)
    placa: Mapped[str] = mapped_column(String(24), unique=True, nullable=False, index=True)
    marca: Mapped[str] = mapped_column(String(80), nullable=False)
    modelo: Mapped[str] = mapped_column(String(120), nullable=False)
    anio: Mapped[int] = mapped_column(Integer, nullable=False)
    kilometraje: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estado_disponibilidad: Mapped[str] = mapped_column(String(32), default="disponible", nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    fecha_baja: Mapped[date | None] = mapped_column(Date)
    motivo_baja: Mapped[str | None] = mapped_column(Text)

    prestamos: Mapped[list[Prestamo]] = relationship(back_populates="vehiculo")
    mantenimientos: Mapped[list[Mantenimiento]] = relationship(back_populates="vehiculo")


class Prestatario(TimestampMixin, Base):
    __tablename__ = "prestatarios"

    id_prestatario: Mapped[int] = mapped_column(Integer, primary_key=True)
    num_empleado: Mapped[int] = mapped_column(Integer, unique=True, nullable=False, index=True)
    nombre_completo: Mapped[str] = mapped_column(String(160), nullable=False)
    telefono: Mapped[str] = mapped_column(String(30), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    prestamos: Mapped[list[Prestamo]] = relationship(back_populates="prestatario")


class Prestamo(TimestampMixin, Base):
    __tablename__ = "prestamos"

    id_prestamo: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_vehiculo: Mapped[int] = mapped_column(ForeignKey("vehiculos.id_vehiculo"), nullable=False)
    id_prestatario: Mapped[int] = mapped_column(ForeignKey("prestatarios.id_prestatario"), nullable=False)
    fecha_salida: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_regreso_esperada: Mapped[date] = mapped_column(Date, nullable=False)
    fecha_devolucion_real: Mapped[date | None] = mapped_column(Date)
    estado: Mapped[str] = mapped_column(String(32), default="activo", nullable=False)
    proposito: Mapped[str | None] = mapped_column(String(180))
    destino: Mapped[str | None] = mapped_column(String(180))

    vehiculo: Mapped[Vehiculo] = relationship(back_populates="prestamos")
    prestatario: Mapped[Prestatario] = relationship(back_populates="prestamos")
    inspecciones: Mapped[list[Inspeccion]] = relationship(back_populates="prestamo")
    sesiones_carga: Mapped[list[SesionCarga]] = relationship(back_populates="prestamo")


class Inspeccion(TimestampMixin, Base):
    __tablename__ = "inspecciones"

    id_inspeccion: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_prestamo: Mapped[int] = mapped_column(ForeignKey("prestamos.id_prestamo"), nullable=False)
    tipo_inspeccion: Mapped[str] = mapped_column(String(24), nullable=False)
    fecha_inspeccion: Mapped[datetime] = mapped_column(DateTime, default=utcnow, nullable=False)
    kilometraje: Mapped[int | None] = mapped_column(Integer)
    nivel_combustible: Mapped[int | None] = mapped_column(Integer)
    estado_llantas: Mapped[str] = mapped_column(String(80), default="sin_evaluar", nullable=False)
    observacion_dano: Mapped[str | None] = mapped_column(Text)
    dano_critico: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    prestamo: Mapped[Prestamo] = relationship(back_populates="inspecciones")
    fotos: Mapped[list[FotoInspeccion]] = relationship(back_populates="inspeccion")
    mantenimientos: Mapped[list[Mantenimiento]] = relationship(back_populates="inspeccion_origen")


class FotoInspeccion(TimestampMixin, Base):
    __tablename__ = "fotos_inspeccion"

    id_foto: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_inspeccion: Mapped[int | None] = mapped_column(ForeignKey("inspecciones.id_inspeccion"))
    id_mantenimiento: Mapped[int | None] = mapped_column(ForeignKey("mantenimientos.id_mantenimiento"))
    nombre_original: Mapped[str] = mapped_column(String(255), nullable=False)
    nombre_guardado: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    ruta_relativa: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(80), nullable=False)
    tamano_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    observacion: Mapped[str | None] = mapped_column(Text)

    inspeccion: Mapped[Inspeccion | None] = relationship(back_populates="fotos")
    mantenimiento: Mapped[Mantenimiento | None] = relationship(back_populates="fotos")


class Mantenimiento(TimestampMixin, Base):
    __tablename__ = "mantenimientos"

    id_mantenimiento: Mapped[int] = mapped_column(Integer, primary_key=True)
    id_vehiculo: Mapped[int] = mapped_column(ForeignKey("vehiculos.id_vehiculo"), nullable=False)
    id_inspeccion_origen: Mapped[int | None] = mapped_column(ForeignKey("inspecciones.id_inspeccion"))
    tipo: Mapped[str] = mapped_column(String(60), nullable=False)
    descripcion: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(String(32), default="pendiente", nullable=False)
    prioridad: Mapped[str] = mapped_column(String(24), default="media", nullable=False)
    fecha_programada: Mapped[date | None] = mapped_column(Date)
    kilometraje_programado: Mapped[int | None] = mapped_column(Integer)
    fecha_realizada: Mapped[date | None] = mapped_column(Date)
    kilometraje_realizado: Mapped[int | None] = mapped_column(Integer)
    costo: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    observaciones: Mapped[str | None] = mapped_column(Text)

    vehiculo: Mapped[Vehiculo] = relationship(back_populates="mantenimientos")
    fotos: Mapped[list[FotoInspeccion]] = relationship(back_populates="mantenimiento")
    inspeccion_origen: Mapped[Inspeccion | None] = relationship(back_populates="mantenimientos")


class SesionCarga(TimestampMixin, Base):
    __tablename__ = "sesiones_carga"

    id_sesion: Mapped[int] = mapped_column(Integer, primary_key=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    id_prestamo: Mapped[int | None] = mapped_column(ForeignKey("prestamos.id_prestamo"))
    id_mantenimiento: Mapped[int | None] = mapped_column(ForeignKey("mantenimientos.id_mantenimiento"))
    tipo_evidencia: Mapped[str] = mapped_column(String(32), nullable=False)
    expira_en: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    usos_maximos: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    usos: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    activa: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    prestamo: Mapped[Prestamo | None] = relationship(back_populates="sesiones_carga")
