# Matriz de trazabilidad — Evaluación 3

| Requisito | Flujo / pantalla | Rol | Servicio / integración | Criterio | Prueba | Ejecución | Evidencia | Conclusión |
|---|---|---|---|---|---|---|---|---|
| R01 Catálogo con stock real | F01 · `index.html` | visitante autenticado | Gateway → Clients → Inventory | CA01 | P01, P03 | RUN01, RUN02 | E01, `E3_RUN01_resultados.txt` | Demostrado en escritorio; sin móvil |
| R02 Compra y pago | F02 · `producto.html` + `pago.html` | `user` | Gateway → Inventory → Orders → Payments → Provider → Analytics | CA02 | P04, P05, P06, P07 | RUN01, RUN02 | E03, `E3_RUN01_resultados.txt`, `E3_RUN02_payments-service.log` | Demostrado con proveedor simulado |
| R03 Acceso protegido | F03 · `usuario.html`, `admin.html` | `user` / `admin` | Gateway → Clients → Orders → Inventory | CA03 | P08, P09, P10 | RUN01, RUN02 | E06, E07, `E3_PRUEBAS_EXTRA.txt` | Demostrado en el entorno local |
| R04 GraphQL agregado | F04 · `usuario.html` | `user` | GraphQL → Orders + Inventory | CA04 | P11 | RUN01, RUN02 | E06, `E3_RUN02_graphql-service.log` | Demostrado: perfil consume `misPedidos` |
| R05 Analítica gRPC | F05 · pago | interno | Payments → Analytics → `analytics.db` | CA05 | P12 | RUN01, RUN02 | `E3_RUN01_resultados.txt`, `E3_RUN02_analytics-service.log` | Parcial: persistencia verificada, sin efecto visible |

## Correlación

El identificador de correlación es el **`pedido_id`**. Para el pedido #5 aparece en:

- respuesta de la API y mensaje de la pasarela (E03);
- log de `inventory-service` ("Reserva confirmada para pedido 5");
- log de `orders-service` ("Pedido 5 confirmado como pagado");
- log de `payments-service` (pago aprobado);
- fila `(5, 'USR-001', 5600, 'pagado')` en `orders.db`;
- fila `(5, 5600)` en `analytics.db`;
- consulta GraphQL `misPedidos` en el perfil (E06).
