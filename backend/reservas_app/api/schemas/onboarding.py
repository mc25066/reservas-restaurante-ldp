"""Esquemas Pydantic para el onboarding."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class OnboardingEstadoResponse(BaseModel):
    completado: bool
    mesas_count: int
    turnos_activos: int


class RestaurantResponse(BaseModel):
    id: int
    nombre: str
    direccion: str | None = None
    acepta_reservas_externas: bool = True
    max_reservas_por_dia: int
    capacidad_maxima_grupo: int
    onboarding_completado: bool


class RestaurantUpdateRequest(BaseModel):
    nombre: str | None = None
    direccion: str | None = None
    acepta_reservas_externas: bool | None = None
    max_reservas_por_dia: int | None = Field(default=None, ge=1)
    capacidad_maxima_grupo: int | None = Field(default=None, ge=1)


class MesaSchema(BaseModel):
    numero: int = Field(ge=1)
    capacidad: int = Field(ge=1)
    pos_x: float | None = None
    pos_y: float | None = None
    turnos_config: list[Literal["MANANA", "TARDE", "NOCHE"]] | None = None
    etiquetas: list[str] = Field(default_factory=list)


class MesasUpdateRequest(BaseModel):
    mesas: list[MesaSchema]


class TurnoSchema(BaseModel):
    turno: str
    activo: bool = True
    hora_inicio: str | None = None
    hora_fin: str | None = None


class TurnosUpdateRequest(BaseModel):
    turnos: list[TurnoSchema]


class MesaDeshabilitadaSchema(BaseModel):
    mesa_numero: int
    turnos: list[Literal["MANANA", "TARDE", "NOCHE"]] = Field(default_factory=list)


class CalendarDaySchema(BaseModel):
    fecha: date
    cerrado: bool = False
    nota: str | None = None
    mesas_deshabilitadas: list[MesaDeshabilitadaSchema] | None = None


class CalendarioUpdateRequest(BaseModel):
    dias: list[CalendarDaySchema]


class CompletarResponse(BaseModel):
    completado: bool
