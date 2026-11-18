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
BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:9000")
AUTH_URL = os.getenv("AUTH_URL", "http://127.0.0.1:8100")
GRAPHQL_URL = os.getenv("GRAPHQL_URL", "http://graphql-service:8050/graphql")
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"  # true cuando haya HTTPS

# Orígenes permitidos para el contenedor frontend (nginx en :8080)
CORS_ORIGINS = [
    origen.strip()
    for origen in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:8080,http://127.0.0.1:8080,"
        "http://localhost:5500,http://127.0.0.1:5500",
    ).split(",")
    if origen.strip()
]

# El frontend (otro puerto) necesita CORS con credenciales para enviar la cookie
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if not VAULT_TOKEN:
    raise RuntimeError("VAULT_TOKEN no configurado")

COOKIE_NAME = "session_token"

logger.info(
    "Gateway iniciado: Vault=%s | Auth Service=%s | Backend=%s | GraphQL=%s | CORS=%s",
    VAULT_ADDR,
    AUTH_URL,
    BACKEND_URL,
    GRAPHQL_URL,
    ",".join(CORS_ORIGINS),
)


# ---------- Vault ----------
async def get_vault_secrets() -> dict:
    url = f"{VAULT_ADDR}/v1/secret/data/gateway"
    logger.info("Vault: solicitando secretos GET /v1/secret/data/gateway con X-Vault-Token")
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url, headers={"X-Vault-Token": VAULT_TOKEN})
    except httpx.RequestError as exc:
        logger.error("Vault: no fue posible conectar con %s (%s)", VAULT_ADDR, exc)
        raise HTTPException(status_code=500, detail="No fue posible acceder a Vault")
    if response.status_code != 200:
        logger.error("Vault: respondio HTTP %s al pedir los secretos", response.status_code)
        raise HTTPException(status_code=500, detail="No fue posible acceder a Vault")
    secretos = response.json()["data"]["data"]
    logger.info(
        "Vault: secretos recibidos OK -> %s (no se registran sus valores)",
        ", ".join(sorted(secretos)),
    )
    return secretos


# ---------- Auth Service ----------
async def call_auth(path: str, payload: dict, secret: str | None = None) -> httpx.Response:
    headers = {"X-Gateway-Auth-Secret": secret} if secret else {}
    logger.info(
        "Auth Service: enviando POST %s/%s%s",
        AUTH_URL,
        path,
        " con X-Gateway-Auth-Secret" if secret else "",
    )
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.post(f"{AUTH_URL}/{path}", json=payload, headers=headers)
    except httpx.RequestError as exc:
        logger.error("Auth Service: no disponible (%s)", exc)
        raise HTTPException(status_code=503, detail="Auth Service no disponible")
    logger.info("Auth Service: respondio POST /%s -> HTTP %s", path, response.status_code)
    return response


async def get_session(request: Request) -> dict:
    """Valida la cookie contra el Auth Service. Devuelve identidad + secretos."""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        logger.warning(
            "Sesion: %s %s sin cookie %s -> 401 (no se consulta al Auth Service)",
            request.method,
            request.url.path,
            COOKIE_NAME,
        )
        raise HTTPException(status_code=401, detail="Sesion requerida")

    logger.info(
        "Sesion: cookie %s presente en %s %s; se pedira validacion al Auth Service",
        COOKIE_NAME,
        request.method,
        request.url.path,
    )
    vault = await get_vault_secrets()
    response = await call_auth("introspect", {"token": token}, vault["auth_introspection_secret"])
    if response.status_code != 200:
        logger.error("Sesion: el Auth Service fallo la introspeccion (HTTP %s)", response.status_code)
        raise HTTPException(status_code=503, detail="Auth Service respondio con error")
    data = response.json()
    if not data.get("active"):
        logger.warning("Sesion: token inactivo o expirado -> 401")
        raise HTTPException(status_code=401, detail="Sesion invalida o expirada")

    logger.info(
        "Sesion: token validado por Auth Service -> user_id=%s username=%s roles=%s",
        data["user_id"],
        data["username"],
        data["roles"],
    )

    return {
        "token": token,
        "user_id": data["user_id"],
        "username": data["username"],
        "roles": data["roles"],
        "backend_secret": vault["backend_shared_secret"],
        "auth_secret": vault["auth_introspection_secret"],
    }


# ---------- Autorización ----------
def authorize(method: str, path: str, roles: list[str]):
    """Escribir/modificar/eliminar productos es solo para administradores."""
    recurso = path.strip("/").split("/")[0]
    if recurso == "products" and method != "GET":
        if "admin" not in roles:
            logger.warning(
                "Autorizacion: %s /%s DENEGADA para roles=%s (403, no se enruta al backend)",
                method,
                path,
                roles,
            )
            raise HTTPException(status_code=403, detail="Se requiere rol administrador")
        logger.info("Autorizacion: %s /%s PERMITIDA (rol admin presente)", method, path)
    else:
        logger.info("Autorizacion: %s /%s PERMITIDA (usuario autenticado)", method, path)


