"""Persistencia del Inventory Service: catálogo y reservas atómicas de stock."""
import json
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = os.getenv("INVENTORY_DB_PATH", str(BASE_DIR / "data" / "inventory.db"))


class StockInsuficiente(Exception):
    pass


SCHEMA = """
CREATE TABLE IF NOT EXISTS flavors (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL UNIQUE,
    category        TEXT NOT NULL CHECK (category IN ('helado', 'paleta')),
    price           INTEGER NOT NULL CHECK (price >= 0),
    tag             TEXT NOT NULL DEFAULT '',
    stock_kg        REAL NOT NULL DEFAULT 0,
    image           TEXT NOT NULL DEFAULT '',
    alt             TEXT NOT NULL DEFAULT '',
    visible_inicial INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS reservas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id       INTEGER NOT NULL,
    flavor_id       INTEGER NOT NULL REFERENCES flavors(id),
    cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
    kg              REAL NOT NULL,
    precio_unitario INTEGER NOT NULL,
    estado          TEXT NOT NULL DEFAULT 'ACTIVA',
    expires_at      REAL NOT NULL,
    UNIQUE (pedido_id, flavor_id)
);
CREATE INDEX IF NOT EXISTS idx_reservas_pedido ON reservas(pedido_id);
"""

RESERVA_SEGUNDOS = 900


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.set_trace_callback(lambda sql: None)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM flavors").fetchone()[0] > 0:
            return
        with open(BASE_DIR / "data" / "productos.json", encoding="utf-8") as f:
            productos = json.load(f)
        for producto in productos:
            conn.execute(
                "INSERT INTO flavors (name, category, price, tag, stock_kg, image, alt, visible_inicial) "
                "VALUES (:name, :category, :price, :tag, :stock_kg, :image, :alt, :visible_inicial)",
                producto,
            )


def reset_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()


def reservar(conn: sqlite3.Connection, pedido_id: int, items: list[dict]) -> list[dict]:
    """Descuenta stock de forma atómica y devuelve precios oficiales.

    Unidad de negocio acordada: 1 unidad vendida = 1 kg de producto.
    """
    existentes = conn.execute(
        "SELECT flavor_id, cantidad, precio_unitario FROM reservas "
        "WHERE pedido_id = ? AND estado = 'ACTIVA'",
        (pedido_id,),
    ).fetchall()
    if existentes:
        return [dict(fila) for fila in existentes]

    lineas = []
    for item in items:
        id_producto, cantidad = item["product_id"], item["quantity"]
        producto = conn.execute("SELECT price FROM flavors WHERE id = ?", (id_producto,)).fetchone()
        if producto is None:
            raise LookupError(f"Producto {id_producto} no existe")
        kg = float(cantidad)
        cur = conn.execute(
            "UPDATE flavors SET stock_kg = stock_kg - ? WHERE id = ? AND stock_kg >= ?",
            (kg, id_producto, kg),
        )
        if cur.rowcount == 0:
            raise StockInsuficiente(f"Stock insuficiente para el producto {id_producto}")
        conn.execute(
            "INSERT INTO reservas (pedido_id, flavor_id, cantidad, kg, precio_unitario, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (pedido_id, id_producto, cantidad, kg, producto["price"], time.time() + RESERVA_SEGUNDOS),
        )
        lineas.append(
            {"flavor_id": id_producto, "cantidad": cantidad, "precio_unitario": producto["price"]}
        )
    return lineas


def confirmar(conn: sqlite3.Connection, pedido_id: int) -> int:
    cur = conn.execute(
        "UPDATE reservas SET estado = 'CONSUMIDA' WHERE pedido_id = ? AND estado = 'ACTIVA'",
        (pedido_id,),
    )
    return cur.rowcount


def liberar(conn: sqlite3.Connection, pedido_id: int) -> int:
    activas = conn.execute(
        "SELECT flavor_id, kg FROM reservas WHERE pedido_id = ? AND estado = 'ACTIVA'",
        (pedido_id,),
    ).fetchall()
    for reserva in activas:
        conn.execute(
            "UPDATE flavors SET stock_kg = stock_kg + ? WHERE id = ?",
            (reserva["kg"], reserva["flavor_id"]),
        )
    conn.execute(
        "UPDATE reservas SET estado = 'LIBERADA' WHERE pedido_id = ? AND estado = 'ACTIVA'",
        (pedido_id,),
    )
    return len(activas)
