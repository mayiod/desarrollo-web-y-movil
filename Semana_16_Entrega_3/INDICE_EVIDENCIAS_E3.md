# Índice de evidencias — Evaluación 3

Todas las rutas son relativas a `Semana_16_Entrega_3/`.

| ID | Archivo | Prueba | Ejecución | Qué comprueba |
|---|---|---|---|---|
| E01 | `evidencias/E3_E01_catalogo.png` | P01 | RUN01 | Catálogo con 11 productos y stock real desde SQLite, sesión `ana` |
| E02 | — | P01 | — | **No ejecutado**: viewport móvil pendiente |
| E03 | `evidencias/E3_E03_pago_aprobado.png` | P04, P06 | RUN01/defensa | Pasarela con "¡Pago aprobado! Pedido #6 — $2.800 CLP" |
| E04 | `evidencias/E3_RUN02_inventory-service.log` | P03, P04 | RUN02 | Reserva confirmada y cálculo del total en servidor |
| E05 | `evidencias/E3_RUN01_resultados.txt` | P04, P06, P12 | RUN01 | Pedido, pago y fila de analítica con el mismo `pedido_id` |
| E06 | `evidencias/E3_E06_perfil_graphql.png` | P11 | RUN01 | Perfil con pedidos agregados por GraphQL desde Orders e Inventory |
| E07 | `evidencias/E3_E07_admin.png` | P09 | RUN01 | Panel de administración con inventario real y rol `admin` |
| E08 | `evidencias/E3_RUN01_resultados.txt` | P08 | RUN01 | Pedido ajeno devuelve 404 |
| E09 | `evidencias/E3_RUN02_graphql-service.log` | P11 | RUN02 | Servicio GraphQL activo durante la agregación |
| E10 | `evidencias/E3_RUN02_api-gateway.log` | P01, P11 | RUN02 | Vault, introspección y enrutamiento al Gateway |
| E11 | `evidencias/E3_RUN02_analytics-service.log` | P12 | RUN02 | `Venta persistida` por gRPC |
| E12 | `evidencias/E3_PRUEBAS_EXTRA.txt` | P07, P10, P13 | — | Fallo de Inventory (502), actualización de stock y sesión tras reinicio |
| E13 | `backend/resultados.txt` | regresión | — | 42 pruebas automatizadas aprobadas, codificación UTF-8 |
| E14 | `backend/resultados_benchmark.json` | carga | — | p50 182,72 ms, p95 239,49 ms, 120/200 |

## Reglas aplicadas

- Cada evidencia está vinculada a una prueba, una ejecución y la versión final de la rama `main`.
- Los resultados fallidos o bloqueados se conservan: E02 está marcado como no ejecutado.
- No se incluyen contraseñas, tokens ni cookies en los archivos entregados; `.env` no se versiona.
- Las capturas de pantalla apoyan la observación visual; la persistencia y la autorización se corroboran con respuestas, logs y consultas a bases de datos.

## Evidencia heredada (Unidad 2 / recuperación)

Los archivos `01`–`13` y `05-login-catalogo-v2.png`, `06-pago-aprobado-v2.png` corresponden a la versión anterior y **no se usan** para acreditar la Entrega 3; se conservan como historial.
