"""Orders Service: precios oficiales, propiedad y compensación (slice 3)."""
import os
import tempfile

os.environ["ORDERS_SECRET"] = "test-orders-secret"
os.environ["ORDERS_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "orders.db")
os.environ["INVENTORY_SECRET"] = "test-inventory-secret"
os.environ["INVENTORY_URL"] = "http://inventory.test"

import db_orders  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import orders_service  # noqa: E402

SECRETO = {"X-Internal-Secret": "test-orders-secret"}
USER = {**SECRETO, "X-Authenticated-User": "USR-001", "X-Authenticated-Username": "ana", "X-Authenticated-Roles": "user"}
ADMIN = {**SECRETO, "X-Authenticated-User": "USR-003", "X-Authenticated-Username": "ernesto", "X-Authenticated-Roles": "user,admin"}


class Respuesta:
    def __init__(self, status_code, datos):
        self.status_code = status_code
        self._datos = datos

    def json(self):
        return self._datos


LINEAS = [{"flavor_id": 8, "cantidad": 2, "precio_unitario": 2800}]


def cliente():
    return TestClient(orders_service.app)


def total_pedidos():
    with db_orders.get_conn() as conn:
        return conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0]


def inventario_ok(monkeypatch):
    async def falso(method, url, secret, **kwargs):
        return Respuesta(200, {"pedido_id": kwargs["json"]["pedido_id"], "lineas": LINEAS, "total": 5600})

    monkeypatch.setattr(orders_service, "call_internal", falso)


def test_usuario_ve_solo_sus_pedidos_y_admin_todos():
    with cliente() as c:
        assert len(c.get("/orders", headers=USER).json()["orders"]) == 1
        assert len(c.get("/orders", headers=ADMIN).json()["orders"]) == 3
        assert c.get("/orders/2", headers=USER).status_code == 404
        assert c.get("/orders/2", headers=ADMIN).status_code == 200


def test_crear_pedido_usa_precio_de_inventory(monkeypatch):
    inventario_ok(monkeypatch)
    with cliente() as c:
        r = c.post("/orders", json={"items": [{"product_id": 8, "quantity": 2}]}, headers=USER)
    assert r.status_code == 201
    assert r.json()["total"] == 5600
    assert r.json()["user_id"] == "USR-001"


def test_pedido_rechazado_por_stock_no_queda_registro(monkeypatch):
    async def sin_stock(method, url, secret, **kwargs):
        return Respuesta(409, {"detail": "Stock insuficiente"})

    monkeypatch.setattr(orders_service, "call_internal", sin_stock)
    antes = total_pedidos()
    with cliente() as c:
        r = c.post("/orders", json={"items": [{"product_id": 11, "quantity": 9}]}, headers=USER)
    assert r.status_code == 409
    assert total_pedidos() == antes


def test_inventory_caido_no_deja_pedido_huerfano(monkeypatch):
    async def caido(method, url, secret, **kwargs):
        raise orders_service.httpx.ConnectError("sin conexión")

    monkeypatch.setattr(orders_service, "call_internal", caido)
    antes = total_pedidos()
    with cliente() as c:
        r = c.post("/orders", json={"items": [{"product_id": 1, "quantity": 1}]}, headers=USER)
    assert r.status_code == 502
    assert total_pedidos() == antes


def test_confirmar_consuma_reserva_y_cambia_estado(monkeypatch):
    llamadas = []

    async def falso(method, url, secret, **kwargs):
        llamadas.append(url)
        return Respuesta(200, {"reservas_consumidas": 1})

    monkeypatch.setattr(orders_service, "call_internal", falso)
    with cliente() as c:
        r = c.post("/orders/2/confirm", headers=SECRETO)
    assert r.status_code == 200
    assert r.json()["estado"] == "pagado"
    assert any(url.endswith("/reservations/2/confirm") for url in llamadas)


def test_cancelar_devuelve_stock_y_cambia_estado(monkeypatch):
    llamadas = []

    async def falso(method, url, secret, **kwargs):
        llamadas.append(url)
        return Respuesta(200, {"reservas_liberadas": 1})

    monkeypatch.setattr(orders_service, "call_internal", falso)
    with cliente() as c:
        r = c.post("/orders/2/cancel", headers=SECRETO)
    assert r.status_code == 200
    assert any(url.endswith("/reservations/2/release") for url in llamadas)
    with db_orders.get_conn() as conn:
        assert db_orders.obtener(conn, 2)["estado"] == "cancelado"
