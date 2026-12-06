"""Analítica: LogSale persiste la venta en su propia base de datos (slice 6)."""
import os
import sys
import tempfile
import types

os.environ["ANALYTICS_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "analytics.db")

# La DLL nativa de grpc está bloqueada en este equipo; se simula la interfaz
# para verificar que el servidor gRPC escribe en SQLite.
grpc = types.ModuleType("grpc")
grpc.server = lambda *a, **k: None
grpc.insecure_channel = lambda *a, **k: None
sys.modules["grpc"] = grpc

pb2 = types.ModuleType("analytics_pb2")


class SaleRequest:
    def __init__(self, order_id=0, total=0):
        self.order_id = order_id
        self.total = total


class SaleResponse:
    def __init__(self, success=True):
        self.success = success


pb2.SaleRequest = SaleRequest
pb2.SaleResponse = SaleResponse
sys.modules["analytics_pb2"] = pb2

pb2_grpc = types.ModuleType("analytics_pb2_grpc")


class AnalyticsServiceServicer:
    pass


pb2_grpc.AnalyticsServiceServicer = AnalyticsServiceServicer
pb2_grpc.add_AnalyticsServiceServicer_to_server = lambda *a, **k: None
sys.modules["analytics_pb2_grpc"] = pb2_grpc

import db_analytics  # noqa: E402

db_analytics.init_db()

import analytics_service  # noqa: E402


def test_log_sale_persiste_la_venta():
    servidor = analytics_service.AnalyticsServicer()
    respuesta = servidor.LogSale(SaleRequest(order_id=42, total=9300), None)
    assert respuesta.success is True
    with db_analytics.get_conn() as conn:
        fila = conn.execute("SELECT pedido_id, total FROM ventas").fetchone()
    assert (fila["pedido_id"], fila["total"]) == (42, 9300)


def test_ventas_sobreviven_a_nueva_conexion():
    import sqlite3

    conn = sqlite3.connect(db_analytics.DB_PATH)
    assert conn.execute("SELECT COUNT(*) FROM ventas").fetchone()[0] == 1
    conn.close()
