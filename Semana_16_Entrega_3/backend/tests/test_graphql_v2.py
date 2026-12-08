"""GraphQL: agregación real entre Orders e Inventory (slice 6)."""
import os

os.environ["GRAPHQL_SECRET"] = "test-graphql-secret"
os.environ["ORDERS_SECRET"] = "test-orders-secret"
os.environ["INVENTORY_SECRET"] = "test-inventory-secret"
os.environ["ORDERS_URL"] = "http://orders.test"
os.environ["INVENTORY_URL"] = "http://inventory.test"

import graphql_service  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

SECRETO = {"X-Internal-Secret": "test-graphql-secret"}
IDENTIDAD = {
    "X-Internal-Secret": "test-graphql-secret",
    "X-Authenticated-User": "USR-001",
    "X-Authenticated-Username": "ana",
    "X-Authenticated-Roles": "user",
}
PEDIDO = {
    "id": 7,
    "user_id": "USR-001",
    "total": 5600,
    "estado": "pendiente",
    "items": [{"product_id": 8, "quantity": 2, "unit_price": 2800}],
}
PRODUCTO = {"id": 8, "name": "Paleta de Mango", "price": 2800, "category": "paleta"}


class Respuesta:
    def __init__(self, status_code, datos):
        self.status_code = status_code
        self._datos = datos

    def json(self):
        return self._datos


def test_order_summary_agrega_dos_servicios_independientes(monkeypatch):
    urls = []

    async def falso(method, url, secret, **kwargs):
        urls.append((url, secret, kwargs.get("identity")))
        if "/orders/" in url:
            return Respuesta(200, PEDIDO)
        return Respuesta(200, PRODUCTO)

    monkeypatch.setattr(graphql_service, "call_internal", falso)
    query = """
    query { orderSummary(id: 7) {
        id total estado
        detalles { cantidad product { name price category } }
    } }
    """
    with TestClient(graphql_service.app) as c:
        r = c.post("/graphql", json={"query": query}, headers=IDENTIDAD)
    assert r.status_code == 200
    datos = r.json()["data"]["orderSummary"]
    assert datos["total"] == 5600
    assert datos["detalles"][0]["product"]["name"] == "Paleta de Mango"
    assert any(url.startswith("http://orders.test/") for url, _, _ in urls)
    assert any(url.startswith("http://inventory.test/") for url, _, _ in urls)
    assert {secreto for _, secreto, _ in urls} == {"test-orders-secret", "test-inventory-secret"}


def test_graphql_exige_paso_por_gateway(monkeypatch):
    async def falso(method, url, secret, **kwargs):
        return Respuesta(200, PEDIDO)

    monkeypatch.setattr(graphql_service, "call_internal", falso)
    with TestClient(graphql_service.app) as c:
        r = c.post("/graphql", json={"query": "{ orderSummary(id: 7) { id } }"}, headers={"X-Internal-Secret": "malo"})
    assert r.status_code == 200  # GraphQL responde 200 con errores en el body
    assert "errors" in r.json()


def test_mis_pedidos_agrega_orders_e_inventory_para_el_perfil(monkeypatch):
    llamadas = []

    async def falso(method, url, secret, **kwargs):
        llamadas.append(url)
        if url.endswith("/orders"):
            return Respuesta(200, {"orders": [PEDIDO]})
        if "/products/" in url:
            return Respuesta(200, PRODUCTO)
        return Respuesta(200, PEDIDO)

    monkeypatch.setattr(graphql_service, "call_internal", falso)
    query = "{ misPedidos { id total estado detalles { cantidad product { name } } } }"
    with TestClient(graphql_service.app) as c:
        r = c.post("/graphql", json={"query": query}, headers=IDENTIDAD)
    datos = r.json()["data"]["misPedidos"]
    assert len(datos) == 1
    assert datos[0]["total"] == 5600
    assert datos[0]["detalles"][0]["product"]["name"] == "Paleta de Mango"
    assert any(url.endswith("/orders") for url in llamadas)
    assert any("/products/8" in url for url in llamadas)


def test_identidad_se_propaga_a_los_servicios(monkeypatch):
    identidades = []

    async def falso(method, url, secret, **kwargs):
        identidades.append(kwargs.get("identity"))
        return Respuesta(200, PEDIDO if "/orders/" in url else PRODUCTO)

    monkeypatch.setattr(graphql_service, "call_internal", falso)
    with TestClient(graphql_service.app) as c:
        c.post("/graphql", json={"query": "{ orderSummary(id: 7) { id } }"}, headers=IDENTIDAD)
    assert all(identidad.user_id == "USR-001" for identidad in identidades)
