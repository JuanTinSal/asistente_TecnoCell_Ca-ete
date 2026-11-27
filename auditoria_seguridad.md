# Auditoría de seguridad y calidad

**Fecha:** 2026-11-27  
**Alcance:** el campo de archivo indicado en la solicitud quedó como marcador (`[INDICAR ARCHIVO]`). Para no detener la revisión, el alcance se limitó al flujo del chat y MCP: `chat.php`, `config/auth.php`, `frontend/js/historial.js`, `agente/agente.py`, `agente/servidor_mcp.py`, `agente/instrucciones.txt` y `.gitignore`. No representa una auditoría de todos los archivos del proyecto.

**Método y límites:** revisión estática de los archivos indicados y cinco pruebas locales de la ruta FastAPI con `TestClient`. No se abrieron archivos `.env` ni se leyeron valores de credenciales. No se probó la API desplegada, el aislamiento de red, la base de datos, Gemini/MCP en vivo ni la resistencia del modelo a manipulación. Las líneas corresponden a los archivos revisados en esta fecha.

## Hallazgos

| Hallazgo | Archivo | Línea | Gravedad | Corrección propuesta | Estado |
|---|---|---:|---|---|---|
| El endpoint FastAPI `/chat` carecía de autenticación propia. Se añadió autenticación mediante `X-Agent-Token`; el proxy PHP lo obtiene del `.env` raíz y lo reenvía. No se verificó la dirección de enlace efectiva de Uvicorn ni el aislamiento de red. | `agente/agente.py`; `chat.php` | `agente.py:42-47, 132-133`; `chat.php:15-30, 95-107` | 🟡 MEDIUM (media) | Configurar el mismo secreto aleatorio de 64 caracteres hexadecimales en el `.env` raíz y `agente/.env`; verificar bind y acceso en ejecución. | Implementado en código; configuración local y prueba en ejecución pendientes. |
| Las llamadas al modelo Gemini y a herramientas MCP carecían de timeout explícito. | `agente/agente.py` | 24-26, 105-108, 121-123, 148-150 | 🟡 MEDIUM (media) | Aplicar timeout explícito al modelo, a llamadas MCP y al tiempo total de solicitud. | Implementado en código; prueba en ejecución pendiente. |
| El modelo de entrada FastAPI no imponía límites de longitud a `sesion` ni `mensaje`. | `agente/agente.py` | 37-39 | 🟡 MEDIUM (media) | Limitar `sesion` a 32-128 caracteres y `mensaje` a 1-500; rechazar mensajes en blanco. | Implementado en código; prueba en ejecución pendiente. |
| El agente enviaba el mensaje completo al modelo y conservaba todo el historial en memoria sin vencimiento. | `agente/agente.py` | 27-28, 50-64, 136-164 | 🟡 MEDIUM (media) | Limitar memoria al contexto reciente existente y borrar sesiones inactivas; mantener presente que el mensaje actual y contexto reciente se envían a Gemini para responder. | Retención limitada a 15 minutos, máximo 11 mensajes y 1000 sesiones; envío a Gemini y pruebas de privacidad en ejecución pendientes. |
| Se imprimen a la salida estándar los argumentos de las herramientas; pueden incluir códigos de orden. | `agente/agente.py` | 66 | ⚪ LOW (baja) | No registrar argumentos; registrar solo el nombre de la herramienta y metadatos no sensibles. | Pendiente; no se aplicaron cambios. |
| El agente imprime el traceback completo en la terminal ante una excepción, aunque la respuesta HTTP es genérica. El acceso y retención de esa salida no se verificaron. | `agente/agente.py` | 82-86 | ⚪ LOW (baja) | Sustituir la impresión directa por logging controlado, sin secretos ni contenido del usuario, y restringir el acceso a los registros. | Pendiente; no se aplicaron cambios. |
| La protección frente a manipulación está expresada en instrucciones del sistema; no se comprobó su eficacia contra entradas adversarias en ejecución. | `agente/instrucciones.txt`; `agente/agente.py` | 5-14; 48 | ⚪ LOW (baja) | Ejecutar pruebas de manipulación antes de declarar eficaz el control; conservar los límites del sistema y no confiar solo en la instrucción como control de acceso. | Pendiente de prueba dinámica. |

