"""
utils/codigo_orden.py — Generador del Codigo_de_Orden correlativo.
Historia: H-1 (Recepcionista registra orden → sistema asigna codigo unico)
Requisito: Req 1.2 — formato ORD-AAAA-NNN, correlativo unico persistido en SQLite.
Propiedad de correccion: P1 (formato invariante), P2 (unicidad).
"""

import sqlite3
from datetime import datetime


def generar_codigo(anio: int, correlativo: int) -> str:
    """
    Construye el Codigo_de_Orden con formato ORD-AAAA-NNN.
    - anio       : entero de 4 digitos (ej. 2026)
    - correlativo: entero >= 1; se formatea con ceros a la izquierda hasta 3 digitos.
                   Si supera 999, el formato se extiende naturalmente (ORD-2026-1000).

    >>> generar_codigo(2026, 1)
    'ORD-2026-001'
    >>> generar_codigo(2026, 999)
    'ORD-2026-999'
    >>> generar_codigo(2026, 1000)
    'ORD-2026-1000'
    """
    return f"ORD-{anio:04d}-{correlativo:03d}"


def siguiente_correlativo(conn: sqlite3.Connection) -> int:
    """
    Consulta el maximo id existente en la tabla ordenes y retorna el siguiente entero.
    El id (AUTOINCREMENT) es la fuente de verdad del correlativo:
    persiste en SQLite, sobrevive reinicios del proceso.

    Devuelve 1 si la tabla esta vacia.
    """
    cur = conn.execute("SELECT MAX(id) FROM ordenes")
    fila = cur.fetchone()
    maximo = fila[0] if fila and fila[0] is not None else 0
    return maximo + 1


def codigo_para_nueva_orden(conn: sqlite3.Connection) -> str:
    """
    Combina siguiente_correlativo() y generar_codigo() para producir
    el Codigo_de_Orden listo para insertar.
    Usa el anio actual del sistema.
    """
    anio = datetime.now().year
    correlativo = siguiente_correlativo(conn)
    return generar_codigo(anio, correlativo)
