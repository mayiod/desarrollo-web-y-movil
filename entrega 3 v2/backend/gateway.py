"""API Gateway de Frío Natural.

Único punto de entrada: valida la sesión contra Clients, pide los secretos a
Vault, autoriza por rol y enruta a Inventory, Orders, Payments o GraphQL con
credenciales técnicas distintas por servicio.
"""
import os

import httpx
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from log_setup import get_logger

logger = get_logger("api-gateway")
app = FastAPI(title="API Gateway - Frío Natural")

VAULT_ADDR = os.getenv("VAULT_ADDR", "http://127.0.0.1:8200")
VAULT_TOKEN = os.getenv("VAULT_TOKEN")
CLIENTS_URL = os.getenv("CLIENTS_URL", "http://127.0.0.1:8100")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://127.0.0.1:9200")
ORDERS_URL = os.getenv("ORDERS_URL", "http://127.0.0.1:9300")
PAYMENTS_URL = os.getenv("PAYMENTS_URL", "http://127.0.0.1:9400")
GRAPHQL_URL = os.getenv("GRAPHQL_URL", "http://127.0.0.1:8050/graphql")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"
COOKIE_NAME = "session_token"

CORS_ORIGINS = [
    origen.strip()
    for origen in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8080,http://127.0.0.1:8080,http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if origen.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if not VAULT_TOKEN:
    raise RuntimeError("VAULT_TOKEN no configurado")

# prefijo de la ruta pública -> (nombre del secreto, URL del servicio)
DESTINOS = {
    "products": ("inventory_secret", INVENTORY_URL),
    "store-info": ("inventory_secret", INVENTORY_URL),
    "orders": ("orders_secret", ORDERS_URL),
    "payments": ("payments_secret", PAYMENTS_URL),
}

logger.info(
    "Gateway iniciado: Vault=%s | Clients=%s | Inventory=%s | Orders=%s | Payments=%s | GraphQL=%s",
    VAULT_ADDR,
    CLIENTS_URL,
    INVENTORY_URL,
    ORDERS_URL,
    PAYMENTS_URL,
    GRAPHQL_URL,
)


async def get_vault_secrets() -> dict:
    url = f"{VAULT_ADDR}/v1/secret/data/services"
    logger.info("Vault: solicitando secretos GET /v1/secret/data/services")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            respuesta = await client.get(url, headers={"X-Vault-Token": VAULT_TOKEN})
    except httpx.RequestError as exc:
        logger.error("Vault: no fue posible conectar (%s)", exc)
        raise HTTPException(status_code=500, detail="No fue posible acceder a Vault") from exc
    if respuesta.status_code != 200:
        logger.error("Vault: respondió HTTP %s", respuesta.status_code)
        raise HTTPException(status_code=500, detail="No fue posible acceder a Vault")
    secretos = respuesta.json()["data"]["data"]
    logger.info("Vault: secretos recibidos OK -> %s (sin valores)", ", ".join(sorted(secretos)))
    return secretos


async def call_internal(method: str, url: str, payload: dict | None = None, secret: str | None = None) -> httpx.Response:
    headers = {"X-Internal-Secret": secret} if secret else {}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            return await client.request(method, url, json=payload, headers=headers)
    except httpx.RequestError as exc:
        logger.error("Servicio no disponible en %s (%s)", url, exc)
        raise HTTPException(status_code=502, detail="Servicio no disponible") from exc


async def get_session(request: Request) -> dict:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        logger.warning("Sesión: %s %s sin cookie -> 401", request.method, request.url.path)
        raise HTTPException(status_code=401, detail="Sesión requerida")
    secretos = await get_vault_secrets()
    respuesta = await call_internal(
        "POST",
        f"{CLIENTS_URL}/introspect",
        {"token": token},
        secretos["clients_secret"],
    )
    if respuesta.status_code != 200:
        raise HTTPException(status_code=503, detail="Clients respondió con error")
    datos = respuesta.json()
    if not datos.get("active"):
        logger.warning("Sesión: token inactivo o expirado -> 401")
        raise HTTPException(status_code=401, detail="Sesión inválida o expirada")
    logger.info(
        "Sesión válida: user_id=%s username=%s roles=%s",
        datos["user_id"],
        datos["username"],
        datos["roles"],
    )
    return {"identidad": datos, "secretos": secretos}


def authorize(method: str, path: str, roles: list[str]):
    recurso = path.strip("/").split("/")[0]
    if recurso == "products" and method != "GET" and "admin" not in roles:
        logger.warning("Autorización: %s /%s DENEGADA para roles=%s", method, path, roles)
        raise HTTPException(status_code=403, detail="Se requiere rol administrador")
    logger.info("Autorización: %s /%s PERMITIDA", method, path)


def headers_de_identidad(identidad: dict) -> dict:
    return {
        "X-Authenticated-User": identidad["user_id"],
        "X-Authenticated-Username": identidad["username"],
        "X-Authenticated-Roles": ",".join(identidad["roles"]),
    }


async def proxy(request: Request, url: str, secret: str | None, identidad: dict | None) -> Response:
    headers = {}
    if secret:
        headers["X-Internal-Secret"] = secret
    if identidad:
        headers.update(headers_de_identidad(identidad))
    if "content-type" in request.headers:
        headers["content-type"] = request.headers["content-type"]
    logger.info("Enrutando %s %s -> %s", request.method, request.url.path, url)
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            upstream = await client.request(
                method=request.method,
                url=url,
                params=request.query_params,
                content=await request.body(),
                headers=headers,
            )
    except httpx.RequestError as exc:
        logger.error("Servicio no disponible en %s (%s)", url, exc)
        raise HTTPException(status_code=502, detail="Servicio no disponible") from exc
    media = upstream.headers.get("content-type")
    return Response(content=upstream.content, status_code=upstream.status_code, headers={"content-type": media} if media else {})


@app.get("/health")
def health():
    return {"status": "OK", "service": "API Gateway"}


@app.post("/auth/login")
async def login(request: Request):
    body = await request.json()
    logger.info("Login: recibido para '%s'; se delega a Clients", body.get("username"))
    respuesta = await call_internal("POST", f"{CLIENTS_URL}/login", body)
    if respuesta.status_code != 200:
        return JSONResponse(status_code=respuesta.status_code, content=respuesta.json())
    datos = respuesta.json()
    resultado = JSONResponse({"message": "Login exitoso", "expires_in": datos["expires_in"]})
    resultado.set_cookie(
        COOKIE_NAME,
        datos["access_token"],
        max_age=datos["expires_in"],
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )
    logger.info("Login OK para '%s'; cookie HttpOnly emitida", body.get("username"))
    return resultado


@app.get("/auth/me")
async def me(request: Request):
    sesion = await get_session(request)
    return sesion["identidad"]


@app.post("/auth/logout")
async def logout(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        secretos = await get_vault_secrets()
        await call_internal("POST", f"{CLIENTS_URL}/logout", {"token": token}, secretos["clients_secret"])
    resultado = JSONResponse({"message": "Sesión cerrada"})
    resultado.delete_cookie(COOKIE_NAME)
    return resultado


@app.api_route("/graphql", methods=["GET", "POST"])
async def graphql(request: Request):
    sesion = await get_session(request)
    respuesta = await proxy(request, GRAPHQL_URL, sesion["secretos"]["graphql_secret"], sesion["identidad"])
    logger.info("GraphQL: servicio respondió HTTP %s", respuesta.status_code)
    return respuesta


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def enrutar(path: str, request: Request):
    sesion = await get_session(request)
    authorize(request.method, path, sesion["identidad"]["roles"])
    recurso = path.strip("/").split("/")[0]
    if recurso not in DESTINOS:
        raise HTTPException(status_code=404, detail="Recurso no enrutado por el Gateway")
    nombre_secreto, base_url = DESTINOS[recurso]
    url = f"{base_url}/{path}"
    respuesta = await proxy(request, url, sesion["secretos"][nombre_secreto], sesion["identidad"])
    logger.info("API: %s /api/%s -> HTTP %s", request.method, path, respuesta.status_code)
    return respuesta
