"""Persistencia del servicio de analítica: ventas confirmadas."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = os.getenv("ANALYTICS_DB_PATH", str(BASE_DIR / "data" / "analytics.db"))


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
        conn.execute(
            "CREATE TABLE IF NOT EXISTS ventas ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "pedido_id INTEGER NOT NULL, "
            "total INTEGER NOT NULL, "
            "fecha TEXT NOT NULL DEFAULT (datetime('now')))"
        )


def reset_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()


def registrar(pedido_id: int, total: int):
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO ventas (pedido_id, total) VALUES (?, ?)", (pedido_id, total)
        )
        return cur.lastrowid
