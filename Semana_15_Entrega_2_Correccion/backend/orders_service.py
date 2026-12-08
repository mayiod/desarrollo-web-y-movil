"""Orders Service: pedidos con precios oficiales y compensación (puerto 9300)."""
import os
from contextlib import asynccontextmanager

import httpx
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

import db_orders
from common import Identity, call_internal, get_identity, make_app, require_secret

SECRETO = os.getenv("ORDERS_SECRET")
INVENTORY_SECRET = os.getenv("INVENTORY_SECRET")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory-service:9200")
for nombre, valor in (("ORDERS_SECRET", SECRETO), ("INVENTORY_SECRET", INVENTORY_SECRET)):
    if not valor:
        raise RuntimeError(f"{nombre} no configurado")


@asynccontextmanager
async def lifespan(_):
    db_orders.init_db()
    yield


app, logger = make_app("Orders Service")
app.router.lifespan_context = lifespan
verificar = require_secret(SECRETO)


class ItemIn(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=100)


class PedidoIn(BaseModel):
    items: list[ItemIn] = Field(min_length=1)


def pedido_visible(pedido, identity: Identity):
    if pedido is None or (not identity.is_admin and pedido["user_id"] != identity.user_id):
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    return pedido


@app.get("/orders", dependencies=[Depends(verificar)])
def listar(identity: Identity = Depends(get_identity)):
    with db_orders.get_conn() as conn:
        return {"orders": db_orders.listar(conn, identity)}


@app.get("/orders/{pedido_id}", dependencies=[Depends(verificar)])
def leer(pedido_id: int, identity: Identity = Depends(get_identity)):
    with db_orders.get_conn() as conn:
        return pedido_visible(db_orders.obtener(conn, pedido_id), identity)


@app.post("/orders", status_code=201, dependencies=[Depends(verificar)])
async def crear(pedido: PedidoIn, identity: Identity = Depends(get_identity)):
    if not identity.user_id:
        raise HTTPException(status_code=401, detail="Identidad no propagada")
    with db_orders.get_conn() as conn:
        pedido_id = db_orders.crear_pedido(conn, identity.user_id)

    try:
        respuesta = await call_internal(
            "POST",
            f"{INVENTORY_URL}/reservations",
            INVENTORY_SECRET,
            json={
                "pedido_id": pedido_id,
                "items": [item.model_dump() for item in pedido.items],
            },
            identity=identity,
        )
    except httpx.RequestError as exc:
        with db_orders.get_conn() as conn:
            db_orders.borrar(conn, pedido_id)
        logger.error("Inventory no disponible al crear pedido %s: %s", pedido_id, exc)
        raise HTTPException(status_code=502, detail="Inventory no disponible") from exc

    if respuesta.status_code != 200:
        with db_orders.get_conn() as conn:
            db_orders.borrar(conn, pedido_id)
        logger.warning("Reserva rechazada para pedido %s (HTTP %s); pedido eliminado", pedido_id, respuesta.status_code)
        raise HTTPException(status_code=respuesta.status_code, detail=respuesta.json().get("detail", "Reserva rechazada"))

    lineas = respuesta.json()["lineas"]
    with db_orders.get_conn() as conn:
        total = db_orders.guardar_lineas(conn, pedido_id, lineas)
        creado = db_orders.obtener(conn, pedido_id)
    logger.info("Pedido %s creado: total oficial %s calculado desde Inventory", pedido_id, total)
    return creado


@app.post("/orders/{pedido_id}/confirm", dependencies=[Depends(verificar)])
async def confirmar(pedido_id: int):
    with db_orders.get_conn() as conn:
        pedido = db_orders.obtener(conn, pedido_id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    if pedido["estado"] == "pagado":
        return pedido

    try:
        respuesta = await call_internal(
            "POST",
            f"{INVENTORY_URL}/reservations/{pedido_id}/confirm",
            INVENTORY_SECRET,
        )
    except httpx.RequestError as exc:
        raise HTTPException(status_code=502, detail="Inventory no disponible") from exc
    if respuesta.status_code != 200:
        raise HTTPException(status_code=502, detail="No se pudo consumir la reserva")

    with db_orders.get_conn() as conn:
        db_orders.cambiar_estado(conn, pedido_id, "pagado")
        confirmado = db_orders.obtener(conn, pedido_id)
    logger.info("Pedido %s confirmado como pagado", pedido_id)
    return confirmado


@app.post("/orders/{pedido_id}/cancel", dependencies=[Depends(verificar)])
async def cancelar(pedido_id: int):
    with db_orders.get_conn() as conn:
        pedido = db_orders.obtener(conn, pedido_id)
    if pedido is None:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")
    try:
        await call_internal("POST", f"{INVENTORY_URL}/reservations/{pedido_id}/release", INVENTORY_SECRET)
    except httpx.RequestError:
        logger.warning("No se pudo liberar la reserva del pedido %s", pedido_id)
    with db_orders.get_conn() as conn:
        db_orders.cambiar_estado(conn, pedido_id, "cancelado")
    logger.info("Pedido %s cancelado; stock devuelto", pedido_id)
    return {"message": f"Pedido {pedido_id} cancelado"}
