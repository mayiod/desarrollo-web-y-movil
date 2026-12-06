# Evidencias — Semana 14 Entrega 2

Guía para demostrar los 5 puntos pedidos. Todo se prueba en el navegador y en los logs de `docker compose`.

> En la carpeta `evidencias/` ya hay archivos generados en una corrida real:
> `01-frontend-api-gateway.png`, `01-frontend-network.txt`, `02-api-gateway.log`, `03-auth-service.log` y `04-backend-api.log`.

## 0. Levantar el sistema

Desde la raíz del proyecto (`Semana_14_Entrega_2`) **o** desde `backend`:

```powershell
docker compose up --build -d
docker compose ps
```

| Servicio | URL |
|---|---|
| Frontend (nginx) | http://localhost:8080 |
| API Gateway | http://localhost:8000 |
| Auth Service | http://localhost:8100 |
| Backend API | http://localhost:9000 |
| Vault | http://localhost:8200 |

Para seguir los logs en vivo: `docker compose logs -f`.

---

## 1) Contenedor Frontend — el navegador llama al API Gateway

1. Abrir http://localhost:8080 en el navegador.
2. Abrir **Inspeccionar (F12) → pestaña Network/Red**.
3. Filtrar por `8000`.
4. Hacer clic en el ícono de usuario, ingresar `ana` / `1234` y presionar **Ingresar**.
5. Opcional: presionar **Consultar catálogo vía Gateway**.

En Network deben verse llamadas al Gateway (no al backend ni al Auth Service):

| Método | URL | Origen |
|---|---|---|
| `POST` | `http://localhost:8000/auth/login` | formulario de login |
| `GET` | `http://localhost:8000/auth/me` | comprobación de sesión al cargar |
| `GET` | `http://localhost:8000/api/products` | botón "Consultar catálogo vía Gateway" / login |

Evidencia a capturar: **captura de pantalla de Network mostrando esas URLs en `localhost:8000`** (con estado 200 y la columna de tipo `fetch`). El frontend **no** llama a `:9000` ni a `:8100`.

> El contenedor del frontend es `frontend` (nginx, puerto 8080) y su cliente está en `frontend/js/api.js`.

---

## 2) Contenedor API Gateway — validación y enrutamiento

```powershell
docker logs api-gateway --tail 80
```

Debe verse la secuencia completa. Ejemplo real de una consulta al catálogo:

```
[api-gateway] API: GET /api/products recibido; se valida la sesion con el Auth Service
[api-gateway] Sesion: cookie session_token presente en GET /api/products; se pedira validacion al Auth Service
[api-gateway] Vault: solicitando secretos GET /v1/secret/data/gateway con X-Vault-Token
[api-gateway] Vault: secretos recibidos OK -> auth_introspection_secret, backend_shared_secret (no se registran sus valores)
[api-gateway] Auth Service: enviando POST http://auth-service:8100/introspect con X-Gateway-Auth-Secret
[api-gateway] Auth Service: respondio POST /introspect -> HTTP 200
[api-gateway] Sesion: token validado por Auth Service -> user_id=USR-001 username=ana roles=['user']
[api-gateway] Autorizacion: GET /products PERMITIDA (lectura autenticada)
[api-gateway] API: enrutando GET /api/products -> http://backend-api:9000/products con X-Gateway-Secret e identidad de ana
[api-gateway] API: backend respondio GET /api/products -> HTTP 200
```

Esto demuestra las dos cosas que pide el punto:

- **Validación**: pidió los secretos a **Vault** (`:8200`) y validó la sesión en el **Auth Service** (`POST /introspect`).
- **Enrutamiento**: reenvió la llamada al **Backend API** (`:9000`), y también enruta `/graphql` a `graphql-service:8050`.

Evidencia a capturar: **captura de `docker logs api-gateway`** con las líneas de Vault + Auth + enrutamiento. Si se ejecuta el flujo GraphQL también aparece:

```
[api-gateway] GraphQL: enrutando POST /graphql -> http://graphql-service:8050/graphql con X-Gateway-Secret e identidad de ana
```

---

## 3) Contenedor Auth Service — validación antes del enrutamiento

```powershell
docker logs auth-service --tail 80
```

Salida esperada:

