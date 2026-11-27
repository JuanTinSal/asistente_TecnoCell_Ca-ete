# Guion de demostración final — TecnoCell Cañete

**Duración sugerida:** 3 minutos.  
**Regla de honestidad:** no presentar respuestas simuladas como resultados de Gemini o MySQL. La suite automatizada usa Gemini y MySQL simulados; la integración real está pendiente de configuración.

## Preparación

- Iniciar Apache y MySQL en XAMPP.
- Completar localmente `C:\xampp\.env` (o la ruta privada de configuración PHP) y `agente/.env`; no proyectar ni compartir sus valores.
- Provisionar una cuenta de personal autorizada. `usuarios` estaba vacía en la revisión.
- Iniciar FastAPI con el Python del entorno virtual, sin `--reload`:
  ```powershell
  .\.venv\Scripts\python.exe -m uvicorn agente.agente:app --host 127.0.0.1 --port 8001
  ```
- Confirmar localmente `/health`, iniciar sesión y probar una pregunta real contrastándola con MySQL. No escribir códigos ni datos personales en diapositivas o documentos.
- Si no se logra verificar la configuración antes de exponer, presentar la página pública y describir las pruebas simuladas como tales; no fingir una respuesta de agente.

## Exposición cronometrada

| Tiempo | Guion | Acción |
|---|---|---|
| 0:00–0:30 | “TecnoCell Cañete gestiona equipos y reparaciones; la página presenta los servicios e indicadores agregados del sistema.” | Abrir `http://localhost/inicio.php`. Explicar que “No disponible” significa que PHP no pudo conectar con MySQL; no es un cero de muestra. |
| 0:30–1:00 | “Puedes preguntar sin iniciar sesión sobre los servicios generales. El estado y costo de una reparación requieren que el personal autorizado inicie sesión.” | Abrir el chat público y mostrar sus sugerencias; explicar que los datos privados se mantienen protegidos. |
| 1:00–1:40 | “El agente usa herramientas MCP de lectura para consultar estado y costo por código, además de conteos agregados.” | Si el login y el agente ya se verificaron, consultar una orden autorizada y contrastar solo `codigo_orden`, `estado` o `costo_estimado` con MySQL. |
| 1:40–2:15 | “El indicador de reparaciones pendientes se define como estados distintos de Entregado; incluye las órdenes listas para entrega.” | Comparar el conteo real con `SELECT COUNT(*) AS total FROM reparaciones WHERE estado <> 'Entregado' LIMIT 1`. |
| 2:15–2:40 | “El chat general es público, limitado a orientación y a diez solicitudes por minuto por IP. Las consultas privadas exigen sesión, CSRF y token entre PHP y FastAPI.” | Mostrar que el widget público no exige login y que una llamada privada anónima se rechaza; no revelar tokens ni cookies. |
| 2:40–3:00 | “Las 16 pruebas locales cubren contrato, memoria, límite público, errores y consultas MCP simuladas. El flujo Gemini–MCP–MySQL en vivo se presenta como verificado solo después de ejecutarlo.” | Cerrar con mejoras pendientes y resultados comprobables. |

## Preguntas técnicas

1. **¿Qué consultas ofrece TecnoBot?** Estado y costo por código de orden, total de equipos y total de reparaciones no entregadas.
2. **¿Cómo se evita SQL injection?** Los valores de código/estado se parametrizan con `%s`; las consultas usan columnas explícitas, `SELECT` y `LIMIT`.
3. **¿Qué significa “pendiente”?** Un estado distinto de `Entregado`; incluye `En Diagnóstico`, `En Reparación` y `Listo para Entrega`.
4. **¿Se probó Gemini con la base real?** Solo afirmarlo después de realizar la prueba en vivo. Las pruebas automatizadas no llaman a Gemini ni a MySQL real.
5. **¿Se puede consultar sin autenticación?** Sí, solo orientación general mediante el chat público. Estado, costo y reparaciones requieren personal autorizado, también desde localhost.

No proyectes archivos `.env`, contraseñas, tokens, nombres, DNI, teléfonos, diagnósticos ni capturas que los contengan.
