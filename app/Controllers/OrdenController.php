<?php
declare(strict_types=1);

namespace TecnoCell\Controllers;

use RuntimeException;
use TecnoCell\Models\OrdenValidationException;
use TecnoCell\Repositories\OrdenRepositoryException;
use TecnoCell\Services\OrdenService;
use TecnoCell\Services\OrdenServiceException;

/**
 * Representa una solicitud de órdenes que no cumple el contrato esperado.
 */
final class OrdenControllerException extends RuntimeException
{
}

/**
 * Representa una solicitud de escritura sin un token CSRF válido.
 */
final class CsrfValidationException extends RuntimeException
{
}

/**
 * Coordina las solicitudes de órdenes con el servicio y devuelve respuestas para la API.
 */
final class OrdenController
{
    private OrdenService $servicio;

    /**
     * Recibe el servicio que aplica las reglas de negocio de las órdenes.
     *
     * @param OrdenService $servicio Servicio de órdenes configurado.
     */
    public function __construct(OrdenService $servicio)
    {
        $this->servicio = $servicio;
    }

    /**
     * Registra una orden a partir de los campos de la solicitud.
     *
     * @param array<string, mixed> $datos Datos recibidos del formulario o cuerpo JSON.
     * @param ?string $tokenCsrf Token enviado por el cliente.
     *
     * @return array{status: int, body: array<string, mixed>} Respuesta HTTP y cuerpo JSON.
     */
    public function crear(array $datos, ?string $tokenCsrf): array
    {
        try {
            $this->validarCsrf($tokenCsrf);
            $orden = $this->servicio->crear(
                $this->campoObligatorio($datos, 'dni'),
                $this->campoObligatorio($datos, 'nombre'),
                $this->campoObligatorio($datos, 'telefono'),
                $this->campoObligatorio($datos, 'tipo_equipo'),
                $this->campoObligatorio($datos, 'marca'),
                $this->campoObligatorio($datos, 'modelo'),
                $this->campoObligatorio($datos, 'falla')
            );
            $resultado = $orden->toArray();

            return $this->respuesta(201, [
                'codigo_orden' => $resultado['codigo_orden'],
                'estado' => $resultado['estado'],
            ]);
        } catch (CsrfValidationException $exception) {
            return $this->respuesta(403, ['error' => $exception->getMessage()]);
        } catch (OrdenControllerException $exception) {
            return $this->respuesta(422, ['error' => $exception->getMessage()]);
        } catch (OrdenValidationException $exception) {
            return $this->respuesta(422, ['error' => $exception->getMessage()]);
        } catch (OrdenRepositoryException $exception) {
            return $this->errorInterno('crear orden', $exception);
        } catch (OrdenServiceException $exception) {
            return $this->respuesta(409, ['error' => $exception->getMessage()]);
        }
    }

    /**
     * Devuelve las órdenes registradas, aplicando un filtro opcional por estado.
     *
     * @param ?string $estado Estado permitido que se usará como filtro.
     *
     * @return array{status: int, body: array<string, mixed>} Respuesta HTTP y cuerpo JSON.
     */
    public function listar(?string $estado = null): array
    {
        try {
            $ordenes = $this->servicio->listar($estado);
            $resultados = [];

            foreach ($ordenes as $orden) {
                $datos = $orden->toArray();
                $resultados[] = [
                    'codigo_orden' => $datos['codigo_orden'],
                    'nombre' => $datos['nombre'],
                    'tipo_equipo' => $datos['tipo_equipo'],
                    'marca' => $datos['marca'],
                    'modelo' => $datos['modelo'],
                    'estado' => $datos['estado'],
                ];
            }

            return $this->respuesta(200, ['ordenes' => $resultados]);
        } catch (OrdenValidationException $exception) {
            return $this->respuesta(422, ['error' => $exception->getMessage()]);
        } catch (OrdenRepositoryException $exception) {
            return $this->errorInterno('listar órdenes', $exception);
        }
    }

