# Informe — Evaluación 3 · Heladería Frío Natural

**Equipo:** S4–XP20 · Christian Ayo, Matías Catalán
**Versión evaluada:** `Semana_16_Entrega_3`, rama `main`, commit final (código de aplicación en `cc95e38`)
**Fecha:** 2026-12-08
**Checkpoint:** checkout del commit final de la rama `main` (o ZIP de esa carpeta en ese commit)

## 1. Caso, línea base y evolución

El caso es una heladería artesanal con catálogo de 11 sabores, carrito, pedidos, pago de prueba, perfil de usuario y panel de administración.

**Línea base (Unidad 2):** `entrega final/` contenía un backend modular con dominios agrupados en `backend_api.py`, usuarios y sesiones en memoria, pagos confirmados directamente y frontend con datos parcialmente locales. Nota original: 4,3.

**Evolución:**
- Durante la recuperación se independizaron los cuatro dominios con SQLite propia, se persistieron usuarios/sesiones, se implementaron reservas atómicas, pago con callback HMAC, GraphQL entre Orders e Inventory y analítica gRPC persistente.
- En la Entrega 3 se integraron stock real en el catálogo, perfil de usuario con "Mis pedidos" y panel de administración (commits `9490bc6`, `beedc75`).
- Inmediatamente antes de grabar se conectó la agregación GraphQL a la pantalla de perfil: nuevo campo `misPedidos` en `graphql_service.py` y consumo desde `tienda.js` (commit `cc95e38`). Antes de ese cambio, el perfil usaba REST y GraphQL no era consumido por ninguna pantalla.

## 2. Alcance y recorridos críticos

Se seleccionaron tres recorridos críticos que cubren lectura, cambio persistente y acceso protegido, y que pasan por los cuatro subsistemas propios:

| ID | Recorrido | Puesto en riesgo | Criticidad |
|---|---|---|---|
| F02 | Catálogo → carrito → pedido → pago | Precio manipulado, stock negativo, pago sin aprobación, pedido no persistido | Alta |
| F03 | Perfil/pedidos propios y panel admin | Acceso a pedidos ajenos, escalada de rol, modificación indebida de inventario | Alta |
| F04 | Agregación GraphQL consumida en el perfil | Información incompleta o no autorizada de dos subsistemas | Media-alta |

Complementan: F01 consulta de catálogo con stock real y F05 analítica gRPC.

## 3. Dependencias y clasificación

| Componente | Tipo | Alcance de la conclusión |
|---|---|---|
| API Gateway, Clients, Inventory, Orders, Payments, GraphQL, Analytics, frontend nginx | **Reales** | Se ejecutan en contenedores y participan en los recorridos |
| Vault | Real en modo desarrollo | Acredita recuperación de secretos; no acredita persistencia ni rotación |
| `payment-provider` | **Doble de prueba** con callback HMAC | Acredita el contrato simulado; **no** interoperabilidad con un proveedor real |
| SQLite | Real, datos ficticios | Persistencia verificada; no se concluye sobre producción |

## 4. Entorno reproducible

```powershell
cd "C:\Users\matia\Documents\desarrollo-web-y-movil\Semana_16_Entrega_3"
docker compose down -v
docker compose up --build -d
```

- Secretos: `backend/.env.example`; `.env` no se versiona.
- Cuentas ficticias: `ana/1234`, `matias/1234`, `christian/1234` (rol `user`), `ernesto/admin123` (`user`, `admin`).
- Restauración: `docker compose down -v` borra el volumen y vuelve a sembrar 11 productos y 3 pedidos de ejemplo.
- Suite: `cd backend; pytest -q` → **42 passed**.
- Contratos: `arquitectura.dsl` (modelo C4 y flujo dinámico del pago), `backend/README.md`.

## 5. Decisiones técnicas

