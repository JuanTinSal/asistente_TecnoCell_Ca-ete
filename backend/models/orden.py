"""
models/orden.py — Modelos Pydantic para Orden_de_Servicio
Fuente de verdad: design.md, seccion Data Models (OrdenCrear, OrdenActualizar, OrdenRespuesta)
y requirements.md (Req 1.5, 1.6, 2.2, 2.3, 2.4, 2.5).

Reglas:
  - Nombres de campo en snake_case sin tildes (compatibilidad Python).
  - Valores del enum con tildes exactos segun la especificacion.
  - Sin campos, tipos ni validaciones que no esten en design.md.
"""

from __future__ import annotations

import re
from decimal import Decimal
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, field_validator, Field


# ---------------------------------------------------------------------------
# Enum de estados validos (design.md — Valores enumerados de Estado_de_Reparacion)
# Los valores literales con tilde deben coincidir exactamente con la especificacion.
# ---------------------------------------------------------------------------

class EstadoReparacion(str, Enum):
    """Estados validos de una Orden_de_Servicio (design.md)."""
    en_diagnostico      = "En Diagnóstico"       # Estado inicial
    en_reparacion       = "En Reparación"         # Tecnico en proceso
    listo_para_entrega  = "Listo para Entrega"    # Reparacion completa
    entregado           = "Entregado"             # Estado terminal


# ---------------------------------------------------------------------------
# Modelo de entrada: creacion de una nueva orden (POST /api/ordenes)
# Campos y validaciones: design.md — OrdenCrear; Req 1.5, 1.6
# ---------------------------------------------------------------------------

class OrdenCrear(BaseModel):
    """
    Datos requeridos para registrar una nueva Orden_de_Servicio.
    Todos los campos son obligatorios y no pueden estar vacios (Req 1.5).
    """

    dni: str = Field(..., description="DNI del cliente: exactamente 8 digitos numericos (Req 1.6)")
    nombre: str = Field(..., min_length=1, description="Nombre completo del cliente")
    telefono: str = Field(..., description="Telefono: 9 digitos numericos comenzando en 9 (Req 1.7)")
    tipo_equipo: str = Field(..., min_length=1, description="Tipo de equipo: celular, tablet, laptop, etc.")
    marca: str = Field(..., min_length=1, description="Marca del equipo")
    modelo: str = Field(..., min_length=1, description="Modelo del equipo")
    falla: str = Field(..., min_length=1, description="Descripcion de la falla reportada por el cliente")

    @field_validator("dni")
    @classmethod
    def validar_dni(cls, v: str) -> str:
        """DNI debe ser exactamente 8 digitos numericos (Req 1.6)."""
        v = v.strip()
        if not re.fullmatch(r"\d{8}", v):
            raise ValueError("El DNI debe ser una cadena numerica de exactamente 8 digitos.")
        return v

    @field_validator("telefono")
    @classmethod
    def validar_telefono(cls, v: str) -> str:
        """Telefono: 9 digitos numericos, debe comenzar en 9 (Req 1.7)."""
        v = v.strip()
        if not re.fullmatch(r"9\d{8}", v):
            raise ValueError(
                "El telefono debe ser una cadena de 9 digitos numericos comenzando en 9."
            )
        return v

    @field_validator("nombre", "tipo_equipo", "marca", "modelo", "falla")
    @classmethod
    def validar_no_vacio(cls, v: str) -> str:
        """Los campos de texto no pueden ser cadenas vacias ni solo espacios (Req 1.5)."""
        if not v or not v.strip():
            raise ValueError("Este campo no puede estar vacio ni contener solo espacios.")
        return v.strip()


# ---------------------------------------------------------------------------
# Modelo de actualizacion de una orden existente (PATCH /api/ordenes/{codigo})
# Campos y validaciones: design.md — OrdenActualizar; Req 2.2, 2.3, 2.4, 2.5
# ---------------------------------------------------------------------------

class OrdenActualizar(BaseModel):
    """
    Datos opcionales para actualizar el estado y/o costo de una Orden_de_Servicio.
    Al menos uno de los campos debe enviarse para que la actualizacion sea valida.
    """

    estado: Optional[EstadoReparacion] = Field(
        default=None,
        description="Nuevo estado de la reparacion (Req 2.2)"
    )
    costo_reparacion: Optional[Decimal] = Field(
        default=None,
        ge=Decimal("0.00"),
        decimal_places=2,
        description="Costo en soles, >= 0.00, 2 decimales (Req 2.3, 2.4)"
    )

    @field_validator("costo_reparacion")
    @classmethod
    def validar_costo(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        """El costo no puede ser negativo (Req 2.4)."""
        if v is not None and v < Decimal("0.00"):
            raise ValueError("El costo de reparacion no puede ser negativo.")
        return v


# ---------------------------------------------------------------------------
# Modelo de respuesta (salida de la API)
# Campos: design.md — OrdenRespuesta
# ---------------------------------------------------------------------------

class OrdenRespuesta(BaseModel):
    """
    Representacion completa de una Orden_de_Servicio devuelta por la API.
    Todos los campos de la tabla ordenes (design.md — Tabla ordenes SQLite).
    """

    codigo_orden: str
    dni: str
    nombre: str
    telefono: str
    tipo_equipo: str
    marca: str
    modelo: str
    falla: str
    estado: str
    costo_reparacion: Optional[Decimal] = None
    fecha_recepcion: datetime
    fecha_actualizacion: datetime
    fecha_entrega: Optional[datetime] = None

    model_config = {"from_attributes": True}
