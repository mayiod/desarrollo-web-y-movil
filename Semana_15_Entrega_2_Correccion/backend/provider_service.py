"""Proveedor de pago simulado (puerto 9500).

No aprueba pagos directamente: envía un callback firmado con HMAC al Payments
Service, que es quien verifica la firma y el monto persistido.
"""
import hashlib
import hmac
import json
import os

import httpx
from fastapi import Depends, HTTPException
from pydantic import BaseModel

from common import make_app, require_secret

SECRETO = os.getenv("PROVIDER_SECRET")
CALLBACK_URL = os.getenv("PAYMENTS_CALLBACK_URL", "http://payments-service:9400/payments/callback")
if not SECRETO:
    raise RuntimeError("PROVIDER_SECRET no configurado")

app, logger = make_app("Payment Provider")
verificar = require_secret(SECRETO)


class ChargeIn(BaseModel):
    payment_id: str
    pedido_id: int
    monto: int
    callback_url: str | None = None


@app.post("/charge", dependencies=[Depends(verificar)])
async def charge(cargo: ChargeIn):
    url = cargo.callback_url or CALLBACK_URL
    if not str(url).endswith("/payments/callback"):
        raise HTTPException(status_code=400, detail="URL de callback no permitida")
    payload = {
        "payment_id": cargo.payment_id,
        "pedido_id": cargo.pedido_id,
        "monto": cargo.monto,
        "estado": "aprobado",
    }
    body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    firma = hmac.new(SECRETO.encode(), body, hashlib.sha256).hexdigest()
    logger.info("Proveedor simulando cobro de $%s; enviando callback firmado", cargo.monto)
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            respuesta = await client.post(
                url,
                content=body,
                headers={"Content-Type": "application/json", "X-Provider-Signature": firma},
            )
    except httpx.RequestError as exc:
        logger.error("No se pudo entregar el callback: %s", exc)
        raise HTTPException(status_code=502, detail="Callback no entregado") from exc
    if respuesta.status_code != 200:
        logger.error("Payments rechazó el callback (HTTP %s)", respuesta.status_code)
        raise HTTPException(status_code=502, detail="Payments rechazó el callback")
    return {"estado": "callback_enviado", "http": respuesta.status_code}