- **1 unidad vendida = 1 kg** para el control de `stock_kg` (supuesto declarado).
- **Reserva atómica** con `UPDATE ... WHERE stock_kg >= ?` y compensación `POST /reservations/{id}/release` si falla la cadena.
- **Pago** mediante intención + callback firmado HMAC; el monto se contrasta con lo persistido y la operación es idempotente.
- **GraphQL**: `orderSummary(id)` y `misPedidos` agregan Orders e Inventory; el perfil consume `misPedidos`. Si falla una dependencia, se propaga el error y no se muestra información parcial como válida.
- **Analítica**: `LogSale` por gRPC persiste en `analytics.db`.

## 6. Indicadores calculados

| Indicador | Valor | Cómo se calculó |
|---|---|---|
| Cobertura del diseño | **100%** (5/5 requisitos con criterio y prueba definidos) | R01–R05 ↔ CA01–CA05 ↔ P01–P13 |
| Ejecución del plan | **100%** (13/13 pruebas distintas con resultado) | RUN01 y RUN02, ver `REGISTRO_EJECUCIONES.md` |
| Aprobación observada | **100%** (13/13 ejecutadas aprobadas, incluidos rechazos previstos) | Los rechazos 401/403/404/409/502 cuentan como aprobados |
| Logro demostrado | **60%** (3/5 requisitos completamente demostrados) | R02, R03 y R04 con evidencia suficiente; R01 parcial (sin móvil) y R05 parcial (sin efecto visible en interfaz) |

Los porcentajes describen el entorno evaluado; no son probabilidades de éxito en producción.

## 7. Conclusiones por requisito

| Requisito | Conclusión | Límite de validez |
|---|---|---|
| R01 catálogo con stock real | Demostrado en escritorio: 11 productos con `stock_kg` desde SQLite | No ejecutado en viewport móvil |
| R02 compra y pago | Demostrado: pedido #5 persistido, pago `aprobado` y `confirmado`, stock descontado | Proveedor de pago simulado; no concluye sobre cobro real |
| R03 acceso protegido | Demostrado: login inválido 401, pedido ajeno 404, panel admin solo con rol `admin` | No se probó robo de sesión ni TLS |
| R04 GraphQL en pantalla | Demostrado: `misPedidos` desde Orders e Inventory se muestra en el perfil | No se midió concurrencia sobre GraphQL |
| R05 analítica gRPC | Parcialmente demostrado: `ventas` contiene el pedido pagado | No hay efecto visible en la interfaz ni frescura observable |

**Conclusión global:** la integración funcional de los recorridos críticos está demostrada en el entorno local con componentes reales, excepto el proveedor de pago, que es un doble declarado. El logro completo se limita por la ausencia de prueba móvil y de un efecto visible de la analítica.

## 8. Incidencia y corrección

`INC-01`: la pasarela mostraba `Cannot read properties of undefined (reading 'id')` porque el cliente esperaba `resultado.order.id` y el servicio devuelve `pedido_id`/`monto`. Causa confirmada en el código; corrección en commit `e9d97da`; repetición registrada en `REGISTRO_EJECUCIONES.md`. No se registraron otras incidencias; la búsqueda se hizo con los controles negativos P02, P03 y P13.

## 9. Aportes de cada integrante

| Integrante | Aportes respaldados por commits |
|---|---|
| Christian Ayo | `9490bc6`, `beedc75`: catálogo con stock real, perfil de usuario y panel de administración |
| Matías Catalán | `ea62e53`–`e9d97da`: arquitectura distribuida, contratos, pruebas, evidencias y ADR; `cc95e38`: agregación GraphQL consumida desde el perfil |

## 10. Entregables

1. Aplicación integrada: esta carpeta en el commit declarado.
2. Informe: este documento.
3. Matriz de trazabilidad: `MATRIZ_TRAZABILIDAD.md`.
4. Paquete de evidencias: `INDICE_EVIDENCIAS_E3.md` y carpeta `evidencias/`.
5. Pruebas y reproducción: `PROTOCOLO_PRUEBAS.md`, `REGISTRO_EJECUCIONES.md` y `backend/tests/`.
6. Bitácora: `BITACORA_INTEGRACION.md`.
