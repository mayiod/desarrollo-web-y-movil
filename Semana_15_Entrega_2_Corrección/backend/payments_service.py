"""Payments Service: intención de pago y confirmación mediante callback firmado.

El pago no se aprueba con una llamada del cliente: el proveedor simulado envía
un callback con firma HMAC que se verifica contra el monto persistido.
"""
import hashlib
import hmac
import json
import os
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, Header, HTTPException, Request

import db_payments
from analytics_client import log_sale
from common import Identity, call_internal, get_identity, make_app, require_secret

SECRETO = os.getenv("PAYMENTS_SECRET")
ORDERS_SECRET = os.getenv("ORDERS_SECRET")
PROVIDER_SECRET = os.getenv("PROVIDER_SECRET")
ORDERS_URL = os.getenv("ORDERS_URL", "http://orders-service:9300")
PROVIDER_URL = os.getenv("PROVIDER_URL", "http://payment-provider:9500/charge")
CALLBACK_URL = os.getenv("PAYMENTS_CALLBACK_URL", "http://payments-service:9400/payments/callback")
for nombre, valor in (
    ("PAYMENTS_SECRET", SECRETO),
    ("ORDERS_SECRET", ORDERS_SECRET),
    ("PROVIDER_SECRET", PROVIDER_SECRET),
):
    if not valor:
        raise RuntimeError(f"{nombre} no configurado")


@asynccontextmanager
async def lifespan(_):
    db_payments.init_db()
    yield


app, logger = make_app("Payments Service")
app.router.lifespan_context = lifespan
verificar = require_secret(SECRETO)


def firma(body: bytes) -> str:
    return hmac.new(PROVIDER_SECRET.encode(), body, hashlib.sha256).hexdigest()


def respuesta_pago(pago: dict):
    return {
        "id": pago["id"],
        "pedido_id": pago["pedido_id"],
        "monto": pago["monto"],
        "estado": pago["estado"],
        "confirmado": bool(pago["confirmado"]),
    }


@app.post("/payments/callback")
async def callback(request: Request):
    """El proveedor notifica la aprobación; solo se acepta con firma válida."""
    body = await request.body()
    recibida = request.headers.get("X-Provider-Signature", "")
    if not hmac.compare_digest(recibida, firma(body)):
        logger.warning("Callback con firma INVALIDA rechazado")
        raise HTTPException(status_code=403, detail="Firma del proveedor inválida")
    datos = json.loads(body)
    rechazado = False
    with db_payments.get_conn() as conn:
        pago = db_payments.obtener_por_id(conn, datos["payment_id"])
        if pago is None:
            raise HTTPException(status_code=404, detail="Pago no encontrado")
        if pago["estado"] == "aprobado":
            return {"message": "Pago ya aprobado (idempotente)"}
        if datos["monto"] != pago["monto"] or datos["pedido_id"] != pago["pedido_id"]:
            db_payments.marcar(conn, pago["id"], "rechazado")
            rechazado = True
        else:
            db_payments.marcar(conn, pago["id"], "aprobado")
    if rechazado:
        logger.warning("Callback rechazado: monto o pedido no coinciden con lo persistido")
        raise HTTPException(status_code=400, detail="El callback no coincide con la intención de pago")
    logger.info("Pago %s aprobado por callback firmado del proveedor", pago["id"])
    return {"message": "Pago aprobado"}


@app.post("/payments/{pedido_id}", dependencies=[Depends(verificar)])
async def pagar(pedido_id: int, identity: Identity = Depends(get_identity)):
    with db_payments.get_conn() as conn:
        pago = db_payments.obtener_por_pedido(conn, pedido_id)

    if pago and pago["estado"] == "aprobado" and pago["confirmado"]:
        return respuesta_pago(pago)
    if pago and pago["estado"] == "rechazado":
        raise HTTPException(status_code=409, detail="El pago anterior fue rechazado")

    orden_resp = await call_internal("GET", f"{ORDERS_URL}/orders/{pedido_id}", ORDERS_SECRET, identity=identity)
    if orden_resp.status_code != 200:
        raise HTTPException(status_code=orden_resp.status_code, detail="Pedido no encontrado o sin permisos")
    orden = orden_resp.json()
    if orden["estado"] in ("pagado", "cancelado"):
        raise HTTPException(status_code=409, detail=f"El pedido ya está {orden['estado']}")

    if pago is None:
        pago_id = str(uuid.uuid4())
        with db_payments.get_conn() as conn:
            pago = db_payments.crear(conn, pago_id, pedido_id, orden["total"])
        logger.info("Intención de pago %s creada por %s por $%s", pago_id, identity.username, orden["total"])
    else:
        pago_id = pago["id"]

    try:
        respuesta = await call_internal(
            "POST",
            PROVIDER_URL,
            PROVIDER_SECRET,
            json={
                "payment_id": pago_id,
                "pedido_id": pedido_id,
                "monto": pago["monto"],
                "callback_url": CALLBACK_URL,
            },
        )
    except Exception as exc:
        logger.error("Proveedor de pago no disponible: %s", exc)
        raise HTTPException(status_code=502, detail="Proveedor de pago no disponible") from exc
    if respuesta.status_code != 200:
        raise HTTPException(status_code=502, detail="El proveedor rechazó la solicitud")

    with db_payments.get_conn() as conn:
        pago = db_payments.obtener_por_pedido(conn, pedido_id)
    if pago["estado"] != "aprobado":
        raise HTTPException(status_code=502, detail="El proveedor no confirmó el pago")

    if not pago["confirmado"]:
        confirmacion = await call_internal(
            "POST", f"{ORDERS_URL}/orders/{pedido_id}/confirm", ORDERS_SECRET
        )
        if confirmacion.status_code != 200:
            logger.error("Pago aprobado pero no se pudo confirmar el pedido %s", pedido_id)
            raise HTTPException(status_code=502, detail="No se pudo confirmar el pedido")
        with db_payments.get_conn() as conn:
            pago = db_payments.marcar_confirmado(conn, pago["id"])
        log_sale(pedido_id, pago["monto"])
    logger.info("Pago %s confirmado y pedido %s marcado como pagado", pago["id"], pedido_id)
    return respuesta_pago(pago)


@app.get("/payments/{pedido_id}", dependencies=[Depends(verificar)])
def consultar(pedido_id: int, identity: Identity = Depends(get_identity)):
    with db_payments.get_conn() as conn:
        pago = db_payments.obtener_por_pedido(conn, pedido_id)
    if pago is None:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return respuesta_pago(pago)
