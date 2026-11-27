<?php
declare(strict_types=1);

if (!isset($csrfToken) || !is_string($csrfToken) || $csrfToken === '') {
    throw new RuntimeException('La vista requiere un token CSRF preparado por el punto de entrada.');
}

$tokenEscapado = htmlspecialchars($csrfToken, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
?>
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="csrf-token" content="<?= $tokenEscapado ?>">
    <title>Gestión de reparaciones | TecnoCell Cañete</title>
    <link rel="stylesheet" href="/frontend/css/styles.css">
    <script src="/frontend/js/api.js" defer></script>
    <script src="/frontend/js/ordenes.js" defer></script>
</head>
<body>
    <header>
        <h1>TecnoCell Cañete</h1>
        <p>Sistema de gestión de reparaciones</p>
    </header>

    <main>
        <section aria-labelledby="titulo-registro">
            <h2 id="titulo-registro">Registrar orden de servicio</h2>
            <p id="mensaje-formulario" role="status" aria-live="polite"></p>

            <form id="form-orden" action="/api/ordenes" method="post">
                <input type="hidden" name="_csrf" value="<?= $tokenEscapado ?>">

                <label for="dni">DNI del cliente</label>
                <input id="dni" name="dni" type="text" inputmode="numeric" pattern="[0-9]{8}" maxlength="8" required>

                <label for="nombre">Nombre completo</label>
                <input id="nombre" name="nombre" type="text" autocomplete="name" required>

                <label for="telefono">Teléfono</label>
                <input id="telefono" name="telefono" type="tel" inputmode="numeric" pattern="9[0-9]{8}" maxlength="9" required>

                <label for="tipo_equipo">Tipo de equipo</label>
                <input id="tipo_equipo" name="tipo_equipo" type="text" required>

                <label for="marca">Marca</label>
                <input id="marca" name="marca" type="text" required>

                <label for="modelo">Modelo</label>
                <input id="modelo" name="modelo" type="text" required>

                <label for="falla">Falla reportada</label>
                <textarea id="falla" name="falla" rows="4" required></textarea>

                <button type="submit">Registrar orden</button>
            </form>
        </section>

        <section aria-labelledby="titulo-ordenes">
            <h2 id="titulo-ordenes">Órdenes de servicio</h2>

            <label for="filtro-estado">Filtrar por estado</label>
            <select id="filtro-estado" name="estado">
                <option value="">Todos los estados</option>
                <option value="En Diagnóstico">En Diagnóstico</option>
                <option value="En Reparación">En Reparación</option>
                <option value="Listo para Entrega">Listo para Entrega</option>
                <option value="Entregado">Entregado</option>
            </select>

            <p id="mensaje-lista" role="status" aria-live="polite"></p>
            <div id="indicador-carga" role="status" aria-live="polite" hidden>Cargando órdenes…</div>

            <div class="tabla-contenedor">
                <table>
                    <thead>
                        <tr>
                            <th scope="col">Código</th>
                            <th scope="col">Cliente</th>
                            <th scope="col">Equipo</th>
                            <th scope="col">Marca</th>
                            <th scope="col">Modelo</th>
                            <th scope="col">Estado</th>
                        </tr>
                    </thead>
                    <tbody id="lista-ordenes"></tbody>
                </table>
            </div>
        </section>
    </main>
</body>
</html>
