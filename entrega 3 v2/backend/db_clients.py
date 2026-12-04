"""Persistencia del Clients Service: usuarios y sesiones en SQLite.

Sustituye los diccionarios USERS y SESSIONS de la entrega anterior. Los hashes
PBKDF2 se conservan para que las credenciales de laboratorio no cambien.
"""
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

BASE_DIR = Path(__file__).parent
DB_PATH = os.getenv("CLIENTS_DB_PATH", str(BASE_DIR / "data" / "clients.db"))

SESSION_SECONDS = 900

USUARIOS_INICIALES = [
    (
        "USR-001",
        "ana",
        "pbkdf2_sha256$200000$a1a1a1a1a1a1a1a1$26b82494a28398c2c652ffaba73c48ff218f6ce249189dda5aec2ff9c51161c5",
        ["user"],
    ),
    (
        "USR-003",
        "ernesto",
        "pbkdf2_sha256$200000$e3e3e3e3e3e3e3e3$c7f994ea36d7ec5fc1484dfbba4b2a86cc97d02dd577ef2c541c9cea120b5b2c",
        ["user", "admin"],
    ),
    (
        "USR-004",
        "matias",
        "pbkdf2_sha256$200000$m4m4m4m4m4m4m4m4$fda52129930020d3709fec3a01cf4f228f8192f845f65c5ca473551a490f35f3",
        ["user"],
    ),
    (
        "USR-005",
        "christian",
        "pbkdf2_sha256$200000$c5c5c5c5c5c5c5c5$b3ba707e7f8ab20b02d9f3c447310aeacb8876ceac02922c75e7eca2b72d9a4c",
        ["user"],
    ),
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id            TEXT PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    roles         TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sesiones (
    token      TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL,
    username   TEXT NOT NULL,
    roles      TEXT NOT NULL,
    expires_at REAL NOT NULL,
    revoked    INTEGER NOT NULL DEFAULT 0
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    Path(DB_PATH).parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA)
        if conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 0:
            for user_id, username, password_hash, roles in USUARIOS_INICIALES:
                conn.execute(
                    "INSERT INTO usuarios (id, username, password_hash, roles) VALUES (?, ?, ?, ?)",
                    (user_id, username, password_hash, json.dumps(roles)),
                )


def reset_db():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()


def verify_password(password: str, stored: str) -> bool:
    algoritmo, iteraciones, salt, expected = stored.split("$")
    if algoritmo != "pbkdf2_sha256":
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iteraciones)).hex()
    return hmac.compare_digest(digest, expected)


def get_usuario(conn: sqlite3.Connection, username: str):
    return conn.execute("SELECT * FROM usuarios WHERE username = ?", (username,)).fetchone()


def hash_de_respaldo(conn: sqlite3.Connection) -> str:
    """Se verifica siempre un hash para no revelar si el usuario existe."""
    fila = conn.execute("SELECT password_hash FROM usuarios LIMIT 1").fetchone()
    return fila["password_hash"]


def crear_sesion(conn: sqlite3.Connection, usuario) -> str:
    token = secrets.token_hex(32)
    conn.execute(
        "INSERT INTO sesiones (token, user_id, username, roles, expires_at) VALUES (?, ?, ?, ?, ?)",
        (token, usuario["id"], usuario["username"], usuario["roles"], time.time() + SESSION_SECONDS),
    )
    return token


def leer_sesion(conn: sqlite3.Connection, token: str):
    fila = conn.execute("SELECT * FROM sesiones WHERE token = ?", (token,)).fetchone()
    if fila is None:
        return None
    if fila["revoked"] or fila["expires_at"] < time.time():
        conn.execute("DELETE FROM sesiones WHERE token = ?", (token,))
        return None
    return fila


def revocar_sesion(conn: sqlite3.Connection, token: str) -> bool:
    cur = conn.execute("UPDATE sesiones SET revoked = 1 WHERE token = ?", (token,))
    return cur.rowcount > 0
