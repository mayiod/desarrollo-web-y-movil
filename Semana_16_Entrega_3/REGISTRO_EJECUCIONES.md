# Registro de ejecuciones — Evaluación 3

## Ficha común

| Campo | Valor |
|---|---|
| Versión | `Semana_16_Entrega_3`, rama `main`, commit final (código en `cc95e38`) |
| Entorno | Docker Compose 5.5.1, 8 servicios de aplicación + Vault, redes `frontend-net`/`backend-net` |
| Navegador | Edge/Chromium local, viewport escritorio 1400 px de ancho |
| Preparación | `docker compose down -v` → `docker compose up --build -d` → espera 8 s |
| Datos | 11 productos y 3 pedidos ficticios sembrados; cuentas `ana`, `ernesto` |
| Ejecutor | Christian Ayo y Matías Catalán |
| Zona horaria | UTC (`2026-12-08T23:04Z` RUN01, `23:05Z` RUN02) |

## RUN01 — resultados

| Prueba | Esperado | Observado | Estado |
|---|---|---|---|
| P01 | 200, cookie HttpOnly, 11 productos | 200, HttpOnly=True, 11 productos, stock 12,0 | Aprobada |
| P02 | 401 | 401 | Aprobada |
| P03 | 409 sin cambio de stock | 409 "Stock insuficiente para el producto 8" | Aprobada |
| P04 | 201, total 5600 desde servidor | 201, pedido #5, total 5600, precio unitario 2800 | Aprobada |
| P05 | 403 | 403 | Aprobada |
| P06 | `aprobado`/`confirmado` | pago `fc1f7b7f…`, pedido #5, `confirmado: true` | Aprobada |
| P08 | 404 | 404 | Aprobada |
| P09 | Panel admin con inventario | 11 filas desde SQLite con `ernesto` | Aprobada |
| P10 | 200 y stock persistido | 200; stock #8 de 4,5 a 8,0 kg | Aprobada |
| P11 | GraphQL en perfil | `misPedidos` con pedidos #1 y #5, nombres y totales | Aprobada |
| P12 | Fila en `ventas` | `(5, 5600)` en `analytics.db` | Aprobada |
| P13 | Sesión viva tras reinicio | 200 con `USR-001` tras `restart clients-service` | Aprobada |

Fuente: `evidencias/E3_RUN01_resultados.txt`, `E3_RUN01_*.log` (cuando corresponda).

## RUN02 — repetibilidad

Mismo protocolo y estado inicial. Resultados idénticos en todos los códigos, montos, identificadores de pedido y filas de base. Únicas diferencias: el UUID del pago (`347370b8…` frente a `fc1f7b7f…`) y los segundos de actividad de los contenedores. Fuente: `evidencias/E3_RUN02_resultados.txt` y `E3_RUN02_*.log`.

Esto acredita **repetibilidad básica**, no disponibilidad ni confiabilidad de producción.

## P07 — fallo de dependencia controlado

`docker compose stop inventory-service` → `POST /api/orders` devolvió **502** con `{"detail":"Inventory no disponible"}`; al reiniciar, el stock seguía en 8,0 kg (sin descuento huérfano). Fuente: `evidencias/E3_PRUEBAS_EXTRA.txt`.

## INC-01

| Campo | Contenido |
|---|---|
| ID | INC-01 |
| Origen | Integración de la pasarela con el contrato nuevo de pagos |
| Síntoma | `Cannot read properties of undefined (reading 'id')` después de "Pago aprobado" |
| Impacto | El usuario ve un error aunque el pago se aprobó en servidor |
| Reproducción | Pasarela → pago con `ana` |
| Evidencia | Captura de la versión anterior y log del navegador |
| Causa confirmada | El cliente leía `resultado.order.id`; el servicio devuelve `pedido_id` y `monto` |
| Corrección | Commit `e9d97da`; uso de `resultado.pedido_id`, `monto`, `estado` y `confirmado` |
| Repetición | P06 en RUN01 y RUN02: "¡Pago aprobado! Pedido #5 — $5.600 CLP" |
| Estado | Cerrada |

## Conteos

| Estado | Cantidad |
|---|---|
| Aprobadas | 13 |
| Fallidas | 0 |
| Bloqueadas | 0 |
| No ejecutadas | 0 |

Las pruebas de rechazo (P02, P03, P05, P08) se cuentan como aprobadas porque el sistema rechazó correctamente.

## Pendientes de ejecución

- **Viewport móvil:** no ejecutado con emulación en este entorno. Se entrega el procedimiento manual para la defensa y se declara como amenaza a la validez en el informe.
- **Carga sobre GraphQL:** sin objetivo ni medición; no se concluye sobre ese escenario.
