<?php
declare(strict_types=1);

namespace TecnoCell\Models;

use DateTimeImmutable;
use InvalidArgumentException;

/**
 * Representa un error de validación en los datos de una orden.
 */
final class OrdenValidationException extends InvalidArgumentException
{
}

/**
 * Representa una orden de servicio validada del sistema TecnoCell.
 */
final class Orden
{
    public const ESTADOS_VALIDOS = [
        'En Diagnóstico',
        'En Reparación',
        'Listo para Entrega',
        'Entregado',
    ];

    private ?int $id;
    private string $codigoOrden;
    private string $dni;
    private string $nombre;
    private string $telefono;
    private string $tipoEquipo;
    private string $marca;
    private string $modelo;
    private string $falla;
    private string $estado;
    private ?string $costoReparacion;
    private string $fechaRecepcion;
    private string $fechaActualizacion;
    private ?string $fechaEntrega;

    /**
     * Crea una orden y valida sus datos antes de permitir su uso.
     *
     * @param string $codigoOrden Código único con formato ORD-AAAA-NNN.
     * @param string $dni DNI del cliente compuesto por ocho dígitos.
     * @param string $nombre Nombre no vacío del cliente.
     * @param string $telefono Teléfono peruano de nueve dígitos que empieza en 9.
     * @param string $tipoEquipo Tipo de equipo recibido.
     * @param string $marca Marca del equipo.
     * @param string $modelo Modelo del equipo.
     * @param string $falla Descripción de la falla reportada.
     * @param string $estado Estado perteneciente a los valores permitidos.
     * @param string $fechaRecepcion Fecha ISO 8601 de recepción.
     * @param string $fechaActualizacion Fecha ISO 8601 de la última actualización.
     * @param ?int $id Identificador persistido; null antes de guardar la orden.
     * @param ?string $costoReparacion Costo decimal en soles; null si aún no se registra.
     * @param ?string $fechaEntrega Fecha ISO 8601 de entrega; null mientras no se entregue.
     *
     * @throws OrdenValidationException Si algún dato no cumple las reglas del modelo.
     */
    public function __construct(
        string $codigoOrden,
        string $dni,
        string $nombre,
        string $telefono,
        string $tipoEquipo,
        string $marca,
        string $modelo,
        string $falla,
        string $estado,
        string $fechaRecepcion,
        string $fechaActualizacion,
        ?int $id = null,
        ?string $costoReparacion = null,
        ?string $fechaEntrega = null
    ) {
        $this->validarTextoObligatorio('codigo_orden', $codigoOrden);
        $this->validarTextoObligatorio('dni', $dni);
        $this->validarTextoObligatorio('nombre', $nombre);
        $this->validarTextoObligatorio('telefono', $telefono);
        $this->validarTextoObligatorio('tipo_equipo', $tipoEquipo);
        $this->validarTextoObligatorio('marca', $marca);
        $this->validarTextoObligatorio('modelo', $modelo);
        $this->validarTextoObligatorio('falla', $falla);

        if (preg_match('/^ORD-\d{4}-\d{3}$/', $codigoOrden) !== 1) {
            throw new OrdenValidationException('El código de orden debe tener el formato ORD-AAAA-NNN.');
        }

        if (preg_match('/^\d{8}$/', $dni) !== 1) {
            throw new OrdenValidationException('El DNI debe contener exactamente ocho dígitos.');
        }

        if (preg_match('/^9\d{8}$/', $telefono) !== 1) {
            throw new OrdenValidationException('El teléfono debe contener nueve dígitos y empezar en 9.');
        }

        if (!in_array($estado, self::ESTADOS_VALIDOS, true)) {
            throw new OrdenValidationException('El estado de reparación no es válido.');
        }

        if ($id !== null && $id < 1) {
            throw new OrdenValidationException('El identificador de la orden debe ser positivo.');
        }

        $this->validarFechaIso8601('fecha_recepcion', $fechaRecepcion);
        $this->validarFechaIso8601('fecha_actualizacion', $fechaActualizacion);

        if ($costoReparacion !== null && preg_match('/^\d{1,8}(?:\.\d{1,2})?$/', $costoReparacion) !== 1) {
            throw new OrdenValidationException('El costo debe ser un valor no negativo con hasta dos decimales.');
        }

        if ($fechaEntrega !== null) {
            $this->validarFechaIso8601('fecha_entrega', $fechaEntrega);
        }

        if (($estado === 'Entregado') !== ($fechaEntrega !== null)) {
            throw new OrdenValidationException('La fecha de entrega debe existir únicamente cuando el estado es Entregado.');
        }

        $this->id = $id;
        $this->codigoOrden = trim($codigoOrden);
        $this->dni = trim($dni);
        $this->nombre = trim($nombre);
        $this->telefono = trim($telefono);
        $this->tipoEquipo = trim($tipoEquipo);
        $this->marca = trim($marca);
        $this->modelo = trim($modelo);
        $this->falla = trim($falla);
        $this->estado = $estado;
        $this->costoReparacion = $costoReparacion;
        $this->fechaRecepcion = $fechaRecepcion;
        $this->fechaActualizacion = $fechaActualizacion;
        $this->fechaEntrega = $fechaEntrega;
    }

