# Backend distribuido — Heladería Frío Natural (Entrega 3 v2)

Cuatro microservicios de negocio independientes, cada uno con su proceso, su secreto y su base SQLite, más Gateway, GraphQL, Analytics y un proveedor de pagos simulado.

## Servicios

| Servicio | Puerto interno | Responsabilidad | Base de datos |
|---|---|---|---|
| `clients-service` | 8100 | Usuarios PBKDF2, sesiones, introspección | `clients.db` |
| `inventory-service` | 9200 | Catálogo y reservas atómicas de stock | `inventory.db` |
| `orders-service` | 9300 | Pedidos, precios oficiales y compensación | `orders.db` |
| `payments-service` | 9400 | Intenciones de pago y callback firmado | `payments.db` |
| `payment-provider` | 9500 | Simula el cobro y envía callback HMAC | — |
| `graphql-service` | 8050 | Agregación entre Orders e Inventory | — |
| `analytics-service` | 50051 (gRPC) | Persistencia de ventas | `analytics.db` |
| `api-gateway` | 8000 (público) | Sesión, autorización, secretos y enrutamiento | — |

El frontend se sirve en `frontend` (nginx, puerto 8080). **Solo 8080 y 8000 están publicados en el host**; las redes `frontend-net` y `backend-net` separan la frontera de los servicios internos.

## Ejecutar

```powershell
# 1) Copiar .env.example a .env y rellenar los siete secretos con valores aleatorios.
python -c "import secrets; print(secrets.token_hex(24))"

# 2) Levantar desde la raíz de "entrega 3 v2" o desde backend.
docker compose up --build -d
docker compose ps
```

- Frontend: http://localhost:8080
- Gateway: http://localhost:8000
- Los demás puertos **no** son accesibles desde el host.

Usuarios de laboratorio: `ana/1234`, `matias/1234`, `christian/1234` (rol `user`) y `ernesto/admin123` (roles `user, admin`).

## Flujo vérificado

```powershell
# Login (cookie HttpOnly)
curl.exe -i -c c.txt -X POST localhost:8000/auth/login -H "Content-Type: application/json" -d '{"username":"ana","password":"1234"}'
# Catálogo real por el Gateway
curl.exe -b c.txt localhost:8000/api/products
# Crear pedido (precio calculado en Inventory)
curl.exe -b c.txt -X POST localhost:8000/api/orders -H "Content-Type: application/json" -d '{"items":[{"product_id":8,"quantity":2}]}'
# Pagar (callback firmado del proveedor)
curl.exe -b c.txt -X POST localhost:8000/api/payments/4
# Agregación GraphQL
curl.exe -b c.txt -X POST localhost:8000/graphql -H "Content-Type: application/json" -d '{"query":"{ orderSummary(id: 4) { id total estado detalles { cantidad product { name price } } } }"}'
# Bypass del Gateway bloqueado
curl.exe -i http://localhost:9000/products
```

## Pruebas y rendimiento

```powershell
pip install -r requirements-dev.txt
pytest -q          # 41 pruebas; salida guardada en resultados.txt
python benchmark.py   # resultados_benchmark.json
```

## Documentación

- `../EVIDENCIAS.md`: guía de demostración de los 14 puntos de la defensa técnica.
- `../arquitectura.dsl`: modelo C4 actualizado.
- `../docs/ADR-001-analitica-y-grpc.md`: decisión, demanda, alternativas y mediciones.

## Limitaciones declaradas

- Se asume **1 unidad vendida = 1 kg** para descontar `stock_kg`.
- El proveedor de pagos es simulado, pero la aprobación exige callback firmado con HMAC y coincidencia con el monto persistido.
- `LogSale` usa gRPC sin TLS; en producción debe cifrarse.
- El Gateway consulta Vault en cada petición (ver ADR).
