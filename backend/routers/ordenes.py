"""
routers/ordenes.py — Endpoints REST para Orden_de_Servicio.
Historias: H-1 (registrar orden), H-2 (actualizar estado/costo), H-4 (filtrar por estado).
Contratos de API (design.md):
  POST  /api/ordenes              -> 201 OrdenRespuesta  | 422
  GET   /api/ordenes[?estado=...] -> 200 list[OrdenRespuesta]
  PATCH /api/ordenes/{codigo}     -> 200 OrdenRespuesta  | 404 | 422
Requisitos: 1.1–1.6, 2.1–2.6, 4.1–4.5.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
import sqlite3

from database import get_connection
from models.orden import EstadoReparacion, OrdenActualizar, OrdenCrear, OrdenRespuesta
from services import orden_service

# Prefijo /api/ordenes; las etiquetas aparecen en /docs
router = APIRouter(prefix="/api/ordenes", tags=["ordenes"])


# ---------------------------------------------------------------------------
# Dependencia: conexion SQLite por peticion
# ---------------------------------------------------------------------------

def _conn():
    """
    Abre una conexion SQLite para la duracion de la peticion y la cierra al terminar.
    Patron Depends de FastAPI; garantiza que la conexion se libere aunque haya excepcion.
    """
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# H-1: POST /api/ordenes — Registrar nueva orden
# ---------------------------------------------------------------------------

@router.post("", status_code=201, response_model=OrdenRespuesta)
def crear_orden(
    datos: OrdenCrear,
    conn: sqlite3.Connection = Depends(_conn),
):
    """
    Crea una nueva Orden_de_Servicio.
    Asigna codigo ORD-AAAA-NNN y estado inicial 'En Diagnostico'.
    Devuelve 422 automaticamente si los datos no superan la validacion Pydantic.
    Historia: H-1 / Req 1.1–1.6
    """
    return orden_service.crear_orden(datos, conn)


# ---------------------------------------------------------------------------
# H-4: GET /api/ordenes — Listar y filtrar ordenes
# ---------------------------------------------------------------------------

@router.get("", response_model=list[OrdenRespuesta])
def listar_ordenes(
    estado: Optional[str] = None,
    conn: sqlite3.Connection = Depends(_conn),
):
    """
    Devuelve todas las ordenes, o solo las que coinciden con el estado dado.
    Parametro: ?estado=En+Diagnostico | En+Reparacion | Listo+para+Entrega | Entregado
    Devuelve 422 si el valor de estado no pertenece al enum (validacion explicita).
    Historia: H-4 / Req 4.1–4.5
    """
    # Validar el parametro estado contra el enum antes de consultar la BD
    if estado is not None:
        valores_validos = {e.value for e in EstadoReparacion}
        if estado not in valores_validos:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"Estado '{estado}' no valido. "
                    f"Valores permitidos: {sorted(valores_validos)}"
                ),
            )
    return orden_service.listar_ordenes(conn, estado)


# ---------------------------------------------------------------------------
# H-2: PATCH /api/ordenes/{codigo} — Actualizar estado y/o costo
# ---------------------------------------------------------------------------

@router.patch("/{codigo}", response_model=OrdenRespuesta)
def actualizar_orden(
    codigo: str,
    datos: OrdenActualizar,
    conn: sqlite3.Connection = Depends(_conn),
):
    """
    Actualiza el estado y/o el costo de la orden identificada por codigo_orden.
    - 404 si el codigo no existe.
    - 422 si el nuevo estado no pertenece al enum o el costo es negativo.
    - 422 si la orden ya esta en estado terminal 'Entregado'.
    Historia: H-2 / Req 2.1–2.6
    """
    return orden_service.actualizar_orden(codigo, datos, conn)
