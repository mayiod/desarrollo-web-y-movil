"""Persistencia del Orders Service: pedidos con su propia base de datos."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = os.getenv("ORDERS_DB_PATH", str(BASE_DIR / "data" / "orders.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS pedidos (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT NOT NULL,
    total   INTEGER NOT NULL,
    fecha   TEXT NOT NULL,
    estado  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS detalle_pedido (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_id       INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    flavor_id       INTEGER NOT NULL,
    cantidad        INTEGER NOT NULL CHECK (cantidad > 0),
    precio_unitario INTEGER NOT NULL
);
"""

SEED = [
    ("USR-001", "2026-10-01T14:30:00", 16500, "pagado", [(1, 2, 4500), (7, 3, 2500)]),
    ("USR-004", "2026-10-02T19:10:00", 10100, "pendiente", [(3, 1, 4500), (8, 2, 2800)]),
    ("USR-005", "2026-10-03T13:45:00", 6000, "pagado", [(6, 1, 6000)]),
]


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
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
        if conn.execute("SELECT COUNT(*) FROM pedidos").fetchone()[0] > 0:
            return
        for user_id, fecha, total, estado, lineas in SEED:
            cur = conn.execute(
                "INSERT INTO pedidos (user_id, total, fecha, estado) VALUES (?, ?, ?, ?)",
                (user_id, total, fecha, estado),
            )
            for flavor_id, cantidad, precio in lineas:
                conn.execute(
                    "INSERT INTO detalle_pedido (pedido_id, flavor_id, cantidad, precio_unitario) "
                    "VALUES (?, ?, ?, ?)",
                    (cur.lastrowid, flavor_id, cantidad, precio),
                )


def reset_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()


def crear_pedido(conn, user_id: str):
    cur = conn.execute(
        "INSERT INTO pedidos (user_id, total, fecha, estado) VALUES (?, 0, datetime('now'), 'pendiente')",
        (user_id,),
    )
    return cur.lastrowid


def guardar_lineas(conn, pedido_id: int, lineas: list[dict]):
    total = 0
    for linea in lineas:
        conn.execute(
            "INSERT INTO detalle_pedido (pedido_id, flavor_id, cantidad, precio_unitario) VALUES (?, ?, ?, ?)",
            (pedido_id, linea["flavor_id"], linea["cantidad"], linea["precio_unitario"]),
        )
        total += linea["cantidad"] * linea["precio_unitario"]
    conn.execute("UPDATE pedidos SET total = ? WHERE id = ?", (total, pedido_id))
    return total


def obtener(conn, pedido_id: int):
    pedido = conn.execute("SELECT * FROM pedidos WHERE id = ?", (pedido_id,)).fetchone()
    if pedido is None:
        return None
    lineas = conn.execute(
        "SELECT flavor_id AS product_id, cantidad AS quantity, precio_unitario AS unit_price "
        "FROM detalle_pedido WHERE pedido_id = ? ORDER BY id",
        (pedido_id,),
    ).fetchall()
    return {**dict(pedido), "items": [dict(linea) for linea in lineas]}


def listar(conn, identity):
    if identity.is_admin:
        filas = conn.execute("SELECT id FROM pedidos ORDER BY id").fetchall()
    else:
        filas = conn.execute("SELECT id FROM pedidos WHERE user_id = ? ORDER BY id", (identity.user_id,)).fetchall()
    return [obtener(conn, fila["id"]) for fila in filas]


def cambiar_estado(conn, pedido_id: int, estado: str) -> bool:
    cur = conn.execute("UPDATE pedidos SET estado = ? WHERE id = ?", (estado, pedido_id))
    return cur.rowcount > 0


def borrar(conn, pedido_id: int):
    conn.execute("DELETE FROM pedidos WHERE id = ?", (pedido_id,))
