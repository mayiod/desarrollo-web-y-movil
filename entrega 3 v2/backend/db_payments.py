"""Persistencia del Payments Service: intenciones de pago e idempotencia."""
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = os.getenv("PAYMENTS_DB_PATH", str(BASE_DIR / "data" / "payments.db"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS pagos (
    id         TEXT PRIMARY KEY,
    pedido_id  INTEGER NOT NULL,
    monto      INTEGER NOT NULL,
    estado     TEXT NOT NULL,
    confirmado INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    UNIQUE (pedido_id)
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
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


def reset_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()


def crear(conn, pago_id: str, pedido_id: int, monto: int) -> dict:
    conn.execute(
        "INSERT INTO pagos (id, pedido_id, monto, estado, created_at) VALUES (?, ?, ?, 'pendiente', ?)",
        (pago_id, pedido_id, monto, time.time()),
    )
    return obtener_por_id(conn, pago_id)


def obtener_por_id(conn, pago_id: str):
    fila = conn.execute("SELECT * FROM pagos WHERE id = ?", (pago_id,)).fetchone()
    return dict(fila) if fila else None


def obtener_por_pedido(conn, pedido_id: int):
    fila = conn.execute("SELECT * FROM pagos WHERE pedido_id = ?", (pedido_id,)).fetchone()
    return dict(fila) if fila else None


def marcar(conn, pago_id: str, estado: str) -> dict:
    conn.execute("UPDATE pagos SET estado = ? WHERE id = ?", (estado, pago_id))
    return obtener_por_id(conn, pago_id)


def marcar_confirmado(conn, pago_id: str) -> dict:
    conn.execute("UPDATE pagos SET confirmado = 1 WHERE id = ?", (pago_id,))
    return obtener_por_id(conn, pago_id)
