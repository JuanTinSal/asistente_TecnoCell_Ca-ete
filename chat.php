<?php
declare(strict_types=1);

require_once __DIR__ . '/config/auth.php';
require_once __DIR__ . '/config/chat_proxy.php';

tc_start_session();
if (tc_current_staff() === null) {
    tc_chat_json_response(401, ['error' => 'Inicia sesión como personal autorizado.']);
}

if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'POST') {
    header('Allow: POST');
    tc_chat_json_response(405, ['error' => 'Método no permitido.']);
}

$csrfHeader = $_SERVER['HTTP_X_CSRF_TOKEN'] ?? null;
if (!tc_valid_csrf(is_string($csrfHeader) ? $csrfHeader : null)) {
    tc_chat_json_response(403, ['error' => 'La sesión venció. Recarga la página e inténtalo nuevamente.']);
}

$request = json_decode((string) file_get_contents('php://input'), true);
if (!is_array($request)) {
    tc_chat_json_response(400, ['error' => 'La solicitud debe ser JSON válido.']);
}

$session = $request['sesion'] ?? null;
$message = $request['mensaje'] ?? null;
$expectedSession = tc_chat_session();
if (
    !is_string($session)
    || !hash_equals($expectedSession, $session)
    || !is_string($message)
) {
    tc_chat_json_response(400, ['error' => 'La solicitud no contiene los datos requeridos.']);
}

$message = trim($message);
$characterCount = preg_match_all('/./us', $message, $characters);
if ($message === '' || $characterCount === false) {
    tc_chat_json_response(422, ['error' => 'Escribe un mensaje válido.']);
}
if ($characterCount > 500) {
    tc_chat_json_response(422, ['error' => 'El mensaje no puede superar los 500 caracteres.']);
}

tc_chat_forward('staff', $session, $message);