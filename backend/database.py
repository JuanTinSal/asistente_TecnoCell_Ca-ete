"""
database.py — Conexion y ciclo de vida de la base de datos SQLite.
Fuente de verdad: design.md (Tabla ordenes, architecture), tasks.md tarea 2.2,
tech.md (sqlite3 stdlib, pathlib.Path, sin ORM externo).

Requisitos satisfechos: 1.1, 4.1
"""

import sqlite3
from pathlib import Path


# ---------------------------------------------------------------------------
# Rutas (tech.md regla 2: pathlib.Path, sin rutas absolutas hardcodeadas)
# ---------------------------------------------------------------------------

# Raiz del proyecto: dos niveles arriba de este archivo (backend/database.py)
_RAIZ = Path(__file__).resolve().parent.parent

# Ruta de la base de datos (excluida del repositorio via .gitignore)
_RUTA_DB = _RAIZ / "db" / "tecnocell.db"

# Script de migracion inicial
_RUTA_MIGRACION = _RAIZ / "db" / "migrations" / "001_create_ordenes.sql"


# ---------------------------------------------------------------------------
# Funciones publicas
# ---------------------------------------------------------------------------

def get_db_path() -> Path:
    """
    Devuelve la ruta absoluta al archivo de base de datos.
    Usa pathlib.Path relativo a la raiz del proyecto (tech.md regla 2).
    """
    return _RUTA_DB


def get_connection() -> sqlite3.Connection:
    """
    Abre y devuelve una conexion SQLite lista para usar.

    Configuracion:
      - row_factory = sqlite3.Row  ->  acceso a columnas por nombre (design.md)
      - check_same_thread = False  ->  compatible con FastAPI async (un hilo por request)
      - isolation_level = None     ->  autocommit; la aplicacion controla las transacciones

    Responsabilidad del llamador: cerrar la conexion al terminar (usar con 'with' o .close()).
    """
    _RUTA_DB.parent.mkdir(parents=True, exist_ok=True)  # crea db/ si no existe
    conn = sqlite3.connect(
        str(_RUTA_DB),
        check_same_thread=False,
    )
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")   # mejor concurrencia en laboratorio
    conn.execute("PRAGMA foreign_keys=ON")    # integridad referencial activada
    return conn


def init_db() -> None:
    """
    Ejecuta la migracion inicial si la tabla 'ordenes' no existe aun.
    Debe llamarse una sola vez al arrancar la aplicacion (backend/main.py evento startup).
    No modifica datos existentes: usa CREATE TABLE IF NOT EXISTS.

    Requisito: la tabla ordenes se crea automaticamente en la primera ejecucion (Req 1.1).
    """
    sql = _RUTA_MIGRACION.read_text(encoding="utf-8")
    with get_connection() as conn:
        conn.executescript(sql)
