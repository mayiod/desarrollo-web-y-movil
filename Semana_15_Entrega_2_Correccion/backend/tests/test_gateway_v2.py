"""Gateway: secretos por servicio, enrutamiento y propagación de identidad."""
import json
import os
import tempfile

os.environ["VAULT_TOKEN"] = "test-vault-token"
os.environ["CLIENTS_URL"] = "http://clients.test"
os.environ["INVENTORY_URL"] = "http://inventory.test"
os.environ["ORDERS_URL"] = "http://orders.test"
os.environ["PAYMENTS_URL"] = "http://payments.test"
os.environ["GRAPHQL_URL"] = "http://graphql.test/graphql"
os.environ["INVENTORY_SECRET"] = "test-inventory-secret"
os.environ["ORDERS_SECRET"] = "test-orders-secret"
os.environ["PAYMENTS_SECRET"] = "test-payments-secret"
os.environ["PROVIDER_SECRET"] = "test-provider-secret"
os.environ["INVENTORY_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "inventory.db")
os.environ["ORDERS_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "orders.db")

import gateway  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

SECRETOS = {
    "clients_secret": "test-clients-secret",
    "inventory_secret": "test-inventory-secret",
    "orders_secret": "test-orders-secret",
    "payments_secret": "test-payments-secret",
    "graphql_secret": "test-graphql-secret",
}
IDENTIDAD = {"active": True, "user_id": "USR-001", "username": "ana", "roles": ["user"]}
ADMIN = {"active": True, "user_id": "USR-003", "username": "ernesto", "roles": ["user", "admin"]}
LLAMADAS = []


class Respuesta:
    def __init__(self, status_code, datos=None, content=None):
        self.status_code = status_code
        self._datos = datos or {}
        self.content = content or json.dumps(self._datos).encode()
        self.headers = {"content-type": "application/json"}

    def json(self):
        return self._datos


class ClienteFalso:
    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def request(self, method, url, json=None, headers=None, params=None, content=None):
        LLAMADAS.append({"method": method, "url": url, "headers": dict(headers or {})})
        if url.endswith("/introspect"):
            return Respuesta(200, IDENTIDAD)
        if url.endswith("/login"):
            return Respuesta(200, {"access_token": "token-de-prueba", "expires_in": 900})
        if url.endswith("/logout"):
            return Respuesta(200, {"message": "Sesión cerrada"})
        return Respuesta(200, {"ok": True})


def cliente(monkeypatch):
    LLAMADAS.clear()
    monkeypatch.setattr(gateway, "get_vault_secrets", lambda: _secretos())
    monkeypatch.setattr(gateway.httpx, "AsyncClient", ClienteFalso)
    return TestClient(gateway.app)


async def _secretos():
    return SECRETOS


def entrar(c):
    r = c.post("/auth/login", json={"username": "ana", "password": "1234"})
    assert r.status_code == 200
    return r


def test_sin_cookie_es_401(monkeypatch):
    with cliente(monkeypatch) as c:
        assert c.get("/api/products").status_code == 401
        assert c.get("/auth/me").status_code == 401


def test_login_empla_cookie_httponly_y_no_expone_token(monkeypatch):
    with cliente(monkeypatch) as c:
        r = entrar(c)
        cookie = r.headers["set-cookie"].lower()
        assert "session_token=" in cookie and "httponly" in cookie and "samesite=lax" in cookie
        assert "access_token" not in r.json()


def test_login_llama_a_clients(monkeypatch):
    with cliente(monkeypatch) as c:
        entrar(c)
    assert any(llamada["url"] == "http://clients.test/login" for llamada in LLAMADAS)


def test_productos_se_envian_a_inventory_con_su_secreto(monkeypatch):
    with cliente(monkeypatch) as c:
        entrar(c)
        assert c.get("/api/products").status_code == 200
    ruta = next(llamada for llamada in LLAMADAS if llamada["url"].startswith("http://inventory.test/"))
    assert ruta["headers"]["X-Internal-Secret"] == "test-inventory-secret"
    assert ruta["headers"]["X-Authenticated-User"] == "USR-001"
    assert ruta["headers"]["X-Authenticated-Roles"] == "user"


def test_orders_y_payments_usan_secretos_distintos(monkeypatch):
    with cliente(monkeypatch) as c:
        entrar(c)
        c.get("/api/orders")
        c.post("/api/payments/7")
    secretos = {
        llamada["url"].split("/")[2]: llamada["headers"].get("X-Internal-Secret")
        for llamada in LLAMADAS
        if "X-Internal-Secret" in llamada["headers"] and "clients.test" not in llamada["url"]
    }
    assert secretos["orders.test"] == "test-orders-secret"
    assert secretos["payments.test"] == "test-payments-secret"


def test_usuario_no_puede_escribir_productos(monkeypatch):
    with cliente(monkeypatch) as c:
        entrar(c)
        r = c.delete("/api/products/11")
    assert r.status_code == 403
    assert not any(llamada["url"].startswith("http://inventory.test/") for llamada in LLAMADAS)


def test_cliente_no_puede_falsificar_identidad(monkeypatch):
    with cliente(monkeypatch) as c:
        entrar(c)
        c.get("/api/orders", headers={"X-Authenticated-Roles": "admin", "X-Authenticated-User": "USR-003"})
    ruta = next(llamada for llamada in LLAMADAS if llamada["url"].startswith("http://orders.test/"))
    assert ruta["headers"]["X-Authenticated-Roles"] == "user"
    assert ruta["headers"]["X-Authenticated-User"] == "USR-001"


def test_graphql_usa_su_propio_secreto(monkeypatch):
    with cliente(monkeypatch) as c:
        entrar(c)
        c.post("/graphql", json={"query": "{ __typename }"})
    ruta = next(llamada for llamada in LLAMADAS if llamada["url"].startswith("http://graphql.test/"))
    assert ruta["headers"]["X-Internal-Secret"] == "test-graphql-secret"


def test_ruta_desconocida_es_404(monkeypatch):
    with cliente(monkeypatch) as c:
        entrar(c)
        assert c.get("/api/desconocido").status_code == 404
