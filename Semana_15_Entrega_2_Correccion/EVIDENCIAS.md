# Evidencias — Entrega 3 v2 (defensa técnica)

Guía para demostrar los 14 comprobaciones del checklist. Todo se ejecuta con `docker compose` desde la raíz de `entrega 3 v2`.

```powershell
docker compose up --build -d
docker compose ps
```

> Resultados reales de la corrida de verificación: 8 servicios de aplicación + Vault, solo los puertos 8080 y 8000 publicados; 41/41 pruebas aprobadas; p95 de 239,49 ms sobre 120 peticiones.

## 1. Diagrama actualizado y correspondencia con el código

Abrir `arquitectura.dsl`: los contenedores Inventory, Orders, Clients, Payments, Gateway, GraphQL, Analytics y Provider coinciden con `docker compose ps`.

```powershell
docker compose ps --format 'table {{.Service}}\t{{.Status}}\t{{.Ports}}'
```

## 2. Los cuatro microservicios se ejecutan independientemente

```powershell
docker compose logs clients-service --tail 5
docker compose logs inventory-service --tail 5
docker compose logs orders-service --tail 5
docker compose logs payments-service --tail 5
```

Cada log tiene un prefijo distinto (`[Clients Service]`, `[Inventory Service]`, `[Orders Service]`, `[Payments Service]`) y cuatro bases SQLite separadas.

## 3. Persistencia tras reinicio

```powershell
docker compose exec -T payments-service python -c "import sqlite3; print(sqlite3.connect('/data/clients.db').execute('select count(*) from usuarios').fetchone()[0])"
docker compose restart clients-service
# La sesión obtenida antes del reinicio sigue activa:
curl.exe -b c.txt http://localhost:8000/auth/me
```

Verificado: HTTP 200 con `user_id=USR-001` después de reiniciar `clients-service`.

## 4. Autenticación: válidas e inválidas diferenciadas

```powershell
curl.exe -i -X POST localhost:8000/auth/login -H "Content-Type: application/json" -d '{"username":"ana","password":"1234"}'   # 200
curl.exe -i -X POST localhost:8000/auth/login -H "Content-Type: application/json" -d '{"username":"ana","password":"mala"}'   # 401
```

Contraseñas PBKDF2-SHA256 de 200.000 iteraciones; `auth_service.py` antiguo fue eliminado.

## 5. Autorización por rol

```powershell
curl.exe -i -b c.txt -X DELETE localhost:8000/api/products/11   # 403 con ana (user)
curl.exe -i -c e.txt -X POST localhost:8000/auth/login -H "Content-Type: application/json" -d '{"username":"ernesto","password":"admin123"}'
curl.exe -i -b e.txt -X DELETE localhost:8000/api/products/11   # 200 con ernesto (admin)
```

## 6. Propiedad de recursos

```powershell
curl.exe -i -b c.txt http://localhost:8000/api/orders/2   # 404: pedido de otro usuario
```

`orders-service` filtra por `user_id` propagado por el Gateway; el administrador ve todos.

## 7. Integridad de precios

```powershell
curl.exe -b c.txt -X POST localhost:8000/api/orders -H "Content-Type: application/json" -d '{"items":[{"product_id":8,"quantity":2}]}'
```

El total devuelto (5600) se calcula en `inventory-service` desde `flavors.price`; el cliente solo envía `product_id` y `quantity`.

## 8. Reserva de stock y compensación

```powershell
curl.exe -b c.txt -X POST localhost:8000/api/orders -H "Content-Type: application/json" -d '{"items":[{"product_id":11,"quantity":99}]}'   # 409
docker compose logs inventory-service | Select-String 'Stock insuficiente'
docker compose exec -T payments-service python -c "import sqlite3; print(sqlite3.connect('/data/inventory.db').execute('select stock_kg from flavors where id=11').fetchone()[0])"
```

La reserva usa `UPDATE ... WHERE stock_kg >= ?` en transacción; si Orders falla, llama a `/reservations/{id}/release` y devuelve el stock.

## 9. Pagos con confirmación autorizada

```powershell
curl.exe -i -b c.txt -X POST localhost:8000/api/payments/4
docker compose logs payment-provider | Select-String 'callback firmado'
docker compose logs payments-service | Select-String 'aprobado por callback'
```

Una llamada directa del cliente no puede marcar `pagado`: el callback debe traer `X-Provider-Signature` válida (HMAC) y el monto debe coincidir con la intención persistida. Hay pruebas de firma inválida y monto manipulado en `tests/test_payments.py`.

## 10. API Gateway como frontera

```powershell
curl.exe -i http://localhost:9000/products          # fallo de conexión: puerto no publicado
curl.exe -i -X POST localhost:8000/graphql ...      # 403 dentro del body sin sesión
docker compose logs api-gateway | Select-String 'Vault: secretos recibidos OK'
```

El Gateway obtiene secretos de Vault, valida la sesión en Clients, regenera las cabeceras de identidad y enruta con un secreto distinto por servicio.

## 11. GraphQL entre servicios independientes

```powershell
curl.exe -b c.txt -X POST localhost:8000/graphql -H "Content-Type: application/json" -d '{"query":"{ orderSummary(id: 4) { id total estado detalles { cantidad product { name price } } } }"}'
docker compose logs orders-service | Select-String 'GET /orders'
docker compose logs inventory-service | Select-String 'GET /products'
```

La misma consulta produce tráfico en **dos contenedores distintos**.

## 12. Reproducibilidad

- `.env.example` documenta las siete variables; `.env` no se versiona.
- `docker compose up --build -d` funciona desde cero.
- Bootstrap está en `frontend/vendor/`: el frontend no depende de internet.

## 13. Pruebas con aserciones y resultados verificables

```powershell
cd backend
pip install -r requirements-dev.txt
pytest -q
```

Salida guardada en `backend/resultados.txt`: **41 passed**.

## 14. Decisión y limitaciones

`docs/ADR-001-analitica-y-grpc.md` contiene demanda supuestada, p95 medido (239,49 ms), alternativas descartadas y deuda conocida (Vault por petición, gRPC sin TLS, expiración de reservas, 1 unidad = 1 kg).

## Archivos de evidencia generados en la corrida real (2026-12-04)

| Archivo | Contenido |
|---|---|
| `evidencias/05-login-catalogo-v2.png` | Navegador con sesión `ana` y 11 productos recibidos vía `:8000` |
| `evidencias/06-pago-aprobado-v2.png` | Pasarela con "¡Pago aprobado! Pedido #8 — $2.800 CLP — pago aprobado y pedido confirmado" |
| `evidencias/07-api-gateway-v2.log` | Vault → introspección → enrutamiento a los cuatro servicios |
| `evidencias/08-clients-service-v2.log` | Login válido, sesión persistida e introspección |
| `evidencias/09-inventory-service-v2.log` | Reserva confirmada con total calculado en servidor |
| `evidencias/10-orders-service-v2.log` | Pedido 8 confirmado como pagado |
| `evidencias/11-payments-service-v2.log` | Pago aprobado por callback firmado del proveedor |
| `evidencias/12-provider-v2.log` | Callback HMAC enviado |
| `evidencias/13-analytics-v2.log` | `Venta persistida #5 -> pedido 8 por $2800` |
| `backend/resultados.txt` | `41 passed` de pytest |
| `backend/resultados_benchmark.json` | p50 182,72 ms · p95 239,49 ms · 120/200 HTTP |
