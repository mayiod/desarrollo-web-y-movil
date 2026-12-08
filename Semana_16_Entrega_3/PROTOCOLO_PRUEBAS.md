# Protocolo de pruebas — Evaluación 3

**Versión del protocolo:** 1.0 · 2026-12-08 · revisado por ambos integrantes antes de ejecutar
**Regla:** el resultado esperado se escribió antes de la ejecución. Los rechazos previstos cuentan como aprobados.

## Criterios de aceptación

| CA | Criterio observable |
|---|---|
| CA01 | La pantalla de catálogo muestra nombre, precio y `stock_kg` devueltos por `/api/products`; sin sesión no muestra datos del servicio |
| CA02 | Un pedido válido queda persistido con total calculado en Inventory; el pago queda `aprobado` y `confirmado: true`; la reserva descuenta stock |
| CA03 | Un usuario solo ve sus pedidos; un pedido ajeno devuelve 404; el panel admin solo se abre con rol `admin` |
| CA04 | El perfil muestra pedidos agregados por GraphQL desde Orders e Inventory, con nombres de producto y montos coherentes |
| CA05 | Tras un pago, `analytics.db` contiene una fila `ventas` con el mismo `pedido_id` y total |

## Fichas de prueba

| ID | CA | Escenario | Precondición | Procedimiento | Resultado esperado | Verificación | Restauración |
|---|---|---|---|---|---|---|---|
| P01 | CA01 | Éxito | Versión final de `main`, sin sesión | Login `ana` en interfaz; consultar catálogo | 200; cookie HttpOnly; 11 productos con stock real | E01 + `api/products` en Network | `FrioApi.logout()` |
| P02 | CA01 | Rechazo | Sin sesión | Login con contraseña inválida | 401 | `RUN01_resultados.txt` | Ninguna |
| P03 | CA01 | Límite | Producto #8 con 7,5 kg | Pedir 99 unidades | 409 y stock sin cambios | E3_RUN01_resultados.txt | Ninguna |
| P04 | CA02 | Éxito | Sesión `ana`, producto #8 | Pedir 2 unidades desde la pasarela | 201; total 5600 desde servidor | E03 + BD `orders.db` | `down -v` |
| P05 | CA02 | Rechazo | Pago aprobado | Callback con firma inválida | 403 y sin cambio de estado | E3_RUN01_resultados.txt | Ninguna |
| P06 | CA02 | Éxito | Pedido pendiente | Pagar desde la pasarela | `aprobado`, `confirmado: true` | E03 + log de `payments-service` | `down -v` |
| P07 | CA02 | Fallo | Inventory detenido | Crear pedido | 502, sin pedido huérfano | `E3_PRUEBAS_EXTRA.txt` | `docker compose start inventory-service` |
| P08 | CA03 | Rechazo | Sesión `ana` | Consultar pedido #2 (de otro usuario) | 404 sin datos | E3_RUN01_resultados.txt | Ninguna |
| P09 | CA03 | Éxito | Sesión `ernesto` | Abrir panel admin | Vista con inventario desde SQLite; `ana` no la ve | E07 | Logout |
| P10 | CA03 | Límite | Sesión admin | Cambiar stock de #8 a 8,0 kg | 200 y valor persistido | `E3_PRUEBAS_EXTRA.txt` | Reponer desde `down -v` |
| P11 | CA04 | Éxito | Pedidos existentes | Abrir "Mi perfil" | Query `misPedidos` en Network; pedidos con nombres y totales | E06 + logs de Orders e Inventory | Ninguna |
| P12 | CA05 | Éxito | Pago P06 | Consultar `analytics.db` | Fila con `pedido_id` y total | E3_RUN01_resultados.txt | `down -v` |
| P13 | CA01 | Recuperación | Sesión válida | Reiniciar `clients-service` y repetir `/auth/me` | 200 con la misma identidad | `E3_PRUEBAS_EXTRA.txt` | Ninguna |

## Objetivos de carga previamente definidos

Tomados del ADR de la Unidad 2 y registrados antes de ejecutar:

- Escenario: `GET /api/products` autenticado, 120 peticiones, concurrencia 10.
- Objetivo: p95 < 500 ms.
- Resultado: p95 239,49 ms, 120/200 (`backend/resultados_benchmark.json`).
- No se estableció objetivo para GraphQL ni para concurrencia masiva; por ello no se concluye sobre esos escenarios.

## Control de cambios del protocolo

| Fecha | Cambio | Motivo | Pruebas a repetir |
|---|---|---|---|
| 2026-12-08 | Se agrega P11 para GraphQL en pantalla | El perfil usaba REST y la guía exige consumir la agregación desde una pantalla | P11, regresión P04/P06 |
| 2026-12-08 | Se agrega P13 | Verificar persistencia de sesiones en la versión E3 | P13 |