```
[auth-service] POST /login recibido para usuario 'ana'
[auth-service] Credenciales VALIDAS para 'ana': user_id=USR-001 roles=['user']; sesion creada por 900 s (token a03ea501...)
[auth-service] POST /introspect recibido del API Gateway (token a03ea501...)
[auth-service] X-Gateway-Auth-Secret del API Gateway validado correctamente
[auth-service] Introspeccion: token a03ea501... ACTIVO -> user_id=USR-001 username=ana roles=['user']
```

- La autenticación ocurre en `POST /login`.
- La autorización/validación de sesión ocurre en `POST /introspect`, **antes** de que el Gateway enrute al backend (`gateway.py: get_session()` se ejecuta antes de `proxy()`).
- El secreto compartido del Gateway también se valida (`X-Gateway-Auth-Secret`).

Evidencia a capturar: **captura de `docker logs auth-service`** mostrando `Credenciales VALIDAS` y `Introspeccion ... ACTIVO`.

---

## 4) Contenedor Backend — facilitó o impidió la llamada según los secretos

El backend solo acepta peticiones que traigan `X-Gateway-Secret` con el valor compartido (cargado desde Vault en el Gateway).

**Llamada permitida** (el Gateway la reenvía con el secreto correcto):

```powershell
docker logs backend-api --tail 80
```

```
[backend-api] Secreto de Gateway VALIDO en GET /products -> llamada permitida
```

**Llamada bloqueada** (acceso directo al backend sin secreto):

```powershell
curl.exe -i http://localhost:9000/products
```

Respuesta: `HTTP/1.1 403 Forbidden`. En el log aparece:

```
[backend-api] Secreto de Gateway INVALIDO en GET /products -> 403: llamada bloqueada (acceso directo al backend)
```

Evidencia a capturar: las **dos capturas** (llamada permitida y llamada bloqueada) o una sola captura del log con ambas líneas más la respuesta `403` en consola.

---

## 5) Persistencia — consultas y modificaciones en SQLite

Todas las sentencias SQL quedan registradas con la etiqueta `[persistencia]` en el log del contenedor `backend-api`:

```powershell
docker logs backend-api --tail 120
```

**Consulta** (al abrir el catálogo desde el frontend):

```
[persistencia] DB -> SELECT * FROM flavors WHERE 1=1 ORDER BY id
```

**Modificación** (crear un pedido y pagarlo). La forma más simple es ejecutar el flujo ya incluido dentro del contenedor del Gateway:

```powershell
docker exec -it api-gateway python verificar.py
```

Luego revisar el log del backend:

```
[backend-api] Secreto de Gateway VALIDO en POST /orders -> llamada permitida
[persistencia] DB -> INSERT INTO pedidos (user_id, total, fecha, estado) VALUES ('USR-001', 9000, datetime('now'), 'pendiente')
[persistencia] DB -> INSERT INTO detalle_pedido (pedido_id, flavor_id, cantidad, precio_unitario) VALUES (4, 1, 2, 4500)
[persistencia] DB -> COMMIT
[backend-api] Secreto de Gateway VALIDO en POST /payments/4 -> llamada permitida
[persistencia] DB -> UPDATE pedidos SET estado = 'pagado' WHERE id = 4
[persistencia] DB -> COMMIT
[backend-api] Pagos: pedido 4 actualizado a estado 'pagado' (total=9000)
```

Evidencia a capturar: **captura de `docker logs backend-api`** con las líneas `INSERT`, `UPDATE` y `COMMIT` (y `SELECT` si se hizo la consulta del catálogo).

---

## Resumen

| # | Contenedor | Dónde se ve | Qué demuestra |
|---|---|---|---|
| 1 | `frontend` (nginx :8080) | Network del navegador | Llamadas `fetch` a `http://localhost:8000/...` |
| 2 | `api-gateway` | `docker logs api-gateway` | Pide secretos a Vault, valida en Auth Service y enruta al backend |
| 3 | `auth-service` | `docker logs auth-service` | Credenciales válidas + introspección activa antes del enrutamiento |
| 4 | `backend-api` | `docker logs backend-api` | Secreto válido → permite; secreto inválido/ausente → 403 |
| 5 | `backend-api` (`[persistencia]`) | `docker logs backend-api` | `SELECT`, `INSERT` y `UPDATE` reales sobre SQLite |

## Comandos útiles

```powershell
docker compose logs -f api-gateway auth-service backend-api
docker exec -it api-gateway python verificar.py
curl.exe -i http://localhost:9000/products
```
