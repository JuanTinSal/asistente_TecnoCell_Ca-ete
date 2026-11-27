# Estado documental e técnico — 27 de noviembre de 2026

## Alcance

Inventario de solo lectura del código y de `tecnocell_db`, seguido de actualización de documentación. No se modificaron código, datos ni archivos de configuración privada; no se inició el agente ni se llamó a Gemini.

## Estado comprobado

- MySQL contiene `clientes` (20 filas), `equipos` (20), `reparaciones` (20) y `usuarios` (0).
- La herramienta MCP que usa `agente/agente.py` es `consultar_estado_reparacion(codigo_orden)`, con consulta parametrizada y `LIMIT 1`.
- El chat PHP y el agente FastAPI están implementados en código; la ruta completa no está verificada en vivo.
- `chat.php` busca el `.env` en el directorio padre del proyecto. En la copia inspeccionada no hay `.env` raíz.
- `agente/.env` está vacío. El inicio de sesión tampoco se pudo completar con una tabla `usuarios` vacía.
- `backend/` y `app/` conservan scaffolds de órdenes que no coinciden con la base MySQL actual. No se documentan como funciones desplegadas.
- `.venv` referencia un Python 3.13 inexistente; el intérprete disponible es Python 3.15.2.
- `docs/base_datos.sql` fue exportado con `mysqldump` en modo esquema solamente; no contiene filas ni sentencias DROP.

## Pendiente antes de una demostración funcional

1. Corregir la ubicación de lectura del token en el proxy y revisar localmente la configuración de los dos `.env`.
2. Alinear los paquetes instalados con el manifiesto sin exponer claves ni contraseñas.
3. Crear una cuenta autorizada y probar login/CSRF desde la aplicación publicada.
4. Verificar el flujo PHP → FastAPI → Gemini → MCP → MySQL con una consulta de prueba permitida.
5. Ejecutar los casos manuales y registrar únicamente resultados no sensibles.
6. Definir con el responsable del sistema qué significa “pendiente” y qué autorización exige antes de implementar una herramienta.

Estos pasos son pendientes; no se ejecutaron durante la actualización documental.

## Actualización posterior: demostración local

- Se añadió `demo.php`, sin login y restringida a solicitudes loopback; el proxy solo permite invitados desde loopback y conserva CSRF, sesión y límites.
- Se corrigió la búsqueda del token del proxy para revisar el `.env` de aplicación y luego el directorio padre.
- La página y sus recursos devolvieron HTTP 200; PHP CLI confirmó que el guard acepta loopback y rechaza una dirección no local.
- La prueba del proxy invitado devolvió 503 por falta de configuración, sin llamar a FastAPI. `C:\xampp\.env` no existe, `agente/.env` está vacío y el puerto 8001 no está escuchando.
- La interfaz sin login está disponible localmente, pero la respuesta real Gemini → MCP → MySQL sigue pendiente.
