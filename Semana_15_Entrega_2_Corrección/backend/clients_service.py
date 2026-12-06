"""Clients Service: autenticación, sesiones e introspección con persistencia.

Proceso independiente en el puerto 8100. Guarda usuarios y sesiones en SQLite,
a diferencia de la entrega anterior, donde vivían en diccionarios en memoria.
"""
import json
import os
from contextlib import asynccontextmanager

from fastapi import Header, HTTPException
from pydantic import BaseModel

import db_clients
from common import make_app, require_secret

SECRETO = os.getenv("CLIENTS_SECRET")
if not SECRETO:
    raise RuntimeError("CLIENTS_SECRET no configurado")


@asynccontextmanager
async def lifespan(_):
    db_clients.init_db()
    yield


app, logger = make_app("Clients Service")
app.router.lifespan_context = lifespan
verificar = require_secret(SECRETO)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenRequest(BaseModel):
    token: str


def token_corto(token: str) -> str:
    return f"{token[:8]}..." if token else "(vacio)"


@app.post("/login")
def login(request: LoginRequest):
    logger.info("POST /login recibido para usuario '%s'", request.username)
    with db_clients.get_conn() as conn:
        usuario = db_clients.get_usuario(conn, request.username)
        almacenado = usuario["password_hash"] if usuario else db_clients.hash_de_respaldo(conn)
        valido = db_clients.verify_password(request.password, almacenado)
        if not usuario or not valido:
            logger.warning("Credenciales INVALIDAS para '%s' -> 401", request.username)
            raise HTTPException(status_code=401, detail="Credenciales inválidas")
        token = db_clients.crear_sesion(conn, usuario)
        roles = json.loads(usuario["roles"])
    logger.info(
        "Credenciales VALIDAS para '%s': user_id=%s roles=%s; sesion persistida (token %s)",
        request.username,
        usuario["id"],
        roles,
        token_corto(token),
    )
    return {"access_token": token, "token_type": "bearer", "expires_in": db_clients.SESSION_SECONDS}


@app.post("/introspect")
def introspect(request: TokenRequest, x_internal_secret: str = Header(default="")):
    verificar(x_internal_secret)
    logger.info("POST /introspect recibido (token %s)", token_corto(request.token))
    with db_clients.get_conn() as conn:
        sesion = db_clients.leer_sesion(conn, request.token)
    if sesion is None:
        logger.warning("Introspeccion: token %s NO activo -> active=false", token_corto(request.token))
        return {"active": False}
    roles = json.loads(sesion["roles"])
    logger.info(
        "Introspeccion: token %s ACTIVO -> user_id=%s username=%s roles=%s",
        token_corto(request.token),
        sesion["user_id"],
        sesion["username"],
        roles,
    )
    return {
        "active": True,
        "user_id": sesion["user_id"],
        "username": sesion["username"],
        "roles": roles,
    }


@app.post("/logout")
def logout(request: TokenRequest, x_internal_secret: str = Header(default="")):
    verificar(x_internal_secret)
    with db_clients.get_conn() as conn:
        revocado = db_clients.revocar_sesion(conn, request.token)
    logger.info("Logout: token %s %s", token_corto(request.token), "revocado" if revocado else "no existia")
    return {"message": "Sesión cerrada"}