No se identificó un hallazgo de gravedad alta en el alcance revisado. Los controles de gravedad media seleccionados se implementaron en código, pero la autenticación y el comportamiento en ejecución siguen pendientes de configuración/verificación. Esto no equivale a declarar el proyecto seguro.

## Controles verificados y comprobaciones solicitadas

| Control | Evidencia | Resultado |
|---|---|---|
| Inyección SQL, `SELECT *` y `LIMIT` | `agente/servidor_mcp.py:51-59` ejecuta una selección explícita de `estado`, usa parámetro `%s` para `codigo_orden` y `LIMIT 1`. | Sin hallazgo en la consulta revisada. |
| Herramientas que escriben o eliminan | `agente/servidor_mcp.py:36-37` expone una herramienta de consulta de estado; no se observó en este archivo una herramienta de escritura o eliminación. | Sin hallazgo en el archivo revisado; no generalizar a otros servidores no incluidos. |
| Credenciales escritas en código | No se observaron credenciales hardcodeadas en los archivos de código revisados. Los archivos que podrían contener secretos no se abrieron. | Sin hallazgo observado en el alcance; no certifica el resto del proyecto ni los archivos secretos. |
| Timeout y errores del proxy PHP | `chat.php:77-99` define timeout de conexión y solicitud, maneja fallos HTTP/transporte/JSON y devuelve errores genéricos. | Verificado estáticamente. |
| Timeout del agente | `agente/agente.py:24-26, 105-108, 121-123, 148-150` limita llamadas a Gemini (25 s), MCP (10 s) y la solicitud completa (55 s). | Implementado; timeout total cubierto por prueba local. Gemini/MCP en vivo pendientes. |
| Timeout de MySQL y error MCP | `agente/servidor_mcp.py:20-32, 71-86` establece timeout de conexión y devuelve un error genérico ante fallos de consulta/configuración. | Verificado estáticamente. |
| Control de acceso | `chat.php:16-30` requiere personal/CSRF y carga el token privado; `chat.php:95-107` lo envía a FastAPI; `agente/agente.py:42-47, 132-133` valida el token antes de procesar `/chat`. | Pruebas locales confirmaron rechazo de token ausente/incorrecto y configuración faltante. Configurar el mismo token en ambos `.env` y verificar el proxy desplegado sigue pendiente. |
| Validación de mensajes | `chat.php:35-52` valida sesión y hasta 500 caracteres; `agente/agente.py:37-39, 133-135` también limita campos y rechaza mensajes vacíos. | Pruebas locales confirmaron rechazo de sesión corta, mensaje de más de 500 caracteres y mensaje en blanco. |
| Retención de historial | `agente/agente.py:27-28, 50-64, 136-164` expira sesiones tras 15 minutos, limita cada historial a 11 mensajes y el total a 1000 sesiones. | Prueba local confirmó expulsión de historial vencido y límite de 11 mensajes. El mensaje y contexto reciente siguen siendo enviados a Gemini. |
| Minimización del resultado MCP | `agente/servidor_mcp.py:53-59` recupera únicamente el estado de la reparación y su código, no datos de clientes. | Verificado para esta herramienta. |
| `.gitignore` | `.gitignore:7, 19-23` contiene reglas para `.venv/`, `.env`, `agente/.env` y `config.php`. | Los cuatro patrones solicitados están presentes. |

## Verificación pendiente

- Configurar el mismo token aleatorio de 64 caracteres hexadecimales en `.env` raíz y `agente/.env`, sin compartir su valor.
- Confirmar el bind efectivo de Uvicorn y que el puerto del agente no sea accesible desde redes no autorizadas.
- Probar en ejecución autenticación/CSRF del proxy, timeouts reales y el flujo PHP → FastAPI → Gemini → MCP.
- Ejecutar pruebas adversarias para evaluar la resistencia a manipulación y comprobar que las respuestas no divulguen datos personales.
- Revisar permisos y retención de los logs del proceso; esta auditoría no inspeccionó archivos de secretos ni sistemas de logging externos.

Se aplicaron las correcciones seleccionadas de gravedad media en `agente/agente.py` y `chat.php`, junto con sus plantillas/documentación, y se añadieron pruebas focalizadas en `agente/test_agente.py`. Pasaron las cinco pruebas locales, el análisis sintáctico Python y `php -l`; no se inició el servicio ni se validó el flujo real. Los hallazgos de gravedad baja permanecen pendientes y no fueron autorizados en esta ronda.

