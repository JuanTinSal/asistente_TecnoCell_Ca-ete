# agente.py - Servicio del agente: recibe un mensaje y devuelve la respuesta
import asyncio
import hashlib
import ipaddress
import json
import logging
import os
import re
import secrets
import sys
import time
from collections import deque
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

CARPETA = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(CARPETA, '.env'))

logger = logging.getLogger(__name__)
cliente: genai.Client | None = None
INSTRUCCIONES = open(os.path.join(CARPETA, 'instrucciones.txt'), encoding='utf-8').read()
INSTRUCCIONES_PUBLICAS = open(
    os.path.join(CARPETA, 'instrucciones_publicas.txt'),
    encoding='utf-8',
).read()
TIMEOUT_GEMINI_SEGUNDOS = 25
TIMEOUT_MCP_SEGUNDOS = 10
TIMEOUT_SOLICITUD_SEGUNDOS = 55
RETENCION_HISTORIAL_SEGUNDOS = 15 * 60
MAX_HISTORIALES = 1000
MAX_MENSAJES_HISTORIAL = 11
LIMITE_PUBLICO_POR_MINUTO = 10
VENTANA_LIMITE_PUBLICO_SEGUNDOS = 60
MAX_IPS_PUBLICAS = 10000

# Forma de encender el servidor MCP
servidor = StdioServerParameters(
    command=sys.executable,
    args=[os.path.join(CARPETA, 'servidor_mcp.py')],
)

historiales: dict[str, tuple[float, list[types.Content]]] = {}
historiales_publicos: dict[str, tuple[float, list[types.Content]]] = {}
solicitudes_publicas_por_ip: dict[str, deque[float]] = {}


class Entrada(BaseModel):
    sesion: str = Field(min_length=32, max_length=128)
    mensaje: str = Field(min_length=1, max_length=500)


def obtener_cliente_y_modelo() -> tuple[genai.Client, str]:
    api_key = os.getenv('GEMINI_API_KEY', '').strip()
    modelo = os.getenv('MODELO', '').strip()
    if not api_key or not modelo:
        raise HTTPException(
            status_code=503,
            detail='El agente no tiene configurada la clave o el modelo requerido.',
        )

    global cliente
    if cliente is None:
        cliente = genai.Client(api_key=api_key)
    return cliente, modelo


def respuesta_mcp_es_error(texto: str) -> bool:
    try:
        resultado = json.loads(texto)
    except json.JSONDecodeError:
        return False
    return isinstance(resultado, dict) and isinstance(resultado.get('error'), str)


def validar_proxy(x_agent_token: str | None = Header(default=None, alias='X-Agent-Token')) -> None:
    token_configurado = os.getenv('AGENT_API_TOKEN', '')
    if re.fullmatch(r'[0-9a-fA-F]{64}', token_configurado) is None:
        raise HTTPException(status_code=503, detail='El servicio no está configurado.')
    if x_agent_token is None or not secrets.compare_digest(x_agent_token, token_configurado):
        raise HTTPException(status_code=401, detail='No autorizado.')


def eliminar_historiales_vencidos(ahora: float) -> None:
    for coleccion in (historiales, historiales_publicos):
        vencidos = [
            sesion
            for sesion, (ultima_actividad, _) in coleccion.items()
            if ahora - ultima_actividad >= RETENCION_HISTORIAL_SEGUNDOS
        ]
        for sesion in vencidos:
            coleccion.pop(sesion, None)

    for clave_ip, marcas_tiempo in list(solicitudes_publicas_por_ip.items()):
        while (
            marcas_tiempo
            and ahora - marcas_tiempo[0] >= VENTANA_LIMITE_PUBLICO_SEGUNDOS
        ):
            marcas_tiempo.popleft()
        if not marcas_tiempo:
            solicitudes_publicas_por_ip.pop(clave_ip, None)


