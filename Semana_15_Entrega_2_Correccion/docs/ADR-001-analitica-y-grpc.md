# ADR-001 — Analítica y comunicación gRPC

- **Estado:** Aceptada
- **Fecha:** 2026-12-04
- **Equipo:** S4–XP20 Heladería Frío Natural
- **Decisores:** Christian Ayo, Matías Catalán

## Contexto

La aplicación registra cada venta confirmada y necesita enviarla a un servicio de analítica. Se evaluó si la notificación debía hacerse mediante REST, gRPC o una cola de mensajes, y si la analítica debía procesarse en el mismo proceso que el pago.

Se adopta un supuesto de carga explícito, derivado del tamaño del negocio modelado (11 sabores, despacho local en un radio de 15 km):

| Parámetro | Valor supuesto | Justificación |
|---|---|---|
| Pedidos por día | 200 | Operación de heladería artesanal de barrio, un único local |
| Horario concentrado | 4 h | 13:00–17:00 y 20:00–22:00 |
| RPS pico estimado | 20 | 200 pedidos × 4 llamadas por compra ÷ 14.400 s, con factor de pico × 5 |
| p95 objetivo | < 500 ms | Objetivo de experiencia de compra interactiva |
| Volumen de analítica | 200 eventos/día | Un evento `LogSale` por venta confirmada |

Se midió la arquitectura realmente desplegada con `backend/benchmark.py` (120 peticiones autenticadas, concurrencia 10) sobre `GET /api/products`, que atraviesa Gateway → Vault → Clients → Inventory → SQLite:

| Métrica | Resultado |
|---|---|
| Respuestas HTTP 200 | 120/120 |
| p50 | 182,72 ms |
| p95 | 239,49 ms |
| Máximo | 246,08 ms |

El resultado está por debajo del objetivo de 500 ms. Datos originales: `backend/resultados_benchmark.json`.

## Decisión

1. **REST/HTTP** para el flujo de compra entre el Gateway y los servicios de negocio (Inventory, Orders, Payments), y entre Orders/Payments/GraphQL. Es el protocolo que expone el Gateway y el que consume el navegador.
2. **gRPC unary** para `LogSale` entre Payments y Analytics. El contrato está en `analytics.proto`; el código generado se entrega junto con el servidor y el cliente.
3. **GraphQL** solo como capa de agregación de lectura (`orderSummary`), consultando Orders e Inventory como servicios independientes.
4. La analítica **persiste** cada venta en su propia base SQLite (`ventas`), en lugar de imprimirla en stdout.
5. Se mantiene un proveedor de pagos **simulado** que envía un callback firmado con HMAC; es válido en el entorno académico porque Payments verifica la firma y el monto persistido antes de aprobar.

## Alternativas consideradas

| Alternativa | Por qué se descartó |
|---|---|
| REST para `LogSale` | Funcionaría, pero el contrato quedaría implícito en JSON; gRPC proporciona contrato tipado y genera cliente/servidor desde `.proto`. |
| Cola STOMP/ActiveMQ | Aporta durabilidad y reintentos, pero añade un broker, colas y dead-letter sin que la carga supuesta (200 eventos/día) lo justifique. |
| Analítica síncrona en Payments | Acoplaría la confirmación del pago al almacenamiento de analítica; se prefiere una notificación gRPC con timeout de 2 s y registro de aviso si falla. |
| GraphQL para escrituras | No aporta ventajas sobre REST para operaciones de compra y complica la autorización por rol. |

## Consecuencias

**Positivas**

- Contrato explícito y versionable para el evento de analítica.
- Analytics es un proceso autónomo con su base de datos; no comparte persistencia con Orders ni Payments.
- El pago no puede aprobarse con una llamada del cliente: requiere callback firmado y verificación del monto oficial.
- Hay evidencia medible de rendimiento sobre el despliegue real, no sobre funciones locales en memoria.

**Negativas / deuda conocida**

- El Gateway consulta Vault en cada petición; con 20 RPS esto añade ~180 ms al p50. Se recomienda como mejora futura un cache de secretos con TTL corto.
- `LogSale` usa `grpc.insecure_channel`; en producción debe sustituirse por TLS y credenciales de canal.
- La reserva de stock expira a los 15 minutos; no existe un job que libere reservas abandonadas automáticamente.
- Se asume 1 unidad vendida = 1 kg para el control de `stock_kg`, porque el modelo de datos original expresaba stock en kilogramos y el carrito en unidades.

## Verificación

- `pytest -q`: 41 pruebas aprobadas (`backend/resultados.txt`).
- `docker compose ps`: 8 servicios de aplicación + Vault, con solo los puertos 8080 y 8000 publicados.
- `docker compose logs analytics-service`: una línea `Venta persistida` por pago confirmado.
- `backend/resultados_benchmark.json`: mediciones originales de latencia.
