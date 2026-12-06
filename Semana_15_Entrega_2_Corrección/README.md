# Entrega 3 v2 — Heladería Frío Natural

Versión de la Entrega 3 con la arquitectura distribuida completada. El código de la entrega original permanece en `../entrega final/`; este directorio es una copia de trabajo independiente.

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

## Documentos

- `EVIDENCIAS.md` — checklist de 14 puntos y evidencias generadas.
- `arquitectura.dsl` — modelo C4 y flujo dinámico del pago.
- `docs/ADR-001-analitica-y-grpc.md` — decisión, carga y mediciones.
- `backend/README.md` — servicios, puertos, comandos y limitaciones.
