# Bitácora de integración — Evaluación 3

| Fecha | Incremento / commit | Flujo | Diferencia encontrada | Cambio | Prueba asociada | Estado |
|---|---|---|---|---|---|---|
| 2026-11-17 | `ea62e53` copia base | — | Backend original con dominios agrupados | Copia de trabajo aislada | Estructura verificada | Cerrado |
| 2026-11-18 | `8b5119c` Clients | F03 | Usuarios/sesiones en memoria | BD `clients.db` + PBKDF2 | P01, P13 | Cerrado |
| 2026-11-18 | `4c352c3` Inventory | F01/F02 | Stock sin reservas | Reserva atómica y liberación | P03 | Cerrado |
| 2026-11-18 | `872a1c0` Orders | F02 | Totales dependían del cliente | Precio desde Inventory | P04 | Cerrado |
| 2026-11-19 | `c5d05ae` Payments | F02 | Pago directo sin verificación | Callback HMAC + idempotencia | P05, P06 | Cerrado |
| 2026-11-19 | `9e6e246` Gateway | F02/F03 | Enrutamiento único | Secretos por servicio + autorización | P01, P08, P09 | Cerrado |
| 2026-11-19 | `698ba11` GraphQL/Analytics | F04/F05 | GraphQL sobre una sola fuente; analítica en stdout | `order_summary` y `LogSale` persistente | P11, P12 | Cerrado |
| 2026-11-19 | `ddf8c2f` Compose | global | Puertos internos expuestos | Redes `frontend-net`/`backend-net` | `docker compose ps` | Cerrado |
| 2026-11-20 | `987d0f2` Frontend | F01 | Bootstrap por CDN e iconos sin teclado | Bootstrap local y accesibilidad | Revisión manual | Cerrado |
| 2026-11-20 | `e9d97da` INC-01 | F02 | `resultado.order.id` no existe en el contrato de pagos | Usar `pedido_id`/`monto` | Repetición P06 | Cerrado |
| 2026-12-05 | `211781f` merge | global | Ramas paralelas | Integración en `main` | Regresión completa | Cerrado |
| 2026-12-07 | `9490bc6`, `beedc75` | F01/F03 | Catálogo con datos locales; sin perfil/admin | Stock real, perfil y panel admin | P01, P09, P10 | Cerrado |
| 2026-12-08 | **`cc95e38`** | F04 | GraphQL no era consumido por ninguna pantalla; el perfil usaba REST | `misPedidos` en el resolver y consumo desde `tienda.js` | P11 + regresión P04/P06 | Cerrado |

## Regresión ejecutada antes de grabar

- `pytest -q`: **42 passed** (una prueba nueva cubre `misPedidos`).
- `RUN01` y `RUN02`: 13 pruebas distintas, resultados idénticos salvo el UUID del pago y el tiempo de actividad de los contenedores.
- Corrección del versionado de scripts (`?v=9`) para evitar caché del navegador durante la grabación.
- Problema detectado y corregido antes de grabar: Strawberry expone `flavorId`, no `flavor_id`; la query del perfil se ajustó y se verificó en navegador real.
