"""Payments y proveedor: firma HMAC, idempotencia y confirmación (slice 4)."""
import hashlib
import hmac
import json
import os
import tempfile

os.environ["PAYMENTS_SECRET"] = "test-payments-secret"
os.environ["ORDERS_SECRET"] = "test-orders-secret"
os.environ["PROVIDER_SECRET"] = "test-provider-secret"
os.environ["PAYMENTS_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "payments.db")
os.environ["ORDERS_URL"] = "http://orders.test"
os.environ["PROVIDER_URL"] = "http://provider.test/charge"

import db_payments  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import payments_service  # noqa: E402
import provider_service  # noqa: E402

db_payments.init_db()

SECRETO = {"X-Internal-Secret": "test-payments-secret"}
USER = {**SECRETO, "X-Authenticated-User": "USR-001", "X-Authenticated-Username": "ana", "X-Authenticated-Roles": "user"}
PROVEEDOR = {"X-Internal-Secret": "test-provider-secret"}


class Respuesta:
    def __init__(self, status_code, datos=None):
        self.status_code = status_code
        self._datos = datos or {}

    def json(self):
        return self._datos

    @property
    def text(self):
        return json.dumps(self._datos)


def cliente():
    return TestClient(payments_service.app)


def crear_intencion(pedido_id=201, monto=5600):
    with db_payments.get_conn() as conn:
        return db_payments.crear(conn, f"pago-{pedido_id}", pedido_id, monto)


def body_firmado(datos, secreto="test-provider-secret"):
    body = json.dumps(datos, sort_keys=True, separators=(",", ":")).encode()
    firma = hmac.new(secreto.encode(), body, hashlib.sha256).hexdigest()
    return body, {"X-Provider-Signature": firma, "Content-Type": "application/json"}


def estado(pago_id):
    with db_payments.get_conn() as conn:
        return db_payments.obtener_por_id(conn, pago_id)["estado"]


def test_callback_con_firma_invalida_es_rechazado():
    pago = crear_intencion(202)
    body, _ = body_firmado({"payment_id": pago["id"], "pedido_id": 202, "monto": 5600})
    with cliente() as c:
        r = c.post("/payments/callback", content=body, headers={"X-Provider-Signature": "falsa"})
    assert r.status_code == 403
    assert estado(pago["id"]) == "pendiente"


def test_callback_con_monto_manipulado_es_rechazado():
    pago = crear_intencion(203)
    body, headers = body_firmado({"payment_id": pago["id"], "pedido_id": 203, "monto": 1})
    with cliente() as c:
        r = c.post("/payments/callback", content=body, headers=headers)
    assert r.status_code == 400
    assert estado(pago["id"]) == "rechazado"


def test_callback_valido_aprueba_y_es_idempotente():
    pago = crear_intencion(204)
    body, headers = body_firmado({"payment_id": pago["id"], "pedido_id": 204, "monto": 5600})
    with cliente() as c:
        assert c.post("/payments/callback", content=body, headers=headers).status_code == 200
        assert c.post("/payments/callback", content=body, headers=headers).status_code == 200
    assert estado(pago["id"]) == "aprobado"


def test_flujo_completo_es_idempotente_y_confirma_una_sola_vez(monkeypatch):
    confirmaciones = []

    async def falso(method, url, secret, **kwargs):
        if method == "GET":
            return Respuesta(200, {"id": 205, "user_id": "USR-001", "total": 5600, "estado": "pendiente"})
        if url.endswith("/charge"):
            with db_payments.get_conn() as conn:
                pago = db_payments.obtener_por_pedido(conn, 205)
                db_payments.marcar(conn, pago["id"], "aprobado")
            return Respuesta(200, {"estado": "callback_enviado"})
        confirmaciones.append(url)
        return Respuesta(200, {"id": 205, "estado": "pagado"})

    monkeypatch.setattr(payments_service, "call_internal", falso)
    with cliente() as c:
        primera = c.post("/payments/205", headers=USER)
        segunda = c.post("/payments/205", headers=USER)
    assert primera.status_code == segunda.status_code == 200
    assert primera.json() == segunda.json()
    assert primera.json()["confirmado"] is True
    assert len(confirmaciones) == 1


def test_pedido_ya_pagado_no_se_puede_pagar(monkeypatch):
    async def falso(method, url, secret, **kwargs):
        return Respuesta(200, {"id": 206, "total": 5600, "estado": "pagado"})

    monkeypatch.setattr(payments_service, "call_internal", falso)
    with cliente() as c:
        assert c.post("/payments/206", headers=USER).status_code == 409


def test_provider_firma_el_callback_con_el_secreto_compartido(monkeypatch):
    capturado = {}

    class ClienteFalso:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def post(self, url, content=None, headers=None):
            capturado["url"] = url
            capturado["content"] = content
            capturado["headers"] = headers
            return Respuesta(200, {"message": "Pago aprobado"})

    monkeypatch.setattr(provider_service.httpx, "AsyncClient", ClienteFalso)
    with TestClient(provider_service.app) as c:
        r = c.post(
            "/charge",
            json={"payment_id": "pago-207", "pedido_id": 207, "monto": 5600, "callback_url": "http://payments.test/payments/callback"},
            headers=PROVEEDOR,
        )
    assert r.status_code == 200
    assert capturado["url"] == "http://payments.test/payments/callback"
    assert capturado["headers"]["X-Provider-Signature"] == payments_service.firma(capturado["content"])
