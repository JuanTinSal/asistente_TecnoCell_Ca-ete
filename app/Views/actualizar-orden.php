<?php
declare(strict_types=1);

if (!isset($csrfToken) || !is_string($csrfToken) || $csrfToken === '') {
    throw new RuntimeException('La vista requiere un token CSRF preparado por el punto de entrada.');
}

if (!isset($codigoOrden) || !is_string($codigoOrden) || preg_match('/^ORD-\d{4}-\d{3}$/', $codigoOrden) !== 1) {
    throw new RuntimeException('La vista requiere un código de orden válido.');
}

$tokenEscapado = htmlspecialchars($csrfToken, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$codigoEscapado = htmlspecialchars($codigoOrden, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
$rutaOrdenEscapada = htmlspecialchars(
    '/api/ordenes/' . rawurlencode($codigoOrden),
    ENT_QUOTES | ENT_SUBSTITUTE,
    'UTF-8'
);
?>
<section aria-labelledby="titulo-actualizacion">
    <h2 id="titulo-actualizacion">Actualizar orden <?= $codigoEscapado ?></h2>
    <p id="mensaje-actualizacion" role="status" aria-live="polite"></p>

    <form
        class="form-actualizar-orden"
        action="<?= $rutaOrdenEscapada ?>"
        method="post"
        data-metodo-http="PATCH"
    >
        <input type="hidden" name="_csrf" value="<?= $tokenEscapado ?>">
        <input type="hidden" name="_method" value="PATCH">
        <input type="hidden" name="codigo_orden" value="<?= $codigoEscapado ?>">

        <label for="estado-<?= $codigoEscapado ?>">Nuevo estado</label>
        <select id="estado-<?= $codigoEscapado ?>" name="estado">
            <option value="">Conservar estado actual</option>
            <option value="En Diagnóstico">En Diagnóstico</option>
            <option value="En Reparación">En Reparación</option>
            <option value="Listo para Entrega">Listo para Entrega</option>
            <option value="Entregado">Entregado</option>
        </select>

        <label for="costo-<?= $codigoEscapado ?>">Costo de reparación (S/)</label>
        <input
            id="costo-<?= $codigoEscapado ?>"
            name="costo_reparacion"
            type="number"
            min="0"
            max="99999999.99"
            step="0.01"
        >

        <button type="submit">Guardar actualización</button>
    </form>
</section>