## Corrección documental del inventario (2026-11-27)

La lectura posterior de `chat.php` encontró que `tc_chat_agent_token()` construye la ruta con `dirname(__DIR__)`. Como `chat.php` está en la raíz del proyecto, esa expresión apunta al directorio padre, no al `.env` raíz descrito en la auditoría anterior. En el entorno revisado no se encontró un `.env` raíz y `config.php` está vacío. El proxy puede responder “El servicio de chat no está configurado” antes de llamar a FastAPI. No se modificó el código ni se probó la ruta en vivo.

También se confirmó que `usuarios` tiene 0 filas, `agente/.env` está vacío y la integración PHP → FastAPI → Gemini → MCP → MySQL permanece sin verificar. La auditoría anterior cubre únicamente los archivos y controles enumerados en su alcance; no certifica el resto del proyecto.

## Revisión posterior: demo local (2026-11-27)

Se añadió `demo.php` para probar la interfaz sin cuenta, pero se limita a direcciones loopback (`127.0.0.1`, `::1` y `::ffff:127.0.0.1`). `chat.php` permite invitados únicamente desde loopback y mantiene CSRF, sesión, límites y token de agente; las solicitudes remotas sin personal autenticado siguen rechazándose. El proxy busca `.env` en la raíz de la aplicación y luego en el directorio padre.

La página, CSS y JavaScript respondieron HTTP 200. La comprobación del guard con PHP CLI aceptó loopback y rechazó una dirección no local. Un POST local sin login pasó la verificación de acceso y obtuvo 503 por falta del token; no se llamó a FastAPI. `C:\xampp\.env` no existe, `agente/.env` está vacío y el puerto 8001 no está escuchando. Por tanto, esto no verifica el agente real ni demuestra seguridad fuera del alcance local.

## Revisión posterior de controles e interfaz (2026-11-27)

Esta revisión posterior corrige el bypass local descrito arriba y registra las nuevas herramientas. No se leyeron configuraciones privadas ni se llamó a Gemini.

| Comprobación | Resultado |
|---|---|
| Anonimato de `chat.php` | GET y POST desde localhost responden 401 antes de reenviar la consulta |
| Anonimato de `demo.php` | Redirige a `login.php` (303); no hay excepción loopback |
| `inicio.php`, CSS y JavaScript nuevos | HTTP 200 en XAMPP |
| Diseño móvil del inicio | viewport 390 px, contenido 375 px; sin desbordamiento horizontal; el widget invitado muestra el acceso de personal |
| Agente en el puerto 8001 | No está escuchando |
| Configuración | No existe `.env` PHP local/de XAMPP; `agente/.env` existe vacío; no hay valores leídos |
| Suite local | 12 pruebas aprobadas en esa revisión; las consultas MCP usan MySQL simulado |
| PHP/JavaScript | `php -l` y `node --check` pasaron en los archivos revisados |

El agente ahora inicia sin construir un cliente Gemini hasta disponer de `GEMINI_API_KEY` y `MODELO`; `/health` solo informa presencia/validez booleana y `/chat` devuelve 503 si falta esa configuración. El servidor MCP ofrece estado, costo, total de equipos y conteo de reparaciones cuyo estado no es `Entregado`. El conteo interpreta “pendiente” incluyendo `Listo para Entrega`. Una prueba local adicional verifica que un error estructurado de MCP no se presente como dato verificado; la suite actual contiene 13 pruebas.

La autenticación positiva, la lectura de indicadores desde MySQL, el proxy con token y CSRF válido, y la cadena Gemini → MCP → MySQL permanecen **NO VERIFICADOS** porque falta configuración privada y la tabla `usuarios` no tiene cuentas. No se habilitó el chat anónimo durante esta auditoría.

### Actualización posterior: chat general público

Después de esta revisión se añadió un chat público limitado a orientación general, separado de las consultas privadas. `chat_publico.php` valida sesión/CSRF y envía a `/chat/public`; esta ruta no utiliza MCP ni consulta MySQL y limita solicitudes a 10 por minuto por IP. Las rutas privadas `chat.php` y `/chat` siguen requiriendo autenticación/token. La suite actual tiene 16 pruebas; este cambio no modifica los resultados históricos ni verifica Gemini en vivo.
