"""
config.py — Carga de configuracion del sistema TecnoCell Canete
Fuente de verdad: design.md (seccion Data Models y Architecture) y tech.md (regla 1)

Reglas obligatorias (tech.md):
  - Toda credencial se carga desde .env; nunca hardcodeada.
  - Si una variable requerida falta al arrancar, el sistema se detiene
    con un mensaje descriptivo (Req 7 criterio 3 de requirements.md).
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Ruta raiz del proyecto (un nivel arriba de backend/)
RAIZ_PROYECTO = Path(__file__).resolve().parent.parent

# Cargar el archivo .env desde la raiz del proyecto
load_dotenv(dotenv_path=RAIZ_PROYECTO / ".env")


# ---------------------------------------------------------------------------
# Funcion auxiliar: fallo explicito si falta variable requerida
# ---------------------------------------------------------------------------

def _cargar_variable(nombre: str) -> str:
    """
    Lee una variable de entorno.
    Si no esta definida, detiene el arranque con mensaje descriptivo.
    Cumple: Req 7 criterio 3.
    """
    valor = os.getenv(nombre)
    if valor is None:
        raise RuntimeError(
            f"Variable de entorno requerida '{nombre}' no encontrada. "
            f"Copia .env.example como .env y define su valor antes de arrancar."
        )
    return valor


# ---------------------------------------------------------------------------
# Variables de entorno requeridas
# ---------------------------------------------------------------------------

# Clave Gemini API — RESERVADA para Unidad 3; se carga pero no se usa en esta unidad.
# El sistema falla al arrancar si no esta en .env (Req 7 criterio 3).
GEMINI_API_KEY: str = _cargar_variable("GEMINI_API_KEY")

# URL base del Servidor MCP preexistente (ADR-003; Req 3.1, Req 5.1)
MCP_BASE_URL: str = os.getenv("MCP_BASE_URL", "http://localhost:8001")

# Puerto Uvicorn (ADR-001); configurable, por defecto 8000
PORT: int = int(os.getenv("PORT", "8000"))


# ---------------------------------------------------------------------------
# Constantes de negocio (design.md — Data Models y Architecture)
# ---------------------------------------------------------------------------

# Timeout en segundos para llamadas al Servidor MCP (ADR-003; Req 3.5, Req 5.4)
MCP_TIMEOUT: float = 2.0

# Valores validos de Estado_de_Reparacion (design.md — Valores enumerados)
# Los literales con tilde se definen en models/orden.py para el enum Pydantic.
ESTADOS_VALIDOS: tuple = (
    "En Diagnostico",
    "En Reparacion",
    "Listo para Entrega",
    "Entregado",
)
