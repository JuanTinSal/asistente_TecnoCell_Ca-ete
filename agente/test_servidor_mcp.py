import json
import unittest
from unittest.mock import Mock, patch

from agente import servidor_mcp


class ServidorMcpTests(unittest.TestCase):
    def consultar_con_fila(self, herramienta, fila, *args):
        conexion = Mock()
        cursor = Mock()
        conexion.cursor.return_value = cursor
        cursor.fetchone.return_value = fila

        with patch.object(servidor_mcp, "conectar_bd", return_value=conexion):
            resultado = json.loads(herramienta(*args))

        consulta, parametros = cursor.execute.call_args.args
        self.assertIn("SELECT", consulta.upper())
        self.assertIn("LIMIT", consulta.upper())
        self.assertNotIn("SELECT *", consulta.upper())
        return resultado, parametros, cursor, conexion

    def test_consultar_estado_usa_codigo_parametrizado(self):
        resultado, parametros, cursor, conexion = self.consultar_con_fila(
            servidor_mcp.consultar_estado_reparacion,
            ("En Reparación",),
            "ORD-2026-001",
        )

        self.assertEqual(parametros, ("ORD-2026-001",))
        self.assertEqual(resultado["estado"], "En Reparación")
        cursor.close.assert_called_once()
        conexion.close.assert_called_once()

    def test_consultar_costo_devuelve_costo_estimado(self):
        resultado, parametros, _, _ = self.consultar_con_fila(
            servidor_mcp.consultar_costo_reparacion,
            ("125.50",),
            "ORD-2026-001",
        )

        self.assertEqual(parametros, ("ORD-2026-001",))
        self.assertEqual(resultado["costo_estimado"], "125.50")

    def test_contar_equipos_devuelve_total(self):
        resultado, parametros, _, _ = self.consultar_con_fila(
            servidor_mcp.contar_equipos_registrados,
            (20,),
        )

        self.assertEqual(parametros, ())
        self.assertEqual(resultado["total_equipos"], 20)

    def test_reparaciones_pendientes_excluye_entregadas(self):
        resultado, parametros, _, _ = self.consultar_con_fila(
            servidor_mcp.contar_reparaciones_pendientes,
            (15,),
        )

        self.assertEqual(parametros, ("Entregado",))
        self.assertEqual(resultado["total_reparaciones_pendientes"], 15)
        self.assertEqual(resultado["criterio"], "estado distinto de Entregado")

    def test_codigo_de_orden_vacio_no_consulta(self):
        with patch.object(servidor_mcp, "conectar_bd") as conectar:
            resultado = json.loads(servidor_mcp.consultar_costo_reparacion("  "))

        self.assertIn("error", resultado)
        conectar.assert_not_called()


if __name__ == "__main__":
    unittest.main()
