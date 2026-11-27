<?php
declare(strict_types=1);
?>
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Catálogo de repuestos | TecnoCell Cañete</title>
    <link rel="stylesheet" href="/frontend/css/styles.css">
    <script src="/frontend/js/api.js" defer></script>
    <script src="/frontend/js/repuestos.js" defer></script>
</head>
<body>
    <header>
        <h1>TecnoCell Cañete</h1>
        <p>Disponibilidad de repuestos</p>
    </header>

    <main>
        <section aria-labelledby="titulo-repuestos">
            <h2 id="titulo-repuestos">Buscar repuestos</h2>
            <form id="form-repuestos" action="/api/repuestos" method="get">
                <label for="criterio-repuesto">Nombre o modelo compatible</label>
                <input
                    id="criterio-repuesto"
                    name="q"
                    type="search"
                    autocomplete="off"
                    required
                >
                <button type="submit">Buscar</button>
            </form>

            <div id="carga-repuestos" role="status" aria-live="polite" hidden>
                Consultando catálogo…
            </div>
            <p id="mensaje-repuestos" role="status" aria-live="polite"></p>

            <div class="tabla-contenedor">
                <table>
                    <thead>
                        <tr>
                            <th scope="col">Repuesto</th>
                            <th scope="col">Modelo compatible</th>
                            <th scope="col">Stock</th>
                            <th scope="col">Precio unitario (S/)</th>
                        </tr>
                    </thead>
                    <tbody id="resultados-repuestos"></tbody>
                </table>
            </div>
        </section>
    </main>
</body>
</html>
