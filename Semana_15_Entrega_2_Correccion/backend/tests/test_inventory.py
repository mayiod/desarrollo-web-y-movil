"""Inventory Service: catálogo y reservas atómicas (slice 2)."""
import os
import tempfile

os.environ["INVENTORY_SECRET"] = "test-inventory-secret"
os.environ["INVENTORY_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "inventory.db")

import db_inventory  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import inventory_service  # noqa: E402

SECRETO = {"X-Internal-Secret": "test-inventory-secret"}
USER = {**SECRETO, "X-Authenticated-User": "USR-001", "X-Authenticated-Username": "ana", "X-Authenticated-Roles": "user"}
ADMIN = {**SECRETO, "X-Authenticated-User": "USR-003", "X-Authenticated-Username": "ernesto", "X-Authenticated-Roles": "user,admin"}


def cliente():
    return TestClient(inventory_service.app)


def stock(id_producto: int) -> float:
    with db_inventory.get_conn() as conn:
        return conn.execute("SELECT stock_kg FROM flavors WHERE id = ?", (id_producto,)).fetchone()[0]


def test_catalogo_tiene_11_productos():
    with cliente() as c:
        assert len(c.get("/products", headers=USER).json()["products"]) == 11


def test_acceso_sin_secreto_es_403():
    with cliente() as c:
        assert c.get("/products").status_code == 403


def test_reserva_descuenta_stock_y_calcula_precio_oficial():
    antes = stock(1)
    with cliente() as c:
        r = c.post("/reservations", json={"pedido_id": 101, "items": [{"product_id": 1, "quantity": 2}]}, headers=USER)
    assert r.status_code == 200
    assert r.json()["total"] == 9000
    assert r.json()["lineas"][0]["precio_unitario"] == 4500
    assert stock(1) == antes - 2


def test_reserva_rechazada_no_modifica_stock():
    antes = stock(11)
    with cliente() as c:
        r = c.post("/reservations", json={"pedido_id": 102, "items": [{"product_id": 11, "quantity": 4}]}, headers=USER)
    assert r.status_code == 409
    assert stock(11) == antes


def test_reserva_es_idempotente_por_pedido():
    antes = stock(8)
    body = {"pedido_id": 103, "items": [{"product_id": 8, "quantity": 1}]}
    with cliente() as c:
        primera = c.post("/reservations", json=body, headers=USER)
        segunda = c.post("/reservations", json=body, headers=USER)
    assert primera.status_code == segunda.status_code == 200
    assert primera.json() == segunda.json()
    assert stock(8) == antes - 1


def test_confirmar_y_liberar_reserva():
    antes = stock(3)
    with cliente() as c:
        assert c.post("/reservations", json={"pedido_id": 104, "items": [{"product_id": 3, "quantity": 3}]}, headers=USER).status_code == 200
        assert c.post("/reservations/104/confirm", headers=SECRETO).json()["reservas_consumidas"] == 1
        assert stock(3) == antes - 3
        # Una reserva ya consumida no se libera.
        assert c.post("/reservations/104/release", headers=SECRETO).json()["reservas_liberadas"] == 0
        assert c.post("/reservations", json={"pedido_id": 105, "items": [{"product_id": 3, "quantity": 2}]}, headers=USER).status_code == 200
        assert c.post("/reservations/105/release", headers=SECRETO).json()["reservas_liberadas"] == 1
        assert stock(3) == antes - 3


def test_solo_admin_escribe_catalogo():
    body = {"name": "Vainilla", "category": "helado", "price": 4200}
    with cliente() as c:
        assert c.post("/products", json=body, headers=USER).status_code == 403
        r = c.post("/products", json=body, headers=ADMIN)
        assert r.status_code == 201
        pid = r.json()["id"]
        assert c.put(f"/products/{pid}", json={**body, "price": 4300}, headers=ADMIN).json()["price"] == 4300
        assert c.delete(f"/products/{pid}", headers=ADMIN).status_code == 200
