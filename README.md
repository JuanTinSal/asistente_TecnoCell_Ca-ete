# TecnoCell Cañete

Aplicación PHP/MySQL para gestionar equipos y reparaciones, con un agente conversacional TecnoBot basado en FastAPI, Gemini y MCP. La página ofrece un chat general sin inicio de sesión, limitado a orientar sobre servicios; las consultas de reparaciones y equipos siguen reservadas al personal autenticado.

## Requisitos verificados

- Windows y XAMPP con Apache, MySQL, PHP cURL y PDO MySQL.
- Python 3.15.2; PHP CLI 8.0.30.
- Dependencias instaladas en `.venv` desde `requirements.txt`: FastAPI 0.165.0, Uvicorn 0.54.0, MCP 1.30.0, mysql-connector-python 26.10.0, google-genai 3.6.1, python-dotenv 1.2.4, requests 2.34.2 y httpx 0.29.0.
- Base MySQL `tecnocell_db`: `clientes`, `equipos`, `reparaciones` y `usuarios`. La tabla `usuarios` estaba vacía al verificarse; hace falta que un administrador provisione una cuenta antes de iniciar sesión.

## Instalación del agente

El entorno Python antiguo se conserva en `.venv.broken-20261127`. El entorno activo ya fue creado con Python 3.15.2.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest agente.test_agente agente.test_servidor_mcp
```

La suite local contiene 16 pruebas, con Gemini y MySQL simulados; no consume cuota de Gemini ni confirma conectividad a la base real.

## Configuración privada

No escribas secretos en el repositorio ni los compartas. Copia `.env.example` a `.env` en la raíz para la aplicación PHP y completa localmente `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` y `AGENT_API_TOKEN`.

Copia `agente/.env.example` a `agente/.env` y completa `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `GEMINI_API_KEY`, `MODELO` y `AGENT_API_TOKEN`. El token debe coincidir entre ambas configuraciones y ser hexadecimal de 64 caracteres. Para generar uno localmente:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

En la copia de XAMPP, `config/database.php` y el proxy buscan primero la configuración privada en `C:\xampp\htdocs\.env` y luego en `C:\xampp\.env`; se recomienda mantenerla fuera de `htdocs`. La contraseña de MySQL puede ser vacía si así está configurado el servidor, pero la variable debe existir.

## Iniciar y abrir la aplicación

1. Inicia Apache y MySQL desde XAMPP.
2. Desde la raíz de este proyecto, inicia el agente sin `--reload`:

   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn agente.agente:app --host 127.0.0.1 --port 8001
   ```

3. Abre `http://localhost/inicio.php`. La página está separada del `index.php` de bienvenida de XAMPP.
4. El chat general del inicio funciona sin iniciar sesión y solo puede responder sobre servicios generales. Las consultas de estado, costo, cantidades internas y reparaciones pendientes siguen disponibles únicamente para personal autenticado desde la ruta privada.
5. `http://127.0.0.1:8001/health` informa qué variables requeridas están presentes; no comprueba las credenciales de Gemini ni la conexión MySQL.

El proxy público valida sesión PHP y CSRF, reenvía solo la IP de conexión observada por Apache y aplica un límite de 10 consultas por minuto por IP. Su ruta FastAPI no carga ni invoca herramientas MCP, y mantiene su memoria conversacional separada de la del chat privado. Las consultas de reparaciones no se habilitan para visitantes. Los indicadores públicos de equipos y reparaciones totales se leen con consultas agregadas de solo lectura; el conteo de reparaciones no entregadas solo se consulta y muestra a personal autenticado.

## Herramientas del agente

El servidor MCP activo consulta únicamente columnas verificadas:

- Estado por código: `reparaciones.estado`.
- Costo estimado por código: `reparaciones.costo_estimado`.
- Total registrado: conteo de `equipos`.
- Reparaciones pendientes: conteo de `reparaciones` con estado distinto de `Entregado`.

Las consultas usan `SELECT`, parámetros `%s` cuando hay valores de usuario y `LIMIT`; no se usa `SELECT *`. El agente no expone nombres, DNI, teléfonos, fallas ni diagnósticos mediante estas herramientas.

## Estado y límites conocidos

- Se verificó que el nuevo `.venv` importa las dependencias y que las 16 pruebas unitarias pasan; tres cubren la ruta pública, la separación de herramientas MCP y el límite por IP.
- PHP y JavaScript pasan las verificaciones de sintaxis realizadas.
- La configuración privada de PHP no está presente en XAMPP y `agente/.env` está vacío. El chat general puede mostrarse sin login, pero no podrá obtener respuestas de Gemini hasta completar la configuración privada. No hay una cuenta de personal en `usuarios`; el inicio de sesión positivo y la cadena PHP → FastAPI → Gemini → MCP → MySQL quedan **NO VERIFICADOS** hasta configurar el entorno y provisionar una cuenta.
- No se ejecutó Gemini ni se consultaron filas reales durante estas pruebas.
- `demo.php` está protegido por autenticación; no habilita consultas anónimas ni siquiera desde loopback.
- Las clases PHP heredadas de `app/` usan una tabla `ordenes` que no existe en el esquema MySQL observado; no forman parte del flujo MCP descrito arriba.

Más detalles: [ficha del agente](docs/ficha_del_agente.md), [casos de prueba](docs/casos_de_prueba.md), [estructura](docs/structure.md) y [base de datos](docs/base_datos.sql).