def registrar_solicitud_publica(direccion_ip: str, ahora: float) -> None:
    try:
        direccion_validada = ipaddress.ip_address(direccion_ip)
    except ValueError as error:
        raise HTTPException(status_code=400, detail='Origen de solicitud no válido.') from error

    clave_ip = hashlib.sha256(direccion_validada.packed).hexdigest()
    marcas_tiempo = solicitudes_publicas_por_ip.get(clave_ip)
    if marcas_tiempo is None:
        if len(solicitudes_publicas_por_ip) >= MAX_IPS_PUBLICAS:
            clave_mas_antigua = min(
                solicitudes_publicas_por_ip,
                key=lambda clave: solicitudes_publicas_por_ip[clave][0],
            )
            solicitudes_publicas_por_ip.pop(clave_mas_antigua, None)
        marcas_tiempo = deque()
        solicitudes_publicas_por_ip[clave_ip] = marcas_tiempo

    while (
        marcas_tiempo
        and ahora - marcas_tiempo[0] >= VENTANA_LIMITE_PUBLICO_SEGUNDOS
    ):
        marcas_tiempo.popleft()
    if len(marcas_tiempo) >= LIMITE_PUBLICO_POR_MINUTO:
        raise HTTPException(
            status_code=429,
            detail='Alcanzaste el límite de consultas. Inténtalo nuevamente en un minuto.',
        )
    marcas_tiempo.append(ahora)


async def limpiar_historiales_periodicamente() -> None:
    while True:
        await asyncio.sleep(60)
        eliminar_historiales_vencidos(time.monotonic())


@asynccontextmanager
async def lifespan(_: FastAPI):
    tarea_limpieza = asyncio.create_task(limpiar_historiales_periodicamente())
    try:
        yield
    finally:
        tarea_limpieza.cancel()
        try:
            await tarea_limpieza
        except asyncio.CancelledError:
            pass


app = FastAPI(lifespan=lifespan)


@app.get('/health')
async def health():
    variables_requeridas = (
        'GEMINI_API_KEY',
        'MODELO',
        'DB_HOST',
        'DB_USER',
        'DB_NAME',
    )
    configuradas = {
        nombre: bool(os.getenv(nombre, '').strip())
        for nombre in variables_requeridas
    }
    configuradas['DB_PASSWORD'] = 'DB_PASSWORD' in os.environ
    configuradas['AGENT_API_TOKEN'] = (
        re.fullmatch(r'[0-9a-fA-F]{64}', os.getenv('AGENT_API_TOKEN', '')) is not None
    )
    return {
        'estado': 'listo' if all(configuradas.values()) else 'configuracion_incompleta',
        'variables_configuradas': configuradas,
    }


async def responder(historial):
    '''Pregunta al modelo y ejecuta en el servidor MCP las herramientas que pida.'''
    cliente_actual, modelo = obtener_cliente_y_modelo()
    async with stdio_client(servidor) as (lectura, escritura):
        async with ClientSession(lectura, escritura) as sesion_mcp:
            await sesion_mcp.initialize()

            # 1. Lee las herramientas del servidor MCP y se las describe al modelo
            lista = await sesion_mcp.list_tools()
            declaraciones = [
                types.FunctionDeclaration(
                    name=h.name,
                    description=h.description or '',
                    parameters_json_schema=h.inputSchema,
                )
                for h in lista.tools
            ]
            config = types.GenerateContentConfig(
                system_instruction=INSTRUCCIONES,
                tools=[types.Tool(function_declarations=declaraciones)],
            )

            contenidos = list(historial[-11:])
            for _ in range(5):   # máximo 5 vueltas de herramientas por pregunta
                resultado = await asyncio.wait_for(
                    cliente_actual.aio.models.generate_content(
                        model=modelo, contents=contenidos, config=config),
                    timeout=TIMEOUT_GEMINI_SEGUNDOS,
                )

                # 2. Si el modelo no pide herramientas, ya tenemos la respuesta
                llamadas = resultado.function_calls
                if not llamadas:
                    return resultado.text

                # 3. Ejecuta cada herramienta pedida y le devuelve el dato al modelo
                contenidos.append(resultado.candidates[0].content)
                partes = []
                for llamada in llamadas:
                    logger.info('Ejecución de herramienta MCP: %s', llamada.name)
                    dato = await asyncio.wait_for(
                        sesion_mcp.call_tool(llamada.name, dict(llamada.args or {})),
                        timeout=TIMEOUT_MCP_SEGUNDOS,
                    )
                    textos = [c.text for c in dato.content if hasattr(c, 'text')]
                    if (
                        getattr(dato, 'isError', False)
                        or not textos
                        or any(respuesta_mcp_es_error(texto) for texto in textos)
                    ):
                        logger.warning('La herramienta MCP no devolvió un resultado verificable.')
                        return 'No pude verificar la información en la base de datos. Inténtalo nuevamente más tarde.'
                    texto = '\n'.join(textos)
                    partes.append(types.Part.from_function_response(
                        name=llamada.name, response={'resultado': texto}))
                contenidos.append(types.Content(role='user', parts=partes))
    return None


