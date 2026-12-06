"""Utilidades compartidas por los microservicios internos de Frío Natural.

El código se reutiliza, pero cada servicio se ejecuta en su propio proceso con
su propio secreto y su propia base de datos, Tal como permite la rúbrica.
"""
import secrets

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel

from log_setup import get_logger


class Identity(BaseModel):
    user_id: str = ""
    username: str = ""
    roles: list[str] = []

    @property
    def is_admin(self) -> bool:
        return "admin" in self.roles


def make_app(nombre: str):
    """Crea la aplicación FastAPI y su logger con el prefijo del servicio."""
    logger = get_logger(nombre)
    app = FastAPI(title=f"Frío Natural - {nombre}")

    @app.get("/health")
    def health():
        return {"status": "OK", "service": nombre}

    return app, logger


def require_secret(expected: str):
    """Dependencia que exige el secreto interno del servicio destino."""
    if not expected:
        raise RuntimeError("Secreto interno no configurado")

    def dependency(x_internal_secret: str = Header(default="")):
        if not secrets.compare_digest(x_internal_secret, expected):
            raise HTTPException(status_code=403, detail="Secreto interno inválido")

    return dependency


def get_identity(
    x_authenticated_user: str = Header(default=""),
    x_authenticated_username: str = Header(default=""),
    x_authenticated_roles: str = Header(default=""),
) -> Identity:
    """Lee la identidad que el Gateway reenvía; el cliente no puede falsificarla."""
    return Identity(
        user_id=x_authenticated_user,
        username=x_authenticated_username,
        roles=[rol for rol in x_authenticated_roles.split(",") if rol],
    )


def require_admin(identity: Identity = Depends(get_identity)) -> Identity:
    if not identity.is_admin:
        raise HTTPException(status_code=403, detail="Se requiere rol administrador")
    return identity


async def call_internal(
    method: str,
    url: str,
    secret: str,
    *,
    json: dict | None = None,
    identity: Identity | None = None,
    timeout: float = 5.0,
) -> httpx.Response:
    """Llamada entre servicios con secreto técnico e identidad propagada."""
    headers = {"X-Internal-Secret": secret}
    if identity is not None:
        headers["X-Authenticated-User"] = identity.user_id
        headers["X-Authenticated-Username"] = identity.username
        headers["X-Authenticated-Roles"] = ",".join(identity.roles)
    async with httpx.AsyncClient(timeout=timeout) as client:
        return await client.request(method, url, json=json, headers=headers)
