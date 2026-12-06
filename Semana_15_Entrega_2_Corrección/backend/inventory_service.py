"""Inventory Service: catálogo y reservas atómicas de stock (puerto 9200)."""
import os
from contextlib import asynccontextmanager

from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field

import db_inventory
from common import Identity, get_identity, make_app, require_admin, require_secret

SECRETO = os.getenv("INVENTORY_SECRET")
if not SECRETO:
    raise RuntimeError("INVENTORY_SECRET no configurado")


@asynccontextmanager
async def lifespan(_):
    db_inventory.init_db()
    yield


app, logger = make_app("Inventory Service")
app.router.lifespan_context = lifespan
verificar = require_secret(SECRETO)


class ProductIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: str = Field(pattern="^(helado|paleta)$")
    price: int = Field(ge=0)
    tag: str = ""
    stock_kg: float = Field(default=0, ge=0)
    image: str = ""
    alt: str = ""
    visible_inicial: bool = True


class ItemReserva(BaseModel):
    product_id: int
    quantity: int = Field(gt=0, le=100)


class ReservaIn(BaseModel):
    pedido_id: int
    items: list[ItemReserva] = Field(min_length=1)


def fila_producto(fila) -> dict:
    d = dict(fila)
    d["visible_inicial"] = bool(d["visible_inicial"])
    return d


@app.get("/products", dependencies=[Depends(verificar)])
def listar(category: str | None = None, q: str | None = None):
    sql, params = "SELECT * FROM flavors WHERE 1=1", []
    if category:
        sql += " AND category = ?"
        params.append(category)
    if q:
        sql += " AND LOWER(name) LIKE ?"
        params.append(f"%{q.lower()}%")
    with db_inventory.get_conn() as conn:
        filas = conn.execute(sql + " ORDER BY id", params).fetchall()
    return {"products": [fila_producto(f) for f in filas]}


@app.get("/products/{product_id}", dependencies=[Depends(verificar)])
def detalle(product_id: int):
    with db_inventory.get_conn() as conn:
        fila = conn.execute("SELECT * FROM flavors WHERE id = ?", (product_id,)).fetchone()
    if fila is None:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return fila_producto(fila)


@app.post("/products", status_code=201, dependencies=[Depends(verificar), Depends(require_admin)])
def crear(producto: ProductIn):
    with db_inventory.get_conn() as conn:
        try:
            cur = conn.execute(
                "INSERT INTO flavors (name, category, price, tag, stock_kg, image, alt, visible_inicial) "
                "VALUES (:name, :category, :price, :tag, :stock_kg, :image, :alt, :visible_inicial)",
                producto.model_dump(),
            )
        except Exception as exc:
            if "UNIQUE" in str(exc):
                raise HTTPException(status_code=409, detail="Ya existe un producto con ese nombre") from exc
            raise
        fila = conn.execute("SELECT * FROM flavors WHERE id = ?", (cur.lastrowid,)).fetchone()
    return fila_producto(fila)


@app.put("/products/{product_id}", dependencies=[Depends(verificar), Depends(require_admin)])
def actualizar(product_id: int, producto: ProductIn):
    with db_inventory.get_conn() as conn:
        cur = conn.execute(
            "UPDATE flavors SET name=:name, category=:category, price=:price, tag=:tag, "
            "stock_kg=:stock_kg, image=:image, alt=:alt, visible_inicial=:visible_inicial WHERE id=:id",
            {**producto.model_dump(), "id": product_id},
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Producto no encontrado")
        fila = conn.execute("SELECT * FROM flavors WHERE id = ?", (product_id,)).fetchone()
    return fila_producto(fila)


@app.delete("/products/{product_id}", dependencies=[Depends(verificar), Depends(require_admin)])
def eliminar(product_id: int):
    with db_inventory.get_conn() as conn:
        cur = conn.execute("DELETE FROM flavors WHERE id = ?", (product_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"message": f"Producto {product_id} eliminado"}


@app.post("/reservations", dependencies=[Depends(verificar)])
def reservar(reserva: ReservaIn, identity: Identity = Depends(get_identity)):
    logger.info(
        "Reservando stock para pedido %s solicitado por %s",
        reserva.pedido_id,
        identity.username or "(anónimo)",
    )
    with db_inventory.get_conn() as conn:
        try:
            lineas = db_inventory.reservar(
                conn,
                reserva.pedido_id,
                [item.model_dump() for item in reserva.items],
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except db_inventory.StockInsuficiente as exc:
            logger.warning("Stock insuficiente para pedido %s -> %s", reserva.pedido_id, exc)
            raise HTTPException(status_code=409, detail=str(exc)) from exc
    total = sum(linea["cantidad"] * linea["precio_unitario"] for linea in lineas)
    logger.info("Reserva confirmada para pedido %s; total calculado %s", reserva.pedido_id, total)
    return {"pedido_id": reserva.pedido_id, "lineas": lineas, "total": total}


@app.post("/reservations/{pedido_id}/confirm", dependencies=[Depends(verificar)])
def confirmar(pedido_id: int):
    with db_inventory.get_conn() as conn:
        n = db_inventory.confirmar(conn, pedido_id)
    logger.info("Reserva del pedido %s consumida (%s líneas)", pedido_id, n)
    return {"reservas_consumidas": n}


@app.post("/reservations/{pedido_id}/release", dependencies=[Depends(verificar)])
def liberar(pedido_id: int):
    with db_inventory.get_conn() as conn:
        n = db_inventory.liberar(conn, pedido_id)
    logger.info("Reserva del pedido %s liberada; stock devuelto (%s líneas)", pedido_id, n)
    return {"reservas_liberadas": n}


@app.get("/store-info", dependencies=[Depends(verificar)])
def info_tienda():
    import json
    from pathlib import Path

    with open(Path(__file__).parent / "data" / "empresa.json", encoding="utf-8") as f:
        return json.load(f)
