"""Clients Service: usuarios y sesiones persistentes (slice 1)."""
import json
import os
import sqlite3
import tempfile

os.environ["CLIENTS_SECRET"] = "test-clients-secret"
os.environ["CLIENTS_DB_PATH"] = os.path.join(tempfile.mkdtemp(), "clients.db")

import db_clients  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import clients_service  # noqa: E402

SECRETO = {"X-Internal-Secret": "test-clients-secret"}


def cliente():
    return TestClient(clients_service.app)


def entrar(c, usuario="ana", clave="1234"):
    r = c.post("/login", json={"username": usuario, "password": clave})
    assert r.status_code == 200
    return r.json()["access_token"]


def test_login_valido_devuelve_token_y_roles():
    with cliente() as c:
        datos = c.post("/login", json={"username": "ana", "password": "1234"}).json()
        assert len(datos["access_token"]) == 64
        assert datos["expires_in"] == 900


def test_login_invalido_es_401():
    with cliente() as c:
        assert c.post("/login", json={"username": "ana", "password": "mala"}).status_code == 401
        assert c.post("/login", json={"username": "noexiste", "password": "1234"}).status_code == 401


def test_admin_tiene_rol_admin():
    with cliente() as c:
        token = entrar(c, "ernesto", "admin123")
        r = c.post("/introspect", json={"token": token}, headers=SECRETO)
        assert "admin" in r.json()["roles"]


def test_introspect_exige_secreto_interno():
    with cliente() as c:
        token = entrar(c)
        assert c.post("/introspect", json={"token": token}).status_code == 403
        assert c.post("/introspect", json={"token": token}, headers={"X-Internal-Secret": "malo"}).status_code == 403


def test_introspect_devuelve_identidad_y_propiedad():
    with cliente() as c:
        token = entrar(c, "ana")
        r = c.post("/introspect", json={"token": token}, headers=SECRETO).json()
        assert r == {"active": True, "user_id": "USR-001", "username": "ana", "roles": ["user"]}


def test_logout_revoca_la_sesion():
    with cliente() as c:
        token = entrar(c)
        assert c.post("/logout", json={"token": token}, headers=SECRETO).status_code == 200
        r = c.post("/introspect", json={"token": token}, headers=SECRETO)
        assert r.json()["active"] is False


def test_usuarios_y_sesiones_sobreviven_a_nueva_conexion():
    with cliente() as c:
        token = entrar(c)
    # Una conexión nueva simula el reinicio del proceso: los datos siguen en SQLite.
    conn = sqlite3.connect(db_clients.DB_PATH)
    assert conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 4
    assert conn.execute("SELECT COUNT(*) FROM sesiones WHERE token = ?", (token,)).fetchone()[0] == 1
    hash_guardado = conn.execute("SELECT password_hash FROM usuarios WHERE username = 'ana'").fetchone()[0]
    assert hash_guardado.startswith("pbkdf2_sha256$200000$")
    assert "1234" not in hash_guardado
    conn.close()


def test_roles_se_guardan_como_json():
    with cliente() as c:
        entrar(c, "ernesto", "admin123")
    conn = sqlite3.connect(db_clients.DB_PATH)
    roles = conn.execute("SELECT roles FROM usuarios WHERE username = 'ernesto'").fetchone()[0]
    assert json.loads(roles) == ["user", "admin"]
    conn.close()
