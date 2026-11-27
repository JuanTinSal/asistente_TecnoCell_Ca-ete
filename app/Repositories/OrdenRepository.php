<?php
declare(strict_types=1);

namespace TecnoCell\Repositories;

use PDO;
use PDOException;
use RuntimeException;
use TecnoCell\Models\Orden;
use TecnoCell\Models\OrdenValidationException;

/**
 * Representa un error al consultar o guardar órdenes en la base de datos.
 */
final class OrdenRepositoryException extends RuntimeException
{
}

/**
 * Ejecuta consultas preparadas para persistir y recuperar órdenes en MySQL.
 */
final class OrdenRepository
{
    private PDO $conexion;

    /**
     * Recibe la conexión PDO que usará el repositorio.
     *
     * @param PDO $conexion Conexión activa a la base de datos MySQL.
     */
    public function __construct(PDO $conexion)
    {
        $this->conexion = $conexion;
    }

    /**
     * Inserta una orden y devuelve el modelo con su identificador persistido.
     *
     * @param Orden $orden Orden validada que se guardará.
     *
     * @return Orden Orden guardada con su identificador interno.
     *
     * @throws OrdenRepositoryException Si falla la inserción o no se obtiene el identificador.
     */
    public function crear(Orden $orden): Orden
    {
        $datos = $orden->toArray();
        $consulta = <<<'SQL'
            INSERT INTO ordenes (
                codigo_orden, dni, nombre, telefono, tipo_equipo, marca, modelo,
                falla, estado, costo_reparacion, fecha_recepcion,
                fecha_actualizacion, fecha_entrega
            ) VALUES (
                :codigo_orden, :dni, :nombre, :telefono, :tipo_equipo, :marca, :modelo,
                :falla, :estado, :costo_reparacion, :fecha_recepcion,
                :fecha_actualizacion, :fecha_entrega
            )
            SQL;

        try {
            $sentencia = $this->conexion->prepare($consulta);
            $sentencia->execute([
                'codigo_orden' => $datos['codigo_orden'],
                'dni' => $datos['dni'],
                'nombre' => $datos['nombre'],
                'telefono' => $datos['telefono'],
                'tipo_equipo' => $datos['tipo_equipo'],
                'marca' => $datos['marca'],
                'modelo' => $datos['modelo'],
                'falla' => $datos['falla'],
                'estado' => $datos['estado'],
                'costo_reparacion' => $datos['costo_reparacion'],
                'fecha_recepcion' => $datos['fecha_recepcion'],
                'fecha_actualizacion' => $datos['fecha_actualizacion'],
                'fecha_entrega' => $datos['fecha_entrega'],
            ]);

            $id = $this->conexion->lastInsertId();
            if ($id === false || !ctype_digit($id) || (int) $id < 1) {
                throw new OrdenRepositoryException('No se pudo obtener el identificador de la orden guardada.');
            }

            return $this->conIdentificador($datos, (int) $id);
        } catch (PDOException $exception) {
            throw new OrdenRepositoryException(
                'No se pudo guardar la orden en la base de datos.',
                0,
                $exception
            );
        }
    }

    /**
     * Busca una orden usando su código único.
     *
     * @param string $codigoOrden Código de orden que se desea consultar.
     *
     * @return ?Orden La orden encontrada o null si no existe.
     *
     * @throws OrdenRepositoryException Si falla la consulta.
     */
    public function buscarPorCodigo(string $codigoOrden): ?Orden
    {
        try {
            $sentencia = $this->conexion->prepare(
                'SELECT * FROM ordenes WHERE codigo_orden = :codigo_orden LIMIT 1'
            );
            $sentencia->execute(['codigo_orden' => $codigoOrden]);
            $fila = $sentencia->fetch();

            return is_array($fila) ? $this->desdeFila($fila) : null;
        } catch (PDOException $exception) {
            throw new OrdenRepositoryException(
                'No se pudo consultar la orden en la base de datos.',
                0,
                $exception
            );
        }
    }

