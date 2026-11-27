"""
services/orden_service.py — Logica de negocio para Orden_de_Servicio.
Historias: H-1 (crear orden), H-2 (actualizar estado/costo), H-4 (filtrar por estado).
Requisitos: 1.1, 1.2, 1.3, 1.4, 2.1, 2.3, 2.6, 4.1.
Propiedades de correccion: P7 (filtrado exacto), P8 (fecha_entrega en estado terminal).

Nota: todas las consultas SQL usan parametros posicionales (?) para prevenir
inyeccion SQL. No se usa ORM externo (tech.md: sqlite3 stdlib).
"""

import sqlite3
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException

from models.orden import EstadoReparacion, OrdenActualizar, OrdenCrear, OrdenRespuesta
from utils.codigo_orden import codigo_para_nueva_orden


# ---------------------------------------------------------------------------
# Funcion interna: convierte sqlite3.Row a OrdenRespuesta
# ---------------------------------------------------------------------------

def _fila_a_respuesta(fila: sqlite3.Row) -> OrdenRespuesta:
    """Mapea una fila de la tabla ordenes al modelo de respuesta Pydantic."""
    d = dict(fila)
    return OrdenRespuesta(
        codigo_orden      = d["codigo_orden"],
        dni               = d["dni"],
        nombre            = d["nombre"],
        telefono          = d["telefono"],
        tipo_equipo       = d["tipo_equipo"],
        marca             = d["marca"],
        modelo            = d["modelo"],
        falla             = d["falla"],
        estado            = d["estado"],
        costo_reparacion  = d["costo_reparacion"],
        fecha_recepcion   = d["fecha_recepcion"],
        fecha_actualizacion = d["fecha_actualizacion"],
        fecha_entrega     = d["fecha_entrega"],
    )


# ---------------------------------------------------------------------------
# H-1: Crear nueva orden de servicio
# ---------------------------------------------------------------------------

def crear_orden(datos: OrdenCrear, conn: sqlite3.Connection) -> OrdenRespuesta:
    """
    Inserta una nueva Orden_de_Servicio en SQLite.
    - Genera el Codigo_de_Orden correlativo (Req 1.2).
    - Asigna estado inicial "En Diagnostico" (Req 1.3).
    - Registra fecha_recepcion y fecha_actualizacion en UTC ISO 8601 (Req 1.1, Req 2.1).
    """
    ahora = datetime.now(timezone.utc).isoformat()
    codigo = codigo_para_nueva_orden(conn)
    estado_inicial = EstadoReparacion.en_diagnostico.value  # "En Diagnostico"

    conn.execute(
        """
        INSERT INTO ordenes
            (codigo_orden, dni, nombre, telefono, tipo_equipo,
             marca, modelo, falla, estado, fecha_recepcion, fecha_actualizacion)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            codigo,
            datos.dni,
            datos.nombre,
            datos.telefono,
            datos.tipo_equipo,
            datos.marca,
            datos.modelo,
            datos.falla,
            estado_inicial,
            ahora,
            ahora,
        ),
    )
    conn.commit()

    fila = conn.execute(
        "SELECT * FROM ordenes WHERE codigo_orden = ?", (codigo,)
    ).fetchone()
    return _fila_a_respuesta(fila)


# ---------------------------------------------------------------------------
# H-4: Listar ordenes (con filtro opcional por estado)
# ---------------------------------------------------------------------------

def listar_ordenes(
    conn: sqlite3.Connection,
    estado: Optional[str] = None,
) -> list[OrdenRespuesta]:
    """
    Devuelve todas las ordenes o solo las que coinciden con el estado dado.
    Propiedad P7: el resultado contiene EXACTAMENTE las ordenes con ese estado.
    El parametro estado usa ? para evitar inyeccion SQL (tech.md).
    """
    if estado is None:
        filas = conn.execute(
            "SELECT * FROM ordenes ORDER BY fecha_recepcion DESC"
        ).fetchall()
    else:
        filas = conn.execute(
            "SELECT * FROM ordenes WHERE estado = ? ORDER BY fecha_recepcion DESC",
            (estado,),
        ).fetchall()
    return [_fila_a_respuesta(f) for f in filas]


# ---------------------------------------------------------------------------
# H-2: Actualizar estado y/o costo de una orden existente
# ---------------------------------------------------------------------------

def actualizar_orden(
    codigo: str,
    datos: OrdenActualizar,
    conn: sqlite3.Connection,
) -> OrdenRespuesta:
    """
    Actualiza el estado y/o costo_reparacion de la orden indicada por codigo_orden.
    - Req 2.1: registra fecha_actualizacion con timestamp ISO 8601.
    - Req 2.6 / P8: si el nuevo estado es "Entregado", fija fecha_entrega.
    - Devuelve 404 si el codigo_orden no existe en la BD (design.md Error Handling).
    - Rechaza actualizaciones sobre ordenes ya en estado "Entregado" (estado terminal).
    """
    # Verificar existencia (parametro ? para seguridad)
    fila_actual = conn.execute(
        "SELECT * FROM ordenes WHERE codigo_orden = ?", (codigo,)
    ).fetchone()
    if fila_actual is None:
        raise HTTPException(
            status_code=404,
            detail=f"Orden '{codigo}' no encontrada.",
        )

    # Bloquear modificaciones sobre estado terminal
    if fila_actual["estado"] == EstadoReparacion.entregado.value:
        raise HTTPException(
            status_code=422,
            detail="La orden ya fue entregada y no admite mas cambios de estado.",
        )

    ahora = datetime.now(timezone.utc).isoformat()
    nuevo_estado = datos.estado.value if datos.estado is not None else fila_actual["estado"]
    nuevo_costo  = float(datos.costo_reparacion) if datos.costo_reparacion is not None else fila_actual["costo_reparacion"]

    # Propiedad P8: fecha_entrega solo se fija al pasar a "Entregado"
    if nuevo_estado == EstadoReparacion.entregado.value:
        fecha_entrega = ahora
    else:
        fecha_entrega = fila_actual["fecha_entrega"]

    conn.execute(
        """
        UPDATE ordenes
           SET estado = ?,
               costo_reparacion = ?,
               fecha_actualizacion = ?,
               fecha_entrega = ?
         WHERE codigo_orden = ?
        """,
        (nuevo_estado, nuevo_costo, ahora, fecha_entrega, codigo),
    )
    conn.commit()

    fila = conn.execute(
        "SELECT * FROM ordenes WHERE codigo_orden = ?", (codigo,)
    ).fetchone()
    return _fila_a_respuesta(fila)
