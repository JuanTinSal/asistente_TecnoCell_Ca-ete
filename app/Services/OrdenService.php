<?php
declare(strict_types=1);

namespace TecnoCell\Services;

use DateTimeImmutable;
use RuntimeException;
use TecnoCell\Models\Orden;
use TecnoCell\Models\OrdenValidationException;
use TecnoCell\Repositories\OrdenRepository;

/**
 * Representa un error al aplicar las reglas de negocio de las órdenes.
 */
final class OrdenServiceException extends RuntimeException
{
}

/**
 * Coordina las reglas de negocio para crear y actualizar órdenes de servicio.
 */
final class OrdenService
{
    private OrdenRepository $ordenes;

    /**
     * Recibe el repositorio que persiste las órdenes.
     *
     * @param OrdenRepository $ordenes Repositorio de órdenes configurado.
     */
    public function __construct(OrdenRepository $ordenes)
    {
        $this->ordenes = $ordenes;
    }

    /**
     * Valida y registra una orden nueva en estado inicial.
     *
     * @param string $dni DNI del cliente.
     * @param string $nombre Nombre del cliente.
     * @param string $telefono Teléfono del cliente.
     * @param string $tipoEquipo Tipo de equipo recibido.
     * @param string $marca Marca del equipo.
     * @param string $modelo Modelo del equipo.
     * @param string $falla Falla reportada.
     *
     * @return Orden Orden creada y persistida.
     *
     * @throws OrdenValidationException Si algún dato de entrada no es válido.
     * @throws OrdenServiceException Si se agotó la secuencia anual de códigos.
     */
    public function crear(
        string $dni,
        string $nombre,
        string $telefono,
        string $tipoEquipo,
        string $marca,
        string $modelo,
        string $falla
    ): Orden {
        $ahora = new DateTimeImmutable();
        $fecha = $ahora->format(DATE_ATOM);

        $orden = new Orden(
            $this->generarCodigoOrden($ahora->format('Y')),
            $dni,
            $nombre,
            $telefono,
            $tipoEquipo,
            $marca,
            $modelo,
            $falla,
            'En Diagnóstico',
            $fecha,
            $fecha
        );

        return $this->ordenes->crear($orden);
    }

    /**
     * Lista las órdenes y delega al repositorio la consulta y el filtro validado.
     *
     * @param ?string $estado Estado opcional para filtrar la lista.
     *
     * @return array<int, Orden> Órdenes encontradas.
     *
     * @throws OrdenValidationException Si el estado solicitado no es válido.
     */
    public function listar(?string $estado = null): array
    {
        return $this->ordenes->listar($estado);
    }

    /**
     * Actualiza el estado y/o el costo de una orden existente.
     *
     * @param string $codigoOrden Código de la orden que se actualizará.
     * @param ?string $estado Nuevo estado; null conserva el estado actual.
     * @param ?string $costoReparacion Nuevo costo decimal; null conserva el costo actual.
     *
     * @return Orden Orden actualizada y persistida.
     *
     * @throws OrdenValidationException Si el estado o costo no son válidos.
     * @throws OrdenServiceException Si no existe la orden, no hay cambios o ya fue entregada.
     */
    public function actualizar(
        string $codigoOrden,
        ?string $estado = null,
        ?string $costoReparacion = null
    ): Orden {
        if ($estado === null && $costoReparacion === null) {
            throw new OrdenServiceException('Indica un estado o un costo para actualizar la orden.');
        }

        if ($costoReparacion !== null && preg_match('/^\d{1,8}(?:\.\d{1,2})?$/', $costoReparacion) !== 1) {
            throw new OrdenValidationException('El costo debe ser un valor no negativo con hasta dos decimales.');
        }

        $existente = $this->ordenes->buscarPorCodigo($codigoOrden);
        if ($existente === null) {
            throw new OrdenServiceException('No se encontró la orden solicitada.');
        }

        $datos = $existente->toArray();
        if ($datos['estado'] === 'Entregado') {
            throw new OrdenServiceException('No se puede modificar una orden que ya fue entregada.');
        }

        $nuevoEstado = $estado ?? (string) $datos['estado'];
        if (!in_array($nuevoEstado, Orden::ESTADOS_VALIDOS, true)) {
            throw new OrdenValidationException('El estado de reparación no es válido.');
        }

        $ahora = new DateTimeImmutable();
        $fechaEntrega = $nuevoEstado === 'Entregado'
            ? $ahora->format(DATE_ATOM)
            : null;

        $actualizada = new Orden(
            (string) $datos['codigo_orden'],
            (string) $datos['dni'],
            (string) $datos['nombre'],
            (string) $datos['telefono'],
            (string) $datos['tipo_equipo'],
            (string) $datos['marca'],
            (string) $datos['modelo'],
            (string) $datos['falla'],
            $nuevoEstado,
            (string) $datos['fecha_recepcion'],
            $ahora->format(DATE_ATOM),
            (int) $datos['id'],
            $costoReparacion ?? ($datos['costo_reparacion'] === null ? null : (string) $datos['costo_reparacion']),
            $fechaEntrega
        );

        if (!$this->ordenes->actualizar($actualizada)) {
            throw new OrdenServiceException('No se encontró la orden al guardar la actualización.');
        }

        return $actualizada;
    }

    /**
     * Genera el siguiente código correlativo disponible para el año indicado.
     *
     * @param string $anio Año de cuatro dígitos que se incorporará al código.
     *
     * @return string Código con formato ORD-AAAA-NNN.
     *
     * @throws OrdenServiceException Si ya se utilizaron los 999 códigos anuales.
     */
    private function generarCodigoOrden(string $anio): string
    {
        $mayorCorrelativo = 0;
        $patron = '/^ORD-' . preg_quote($anio, '/') . '-(\d{3})$/';

        foreach ($this->ordenes->listar() as $orden) {
            $codigo = $orden->toArray()['codigo_orden'];
            if (is_string($codigo) && preg_match($patron, $codigo, $coincidencias) === 1) {
                $mayorCorrelativo = max($mayorCorrelativo, (int) $coincidencias[1]);
            }
        }

        if ($mayorCorrelativo >= 999) {
            throw new OrdenServiceException('Se agotaron los códigos de orden disponibles para este año.');
        }

        return sprintf('ORD-%s-%03d', $anio, $mayorCorrelativo + 1);
    }
}