# ---------- Endpoints propios ----------
@app.get("/health")
def health():
    return {"status": "OK", "service": "API Gateway"}


@app.post("/auth/login")
async def login(request: Request):
    body = await request.json()
    logger.info("Login: recibido para usuario '%s'; se delega al Auth Service", body.get("username"))
    response = await call_auth("login", body)
    if response.status_code != 200:
        logger.warning(
            "Login: el Auth Service rechazo a '%s' (HTTP %s)",
            body.get("username"),
            response.status_code,
        )
        return JSONResponse(status_code=response.status_code, content=response.json())

    data = response.json()
    # El token NO se devuelve en el cuerpo: viaja solo en la cookie HttpOnly
    result = JSONResponse({"message": "Login exitoso", "expires_in": data["expires_in"]})
    result.set_cookie(
        COOKIE_NAME,
        data["access_token"],
        max_age=data["expires_in"],
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
    )
    logger.info(
        "Login: autenticacion OK para '%s'; se emite cookie %s HttpOnly (sin exponer el token)",
        body.get("username"),
        COOKIE_NAME,
    )
    return result


@app.get("/auth/me")
async def me(request: Request):
    session = await get_session(request)
    logger.info("Sesion actual consultada: username=%s roles=%s", session["username"], session["roles"])
    return {"user_id": session["user_id"], "username": session["username"], "roles": session["roles"]}


@app.post("/auth/logout")
async def logout(request: Request):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        logger.info("Logout: se solicita al Auth Service revocar la sesion")
        vault = await get_vault_secrets()
        await call_auth("logout", {"token": token}, vault["auth_introspection_secret"])
    else:
        logger.info("Logout: no habia cookie %s; solo se limpia el navegador", COOKIE_NAME)
    result = JSONResponse({"message": "Sesion cerrada"})
    result.delete_cookie(COOKIE_NAME)
    logger.info("Logout: cookie %s eliminada", COOKIE_NAME)
    return result

# ---------- Proxy hacia GraphQL ----------
@app.api_route("/graphql", methods=["GET", "POST"])
async def graphql_proxy(request: Request):
    # Validar sesión
    logger.info("GraphQL: %s /graphql recibido; validando sesion antes de enrutar", request.method)
    session = await get_session(request)

    headers = {
        "X-Gateway-Secret": session["backend_secret"],
        "X-Authenticated-User": session["user_id"],
        "X-Authenticated-Username": session["username"],
        "X-Authenticated-Roles": ",".join(session["roles"]),
    }
    if "content-type" in request.headers:
        headers["content-type"] = request.headers["content-type"]

    # Redirigir al servicio GraphQL privado
    logger.info(
        "GraphQL: enrutando %s /graphql -> %s con X-Gateway-Secret e identidad de %s",
        request.method,
        GRAPHQL_URL,
        session["username"],
    )
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            upstream = await client.request(
                method=request.method,
                url=GRAPHQL_URL,
                params=request.query_params,
                content=await request.body(),
                headers=headers,
            )
    except httpx.RequestError as exc:
        logger.error("GraphQL: servicio no disponible (%s)", exc)
        raise HTTPException(status_code=502, detail="Servicio GraphQL no disponible")

    logger.info("GraphQL: el servicio respondio HTTP %s", upstream.status_code)
    media = upstream.headers.get("content-type")
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers={"content-type": media} if media else {},
    )

# ---------- Proxy hacia el backend ----------
@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"])
async def proxy(path: str, request: Request):
    logger.info("API: %s /api/%s recibido; se valida la sesion con el Auth Service", request.method, path)
    session = await get_session(request)
    authorize(request.method, path, session["roles"])

    # Se construyen headers nuevos: los X-Authenticated-* que envíe el cliente nunca pasan
    headers = {
        "X-Gateway-Secret": session["backend_secret"],
        "X-Authenticated-User": session["user_id"],
        "X-Authenticated-Username": session["username"],
        "X-Authenticated-Roles": ",".join(session["roles"]),
    }
    if "content-type" in request.headers:
        headers["content-type"] = request.headers["content-type"]

    destino = f"{BACKEND_URL}/{path}"
    logger.info(
        "API: enrutando %s /api/%s -> %s con X-Gateway-Secret e identidad de %s",
        request.method,
        path,
        destino,
        session["username"],
    )
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            upstream = await client.request(
                method=request.method,
                url=destino,
                params=request.query_params,
                content=await request.body(),
                headers=headers,
            )
    except httpx.RequestError as exc:
        logger.error("API: backend no disponible para %s /api/%s (%s)", request.method, path, exc)
        raise HTTPException(status_code=502, detail="Backend no disponible")

    logger.info(
        "API: backend respondio %s /api/%s -> HTTP %s",
        request.method,
        path,
        upstream.status_code,
    )
    media = upstream.headers.get("content-type")
    return Response(
        content=upstream.content,
        status_code=upstream.status_code,
        headers={"content-type": media} if media else {},
    )
