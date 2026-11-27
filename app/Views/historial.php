<?php
declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/config/auth.php';
tc_require_staff();
$csrfToken = tc_csrf_token();
$chatSession = tc_chat_session();
$csrfEscapado = htmlspecialchars($csrfToken, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$chatSessionEscapada = htmlspecialchars($chatSession, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
?>
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="<?= $csrfEscapado ?>">
    <title>Historial de reparaciones | TecnoCell Cañete</title>
    <link rel="stylesheet" href="/frontend/css/styles.css">
    <script src="/frontend/js/api.js" defer></script>
    <script src="/frontend/js/historial.js" defer></script>
</head>
<body>
    <header>
        <h1>TecnoCell Cañete</h1>
        <p>Historial de reparaciones</p>
        <form class="tc-logout" action="/logout.php" method="post">
            <input type="hidden" name="_csrf" value="<?= $csrfEscapado ?>">
            <button type="submit">Cerrar sesión</button>
        </form>
    </header>

    <main>
        <section aria-labelledby="titulo-historial">
            <h2 id="titulo-historial">Buscar historial de cliente</h2>
            <form id="form-historial" action="/api/historial" method="get">
                <label for="criterio-historial">DNI o teléfono</label>
                <input
                    id="criterio-historial"
                    name="criterio"
                    type="search"
                    inputmode="numeric"
                    autocomplete="off"
                    required
                >
                <button type="submit">Buscar</button>
            </form>

            <div id="carga-historial" role="status" aria-live="polite" hidden>
                Consultando historial…
            </div>
            <p id="mensaje-historial" role="status" aria-live="polite"></p>

            <div class="tabla-contenedor">
                <table>
                    <thead>
                        <tr>
                            <th scope="col">Código de orden</th>
                            <th scope="col">Fecha de recepción</th>
                            <th scope="col">Equipo</th>
                            <th scope="col">Marca</th>
                            <th scope="col">Modelo</th>
                            <th scope="col">Falla reportada</th>
                            <th scope="col">Costo (S/)</th>
                        </tr>
                    </thead>
                    <tbody id="resultados-historial"></tbody>
                </table>
            </div>
        </section>

        <section class="tc-chat" id="tc-chat" data-sesion="<?= $chatSessionEscapada ?>" aria-labelledby="tc-chat-title">
            <div class="tc-chat__header">
                <div>
                    <h2 id="tc-chat-title">TecnoBot</h2>
                    <p>Consulta el estado de una reparación por su código de orden.</p>
                </div>
                <span class="tc-chat__badge">Personal autorizado</span>
            </div>
            <div class="tc-chat__messages" id="tc-chat-messages" role="log" aria-live="polite" aria-relevant="additions">
                <p class="tc-chat__bubble tc-chat__bubble--assistant">
                    Hola. Puedo consultar el estado de una reparación si me indicas su código de orden.
                </p>
            </div>
            <p class="tc-chat__status" id="tc-chat-status" role="status" aria-live="polite" hidden>
                TecnoBot está consultando…
            </p>
            <form class="tc-chat__form" id="tc-chat-form">
                <label for="tc-chat-input">Tu pregunta</label>
                <textarea
                    id="tc-chat-input"
                    name="mensaje"
                    rows="2"
                    maxlength="500"
                    placeholder="Ej.: ¿En qué estado está la reparación CODIGO_EXISTENTE?"
                    required
                ></textarea>
                <div class="tc-chat__actions">
                    <small>Máximo 500 caracteres. No incluyas datos personales.</small>
                    <button type="submit">Enviar</button>
                </div>
            </form>
        </section>
    </main>
</body>
</html>
