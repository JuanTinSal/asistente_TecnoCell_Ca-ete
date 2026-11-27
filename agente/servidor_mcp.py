"""Servidor MCP de consultas de solo lectura para TecnoCell Cañete."""

import json
import logging
import os
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

mcp = FastMCP("TecnoCell Cañete")
logger = logging.getLogger(__name__)


def conectar_bd():
    """Abre una conexión MySQL usando la configuración local del agente."""
    variables_requeridas = ("DB_HOST", "DB_USER", "DB_NAME")
    if any(not os.getenv(nombre) for nombre in variables_requeridas):
        raise RuntimeError("Falta configuración para conectar con la base de datos.")
    if "DB_PASSWORD" not in os.environ:
        raise RuntimeError("Falta configuración para conectar con la base de datos.")

    return mysql.connector.connect(
        host=os.environ["DB_HOST"],
        port=int(os.getenv("DB_PORT", "3306")),
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        connection_timeout=10,
    )


def consultar_una_fila(consulta: str, parametros: tuple = ()):
    conexion = None
    cursor = None
    try:
        conexion = conectar_bd()
        cursor = conexion.cursor()
        cursor.execute(consulta, parametros)
        return cursor.fetchone()
    finally:
        if cursor is not None:
            try:
                cursor.close()
            except mysql.connector.Error:
                logger.warning("No se pudo cerrar el cursor de la consulta MCP.")
        if conexion is not None:
            try:
                conexion.close()
            except mysql.connector.Error:
                logger.warning("No se pudo cerrar la conexión MySQL de MCP.")


@mcp.tool()
def consultar_estado_reparacion(codigo_orden: str) -> str:
    """Úsala cuando se pregunte por el estado de una reparación identificada por su código de orden."""
    codigo_orden = codigo_orden.strip()
    if not codigo_orden:
        return json.dumps(
            {"error": "Debes proporcionar un código de orden."},
            ensure_ascii=False,
        )

    try:
        fila = consultar_una_fila(
            """
            SELECT estado
            FROM reparaciones
            WHERE codigo_orden = %s
            LIMIT 1
            """,
            (codigo_orden,),
        )
        if fila is None:
            return json.dumps(
                {"mensaje": "No se encontró una reparación con ese código."},
                ensure_ascii=False,
            )

        return json.dumps(
            {"codigo_orden": codigo_orden, "estado": fila[0]},
            ensure_ascii=False,
        )
    except (mysql.connector.Error, RuntimeError, ValueError):
        logger.error("Falló la consulta MCP del estado de reparación.")
        return json.dumps(
            {"error": "No se pudo consultar el estado de la reparación."},
            ensure_ascii=False,
        )


@mcp.tool()
def consultar_costo_reparacion(codigo_orden: str) -> str:
    """Consulta el costo estimado de una reparación identificada por su código de orden."""
    codigo_orden = codigo_orden.strip()
    if not codigo_orden:
        return json.dumps(
            {"error": "Debes proporcionar un código de orden."},
            ensure_ascii=False,
        )

    try:
        fila = consultar_una_fila(
            """
            SELECT costo_estimado
            FROM reparaciones
            WHERE codigo_orden = %s
            LIMIT 1
            """,
            (codigo_orden,),
        )
        if fila is None:
            return json.dumps(
                {"mensaje": "No se encontró una reparación con ese código."},
                ensure_ascii=False,
            )

        return json.dumps(
            {"codigo_orden": codigo_orden, "costo_estimado": str(fila[0])},
            ensure_ascii=False,
        )
    except (mysql.connector.Error, RuntimeError, ValueError):
        logger.error("Falló la consulta MCP del costo de reparación.")
        return json.dumps(
            {"error": "No se pudo consultar el costo de la reparación."},
            ensure_ascii=False,
        )


@mcp.tool()
def contar_equipos_registrados() -> str:
    """Devuelve la cantidad total de equipos registrados en la tabla equipos."""
    try:
        fila = consultar_una_fila(
            """
            SELECT COUNT(*) AS total
            FROM equipos
            LIMIT 1
            """
        )
        return json.dumps(
            {"total_equipos": int(fila[0])},
            ensure_ascii=False,
        )
    except (mysql.connector.Error, RuntimeError, ValueError):
        logger.error("Falló la consulta MCP del total de equipos.")
        return json.dumps(
            {"error": "No se pudo consultar el total de equipos."},
            ensure_ascii=False,
        )


@mcp.tool()
def contar_reparaciones_pendientes() -> str:
    """Cuenta reparaciones no entregadas, incluidas las listas para entrega."""
    try:
        fila = consultar_una_fila(
            """
            SELECT COUNT(*) AS total
            FROM reparaciones
            WHERE estado <> %s
            LIMIT 1
            """,
            ("Entregado",),
        )
        return json.dumps(
            {
                "total_reparaciones_pendientes": int(fila[0]),
                "criterio": "estado distinto de Entregado",
            },
            ensure_ascii=False,
        )
    except (mysql.connector.Error, RuntimeError, ValueError):
        logger.error("Falló la consulta MCP de reparaciones pendientes.")
        return json.dumps(
            {"error": "No se pudo consultar la cantidad de reparaciones pendientes."},
            ensure_ascii=False,
        )


if __name__ == "__main__":
    mcp.run()