# Entrega 3 — Heladería Frío Natural

**Versión evaluada:** rama `main` en su commit final. El código de la aplicación quedó en `cc95e38`; el expediente y las evidencias se agregaron en el commit siguiente. `git checkout <commit final>` reproduce el estado entregado.

Aplicación integrada: frontend responsivo con catálogo de stock real, perfil con pedidos agregados por GraphQL y panel de administración; backend distribuido con API Gateway, Clients, Inventory, Orders, Payments, GraphQL y Analytics. El código de la Entrega 2 permanece en `../entrega final/`.

## Qué cambió respecto de `entrega final`

- Inventory, Orders, Clients y Payments son **cuatro procesos** con base SQLite propia.
- Las sesiones y los usuarios **persisten** (ya no son diccionarios en memoria).
- El stock se **reserva atómicamente** y se libera por compensación (1 unidad = 1 kg).
- El pago requiere un **callback firmado con HMAC** de un proveedor simulado.
- GraphQL agrega **Orders e Inventory**, dos servicios independientes.
- Analytics **persiste** las ventas recibidas por gRPC.
- El Gateway usa **secretos distintos por servicio** desde Vault; solo 8080 y 8000 se publican.
- Hay ADR con demanda y p95 medido, 41 pruebas, capturas y logs reales.

## Arranque

```powershell
# backend/.env debe contener los siete secretos (ver .env.example)
docker compose up --build -d
docker compose ps
```

Frontend: http://localhost:8080 · Gateway: http://localhost:8000

## Documentos de la Evaluación 3

- `INFORME_E3.md` — caso, línea base, alcance, indicadores, conclusiones y aportes.
- `PROTOCOLO_PRUEBAS.md` — criterios y 13 fichas de prueba definidas antes de ejecutar.
- `REGISTRO_EJECUCIONES.md` — RUN01, RUN02, incidencia INC-01 y conteos.
- `MATRIZ_TRAZABILIDAD.md` — requisito → flujo → prueba → ejecución → evidencia → conclusión.
- `INDICE_EVIDENCIAS_E3.md` — índice de evidencias con IDs.
- `BITACORA_INTEGRACION.md` — incrementos, commits y regresión.
- `GUION_DEFENSA_E3.md` — guion de grabación con los pasos ya ejecutados y el pendiente móvil.

## Documentos de arquitectura

- `EVIDENCIAS.md` — checklist de 14 puntos de la recuperación (historial).
- `arquitectura.dsl` — modelo C4 y flujo dinámico del pago.
- `docs/ADR-001-analitica-y-grpc.md` — decisión, carga y mediciones.
- `backend/README.md` — servicios, puertos, comandos y limitaciones.