    /**
     * Actualiza el estado y/o costo de una orden identificada por su código.
     *
     * @param string $codigoOrden Código de la orden que se actualizará.
     * @param array<string, mixed> $datos Campos de actualización recibidos.
     * @param ?string $tokenCsrf Token enviado por el cliente.
     *
     * @return array{status: int, body: array<string, mixed>} Respuesta HTTP y cuerpo JSON.
     */
    public function actualizar(string $codigoOrden, array $datos, ?string $tokenCsrf): array
    {
        try {
            $this->validarCsrf($tokenCsrf);

            $estado = $datos['estado'] ?? null;
            $costo = $datos['costo_reparacion'] ?? null;

            if ($estado !== null && !is_string($estado)) {
                throw new OrdenControllerException('El estado debe enviarse como texto.');
            }

            if ($costo !== null && !is_string($costo)) {
                throw new OrdenControllerException('El costo debe enviarse como texto decimal.');
            }

            if ($estado === null && $costo === null) {
                throw new OrdenControllerException('Indica un estado o un costo para actualizar la orden.');
            }

            $orden = $this->servicio->actualizar($codigoOrden, $estado, $costo);
            $resultado = $orden->toArray();

            return $this->respuesta(200, [
                'codigo_orden' => $resultado['codigo_orden'],
                'estado' => $resultado['estado'],
                'costo_reparacion' => $resultado['costo_reparacion'],
                'fecha_actualizacion' => $resultado['fecha_actualizacion'],
                'fecha_entrega' => $resultado['fecha_entrega'],
            ]);
        } catch (CsrfValidationException $exception) {
            return $this->respuesta(403, ['error' => $exception->getMessage()]);
        } catch (OrdenControllerException $exception) {
            return $this->respuesta(422, ['error' => $exception->getMessage()]);
        } catch (OrdenValidationException $exception) {
            return $this->respuesta(422, ['error' => $exception->getMessage()]);
        } catch (OrdenRepositoryException $exception) {
            return $this->errorInterno('actualizar orden', $exception);
        } catch (OrdenServiceException $exception) {
            $estadoHttp = $this->esOrdenNoEncontrada($exception) ? 404 : 409;

            return $this->respuesta($estadoHttp, ['error' => $exception->getMessage()]);
        }
    }

    /**
     * Comprueba el token de sesión para impedir solicitudes de escritura no autorizadas.
     *
     * @param ?string $tokenCsrf Token recibido en la solicitud.
     *
     * @throws CsrfValidationException Si la sesión o el token no son válidos.
     */
    private function validarCsrf(?string $tokenCsrf): void
    {
        if (
            session_status() !== PHP_SESSION_ACTIVE
            || !isset($_SESSION['csrf_token'])
            || !is_string($_SESSION['csrf_token'])
            || $tokenCsrf === null
            || !hash_equals($_SESSION['csrf_token'], $tokenCsrf)
        ) {
            throw new CsrfValidationException('La sesión de seguridad venció; vuelve a cargar el formulario.');
        }
    }

    /**
     * Obtiene un campo obligatorio y comprueba que se haya enviado como texto.
     *
     * @param array<string, mixed> $datos Campos recibidos de la solicitud.
     * @param string $nombre Nombre del campo esperado.
     *
     * @return string Valor textual del campo.
     *
     * @throws OrdenControllerException Si el campo falta o no es texto.
     */
    private function campoObligatorio(array $datos, string $nombre): string
    {
        if (!array_key_exists($nombre, $datos) || !is_string($datos[$nombre])) {
            throw new OrdenControllerException(sprintf('El campo %s es obligatorio y debe ser texto.', $nombre));
        }

        return $datos[$nombre];
    }

    /**
     * Identifica los errores de negocio que corresponden a un recurso no encontrado.
     *
     * @param OrdenServiceException $exception Error producido por el servicio.
     *
     * @return bool true si el servicio informó que la orden no existe.
     */
    private function esOrdenNoEncontrada(OrdenServiceException $exception): bool
    {
        return in_array($exception->getMessage(), [
            'No se encontró la orden solicitada.',
            'No se encontró la orden al guardar la actualización.',
        ], true);
    }

    /**
     * Registra un error interno y devuelve un mensaje seguro para el cliente.
     *
     * @param string $operacion Operación que falló.
     * @param OrdenRepositoryException $exception Excepción de persistencia capturada.
     *
     * @return array{status: int, body: array<string, mixed>} Respuesta HTTP 500.
     */
    private function errorInterno(string $operacion, OrdenRepositoryException $exception): array
    {
        error_log(sprintf('Error al %s: %s', $operacion, $exception->getMessage()));

        return $this->respuesta(500, [
            'error' => 'No se pudo completar la operación. Intenta nuevamente más tarde.',
        ]);
    }

    /**
     * Construye una respuesta uniforme para que el punto de entrada la convierta a JSON.
     *
     * @param int $estadoHttp Código de estado HTTP.
     * @param array<string, mixed> $cuerpo Datos de respuesta.
     *
     * @return array{status: int, body: array<string, mixed>} Respuesta preparada.
     */
    private function respuesta(int $estadoHttp, array $cuerpo): array
    {
        return [
            'status' => $estadoHttp,
            'body' => $cuerpo,
        ];
    }
}
