import asyncio
import importlib
import os
import time
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

os.environ["PYTHON_DOTENV_DISABLED"] = "1"
os.environ["GEMINI_API_KEY"] = "test-only-key"
os.environ["MODELO"] = "test-model"
os.environ["AGENT_API_TOKEN"] = "a" * 64

servicio = importlib.import_module("agente.agente")


class AgenteSeguridadTests(unittest.TestCase):
    def setUp(self):
        servicio.historiales.clear()
        servicio.historiales_publicos.clear()
        servicio.solicitudes_publicas_por_ip.clear()
        self.client_context = TestClient(servicio.app)
        self.client = self.client_context.__enter__()
        self.fake_responder = AsyncMock(return_value="Respuesta de prueba.")
        self.responder_patch = patch.object(servicio, "responder", new=self.fake_responder)
        self.responder_patch.start()
        self.headers = {"X-Agent-Token": "a" * 64}

    def tearDown(self):
        self.responder_patch.stop()
        self.client_context.__exit__(None, None, None)
        servicio.historiales.clear()
        servicio.historiales_publicos.clear()
        servicio.solicitudes_publicas_por_ip.clear()

    def test_chat_requires_proxy_token(self):
        payload = {"sesion": "s" * 32, "mensaje": "Consulta de prueba"}

        self.assertEqual(self.client.post("/chat", json=payload).status_code, 401)
        self.assertEqual(self.client.post("/chat/public", json=payload).status_code, 401)
        self.assertEqual(
            self.client.post(
                "/chat",
                json=payload,
                headers={"X-Agent-Token": "token-incorrecto"},
            ).status_code,
            401,
        )
        self.fake_responder.assert_not_awaited()

    def test_public_chat_responds_without_mcp_tools(self):
        generate_content = AsyncMock(return_value=SimpleNamespace(text="Atendemos reparación y mantenimiento."))
        fake_client = SimpleNamespace(
            aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
        )
        with patch.object(
            servicio,
            "obtener_cliente_y_modelo",
            return_value=(fake_client, "test-model"),
        ):
            response = self.client.post(
                "/chat/public",
                json={"sesion": "p" * 32, "mensaje": "¿Qué servicios ofrecen?"},
                headers={**self.headers, "X-Client-IP": "192.0.2.10"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"respuesta": "Atendemos reparación y mantenimiento."})
        config = generate_content.await_args.kwargs["config"]
        self.assertFalse(config.tools)
        self.fake_responder.assert_not_awaited()

    def test_public_chat_limits_requests_to_ten_per_ip_per_minute(self):
        generate_content = AsyncMock(return_value=SimpleNamespace(text="Respuesta general."))
        fake_client = SimpleNamespace(
            aio=SimpleNamespace(models=SimpleNamespace(generate_content=generate_content))
        )
        with patch.object(
            servicio,
            "obtener_cliente_y_modelo",
            return_value=(fake_client, "test-model"),
        ):
            for index in range(servicio.LIMITE_PUBLICO_POR_MINUTO):
                response = self.client.post(
                    "/chat/public",
                    json={"sesion": "p" * 32, "mensaje": f"Consulta general {index}"},
                    headers={**self.headers, "X-Client-IP": "192.0.2.11"},
                )
                self.assertEqual(response.status_code, 200)

            limited_response = self.client.post(
                "/chat/public",
                json={"sesion": "p" * 32, "mensaje": "Consulta adicional"},
                headers={**self.headers, "X-Client-IP": "192.0.2.11"},
            )

        self.assertEqual(limited_response.status_code, 429)
        self.assertEqual(generate_content.await_count, servicio.LIMITE_PUBLICO_POR_MINUTO)

    def test_public_chat_limit_is_independent_per_ip(self):
        fake_client = SimpleNamespace(
            aio=SimpleNamespace(
                models=SimpleNamespace(
                    generate_content=AsyncMock(return_value=SimpleNamespace(text="Respuesta general."))
                )
            )
        )
        with patch.object(
            servicio,
            "obtener_cliente_y_modelo",
            return_value=(fake_client, "test-model"),
        ):
            for _ in range(servicio.LIMITE_PUBLICO_POR_MINUTO):
                self.client.post(
                    "/chat/public",
                    json={"sesion": "p" * 32, "mensaje": "Consulta general"},
                    headers={**self.headers, "X-Client-IP": "192.0.2.12"},
                )
            response = self.client.post(
                "/chat/public",
                json={"sesion": "q" * 32, "mensaje": "Consulta desde otra IP"},
                headers={**self.headers, "X-Client-IP": "192.0.2.13"},
            )

        self.assertEqual(response.status_code, 200)

    def test_chat_rejects_unconfigured_proxy_token(self):
        payload = {"sesion": "s" * 32, "mensaje": "Consulta de prueba"}
        with patch.dict(os.environ, {"AGENT_API_TOKEN": ""}):
            response = self.client.post(
                "/chat",
                json=payload,
                headers=self.headers,
            )

        self.assertEqual(response.status_code, 503)

    def test_chat_rejects_missing_gemini_configuration(self):
        payload = {"sesion": "s" * 32, "mensaje": "Consulta de prueba"}
        with patch.dict(os.environ, {"GEMINI_API_KEY": "", "MODELO": ""}):
            response = self.client.post(
                "/chat",
                json=payload,
                headers=self.headers,
            )

        self.assertEqual(response.status_code, 503)
        self.fake_responder.assert_not_awaited()

    def test_health_reports_configuration_presence_without_values(self):
        variables = {
            "GEMINI_API_KEY": "test-only-key",
            "MODELO": "test-model",
            "AGENT_API_TOKEN": "b" * 64,
            "DB_HOST": "localhost",
            "DB_USER": "test-user",
            "DB_PASSWORD": "",
            "DB_NAME": "test-database",
        }
        with patch.dict(os.environ, variables):
            response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["estado"], "listo")
        self.assertTrue(all(response.json()["variables_configuradas"].values()))
        self.assertNotIn("test-only-key", response.text)
        self.assertNotIn("b" * 64, response.text)

    def test_mcp_error_payload_is_not_treated_as_verified_data(self):
        self.assertTrue(servicio.respuesta_mcp_es_error('{"error":"consulta fallida"}'))
        self.assertFalse(servicio.respuesta_mcp_es_error('{"estado":"En Reparación"}'))
        self.assertFalse(servicio.respuesta_mcp_es_error("texto no JSON"))

    def test_chat_enforces_session_and_message_lengths(self):
        with self.subTest("short session"):
            response = self.client.post(
                "/chat",
                json={"sesion": "s" * 31, "mensaje": "Consulta"},
                headers=self.headers,
            )
            self.assertEqual(response.status_code, 422)

        with self.subTest("long message"):
            response = self.client.post(
                "/chat",
                json={"sesion": "s" * 32, "mensaje": "x" * 501},
                headers=self.headers,
            )
            self.assertEqual(response.status_code, 422)

        with self.subTest("blank message"):
            response = self.client.post(
                "/chat",
                json={"sesion": "s" * 32, "mensaje": "   "},
                headers=self.headers,
            )
            self.assertEqual(response.status_code, 422)

    def test_history_expires_and_is_capped(self):
        session_id = "s" * 32
        servicio.historiales["stale"] = (
            time.monotonic() - servicio.RETENCION_HISTORIAL_SEGUNDOS - 1,
            [],
        )

        for index in range(7):
            response = self.client.post(
                "/chat",
                json={"sesion": session_id, "mensaje": "Consulta " + str(index)},
                headers=self.headers,
            )
            self.assertEqual(response.status_code, 200)

        self.assertNotIn("stale", servicio.historiales)
        self.assertEqual(
            len(servicio.historiales[session_id][1]),
            servicio.MAX_MENSAJES_HISTORIAL,
        )

    def test_request_timeout_returns_generic_response(self):
        with patch.object(
            servicio,
            "responder",
            new=AsyncMock(side_effect=asyncio.TimeoutError),
        ):
            response = self.client.post(
                "/chat",
                json={"sesion": "s" * 32, "mensaje": "Consulta"},
                headers=self.headers,
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["respuesta"], "La consulta tardó demasiado. Intente nuevamente.")


if __name__ == "__main__":
    unittest.main()