    /**
     * Devuelve los datos de la orden usando los nombres de columna de la base de datos.
     *
     * @return array<string, int|string|null> Datos listos para persistencia o respuesta.
     */
    public function toArray(): array
    {
        return [
            'id' => $this->id,
            'codigo_orden' => $this->codigoOrden,
            'dni' => $this->dni,
            'nombre' => $this->nombre,
            'telefono' => $this->telefono,
            'tipo_equipo' => $this->tipoEquipo,
            'marca' => $this->marca,
            'modelo' => $this->modelo,
            'falla' => $this->falla,
            'estado' => $this->estado,
            'costo_reparacion' => $this->costoReparacion,
            'fecha_recepcion' => $this->fechaRecepcion,
            'fecha_actualizacion' => $this->fechaActualizacion,
            'fecha_entrega' => $this->fechaEntrega,
        ];
    }

    /**
     * Comprueba que un campo de texto obligatorio no esté vacío o compuesto por espacios.
     *
     * @param string $campo Nombre del campo que se valida.
     * @param string $valor Valor recibido para ese campo.
     *
     * @throws OrdenValidationException Si el valor está vacío.
     */
    private function validarTextoObligatorio(string $campo, string $valor): void
    {
        if (trim($valor) === '') {
            throw new OrdenValidationException(sprintf('El campo %s es obligatorio.', $campo));
        }
    }

    /**
     * Comprueba que una fecha sea interpretable como fecha ISO 8601.
     *
     * @param string $campo Nombre del campo de fecha que se valida.
     * @param string $valor Fecha recibida.
     *
     * @throws OrdenValidationException Si el valor no representa una fecha válida.
     */
    private function validarFechaIso8601(string $campo, string $valor): void
    {
        if (preg_match('/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?$/', $valor) !== 1) {
            throw new OrdenValidationException(
                sprintf('El campo %s debe usar el formato ISO 8601.', $campo)
            );
        }

        $normalizedValue = preg_replace('/Z$/', '+00:00', $valor);
        if (!is_string($normalizedValue)) {
            throw new OrdenValidationException(sprintf('El campo %s debe contener una fecha válida.', $campo));
        }

        $format = strpos($normalizedValue, '.') !== false ? '!Y-m-d\TH:i:s.u' : '!Y-m-d\TH:i:s';
        if (preg_match('/[+-]\d{2}:\d{2}$/', $normalizedValue) === 1) {
            $format .= 'P';
        }

        $date = DateTimeImmutable::createFromFormat($format, $normalizedValue);
        $errors = DateTimeImmutable::getLastErrors();

        if ($date === false || ($errors !== false && ($errors['warning_count'] > 0 || $errors['error_count'] > 0))) {
            throw new OrdenValidationException(sprintf('El campo %s debe contener una fecha ISO 8601 válida.', $campo));
        }
    }
}