@app.post('/chat')
async def chat(entrada: Entrada, _: None = Depends(validar_proxy)):
    if not entrada.mensaje.strip():
        raise HTTPException(status_code=422, detail='Escribe un mensaje válido.')
    obtener_cliente_y_modelo()

    ahora = time.monotonic()
    eliminar_historiales_vencidos(ahora)
    if entrada.sesion not in historiales and len(historiales) >= MAX_HISTORIALES:
        sesion_mas_antigua = min(historiales, key=lambda clave: historiales[clave][0])
        historiales.pop(sesion_mas_antigua, None)

    _, historial = historiales.get(entrada.sesion, (ahora, []))
    historial.append(types.Content(role='user', parts=[types.Part(text=entrada.mensaje)]))
    del historial[:-MAX_MENSAJES_HISTORIAL]
    historiales[entrada.sesion] = (ahora, historial)
    try:
        texto = await asyncio.wait_for(
            responder(historial),
            timeout=TIMEOUT_SOLICITUD_SEGUNDOS,
        )
        texto = texto or 'No pude elaborar una respuesta. Intente con otra pregunta.'
    except asyncio.TimeoutError:
        texto = 'La consulta tardó demasiado. Intente nuevamente.'
    except HTTPException:
        raise
    except Exception as error:
        logger.error('Falló la solicitud del agente (%s).', type(error).__name__)
        texto = 'El asistente no está disponible en este momento. Intente de nuevo en un minuto.'
    historial.append(types.Content(role='model', parts=[types.Part(text=texto)]))
    del historial[:-MAX_MENSAJES_HISTORIAL]
    historiales[entrada.sesion] = (time.monotonic(), historial)
    return {'respuesta': texto}


@app.post('/chat/public')
async def chat_publico(
    entrada: Entrada,
    request: Request,
    _: None = Depends(validar_proxy),
    x_client_ip: str | None = Header(default=None, alias='X-Client-IP'),
):
    if not entrada.mensaje.strip():
        raise HTTPException(status_code=422, detail='Escribe un mensaje válido.')

    direccion_ip = x_client_ip
    if direccion_ip is None and request.client is not None:
        direccion_ip = request.client.host
    if direccion_ip is None:
        raise HTTPException(status_code=400, detail='Origen de solicitud no válido.')

    ahora = time.monotonic()
    registrar_solicitud_publica(direccion_ip, ahora)
    cliente_actual, modelo = obtener_cliente_y_modelo()
    eliminar_historiales_vencidos(ahora)
    if entrada.sesion not in historiales_publicos and len(historiales_publicos) >= MAX_HISTORIALES:
        sesion_mas_antigua = min(
            historiales_publicos,
            key=lambda clave: historiales_publicos[clave][0],
        )
        historiales_publicos.pop(sesion_mas_antigua, None)

    _, historial = historiales_publicos.get(entrada.sesion, (ahora, []))
    historial.append(types.Content(role='user', parts=[types.Part(text=entrada.mensaje)]))
    del historial[:-MAX_MENSAJES_HISTORIAL]

    try:
        resultado = await asyncio.wait_for(
            cliente_actual.aio.models.generate_content(
                model=modelo,
                contents=list(historial),
                config=types.GenerateContentConfig(
                    system_instruction=INSTRUCCIONES_PUBLICAS,
                ),
            ),
            timeout=TIMEOUT_GEMINI_SEGUNDOS,
        )
        texto = resultado.text or 'No tengo información suficiente para responder.'
    except asyncio.TimeoutError:
        texto = 'La consulta tardó demasiado. Inténtalo nuevamente.'
    except HTTPException:
        raise
    except Exception as error:
        logger.error('Falló la solicitud pública del agente (%s).', type(error).__name__)
        texto = 'El asistente no está disponible en este momento. Inténtalo nuevamente.'

    historial.append(types.Content(role='model', parts=[types.Part(text=texto)]))
    del historial[:-MAX_MENSAJES_HISTORIAL]
    historiales_publicos[entrada.sesion] = (time.monotonic(), historial)
    return {'respuesta': texto}