    /**
     * Lista las órdenes, opcionalmente filtradas por un estado permitido.
     *
     * @param ?string $estado Estado por el que se filtra; null solicita todos.
     *
     * @return array<int, Orden> Órdenes encontradas.
     *
     * @throws OrdenValidationException Si el estado solicitado no es válido.
     * @throws OrdenRepositoryException Si falla la consulta.
     */
    public function listar(?string $estado = null): array
    {
        if ($estado !== null && !in_array($estado, Orden::ESTADOS_VALIDOS, true)) {
            throw new OrdenValidationException('El estado de reparación no es válido.');
        }

        try {
            if ($estado === null) {
                $sentencia = $this->conexion->prepare(
                    'SELECT * FROM ordenes ORDER BY fecha_recepcion DESC, id DESC'
                );
                $sentencia->execute();
            } else {
                $sentencia = $this->conexion->prepare(
                    'SELECT * FROM ordenes WHERE estado = :estado ORDER BY fecha_recepcion DESC, id DESC'
                );
                $sentencia->execute(['estado' => $estado]);
            }

            $filas = $sentencia->fetchAll();
            $ordenes = [];

            foreach ($filas as $fila) {
                if (!is_array($fila)) {
                    throw new OrdenRepositoryException('La base de datos devolvió una fila de orden no válida.');
                }

                $ordenes[] = $this->desdeFila($fila);
            }

            return $ordenes;
        } catch (PDOException $exception) {
            throw new OrdenRepositoryException(
                'No se pudo listar las órdenes de la base de datos.',
                0,
                $exception
            );
        }
    }

    /**
     * Actualiza el estado, el costo y las fechas de una orden ya existente.
     *
     * @param Orden $orden Orden validada con los nuevos datos.
     *
     * @return bool true si la orden existe, false si no se encontró.
     *
     * @throws OrdenRepositoryException Si falla la actualización o la comprobación de existencia.
     */
    public function actualizar(Orden $orden): bool
    {
        $datos = $orden->toArray();
        $consulta = <<<'SQL'
            UPDATE ordenes
            SET estado = :estado,
                costo_reparacion = :costo_reparacion,
                fecha_actualizacion = :fecha_actualizacion,
                fecha_entrega = :fecha_entrega
            WHERE codigo_orden = :codigo_orden
            SQL;

        try {
            $sentencia = $this->conexion->prepare($consulta);
            $sentencia->execute([
                'estado' => $datos['estado'],
                'costo_reparacion' => $datos['costo_reparacion'],
                'fecha_actualizacion' => $datos['fecha_actualizacion'],
                'fecha_entrega' => $datos['fecha_entrega'],
                'codigo_orden' => $datos['codigo_orden'],
            ]);

            if ($sentencia->rowCount() > 0) {
                return true;
            }

            $comprobacion = $this->conexion->prepare(
                'SELECT 1 FROM ordenes WHERE codigo_orden = :codigo_orden LIMIT 1'
            );
            $comprobacion->execute(['codigo_orden' => $datos['codigo_orden']]);

            return $comprobacion->fetchColumn() !== false;
        } catch (PDOException $exception) {
            throw new OrdenRepositoryException(
                'No se pudo actualizar la orden en la base de datos.',
                0,
                $exception
            );
        }
    }

    /**
     * Construye un modelo persistido a partir de los datos ya validados por MySQL.
     *
     * @param array<string, mixed> $datos Datos de la orden obtenidos de la base.
     *
     * @return Orden Orden reconstruida.
     */
    private function desdeFila(array $datos): Orden
    {
        return new Orden(
            (string) $datos['codigo_orden'],
            (string) $datos['dni'],
            (string) $datos['nombre'],
            (string) $datos['telefono'],
            (string) $datos['tipo_equipo'],
            (string) $datos['marca'],
            (string) $datos['modelo'],
            (string) $datos['falla'],
            (string) $datos['estado'],
            (string) $datos['fecha_recepcion'],
            (string) $datos['fecha_actualizacion'],
            (int) $datos['id'],
            $datos['costo_reparacion'] === null ? null : (string) $datos['costo_reparacion'],
            $datos['fecha_entrega'] === null ? null : (string) $datos['fecha_entrega']
        );
    }

    /**
     * Reconstruye una orden con el identificador asignado al insertarla.
     *
     * @param array<string, int|string|null> $datos Datos de la orden recién insertada.
     * @param int $id Identificador generado por MySQL.
     *
     * @return Orden Modelo con identificador persistido.
     */
    private function conIdentificador(array $datos, int $id): Orden
    {
        return new Orden(
            (string) $datos['codigo_orden'],
            (string) $datos['dni'],
            (string) $datos['nombre'],
            (string) $datos['telefono'],
            (string) $datos['tipo_equipo'],
            (string) $datos['marca'],
            (string) $datos['modelo'],
            (string) $datos['falla'],
            (string) $datos['estado'],
            (string) $datos['fecha_recepcion'],
            (string) $datos['fecha_actualizacion'],
            $id,
            $datos['costo_reparacion'] === null ? null : (string) $datos['costo_reparacion'],
            $datos['fecha_entrega'] === null ? null : (string) $datos['fecha_entrega']
        );
    }
}
