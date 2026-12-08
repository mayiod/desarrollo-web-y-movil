# Guion paso a paso — Defensa de la Evaluación 3

**Equipo:** S4–XP20 · Heladería Frío Natural
**Versión a declarar:** `Semana_16_Entrega_3` · commit final de la rama `main` (código de aplicación en `cc95e38`)
**Duración:** 14–15 minutos
**Regla de oro:** nunca afirmar algo sin mostrar su cadena *requisito → criterio → prueba → ejecución → evidencia → conclusión*.

> Trabajo previo ya ejecutado: GraphQL conectado al perfil (commit `cc95e38`), expediente con identificadores, RUN01 y RUN02 completos, 42 pruebas y capturas reales. **Único pendiente:** el viewport móvil; ejecutarlo en vivo siguiendo la Parte 5.

---

## 0. Preparación (no se graba)

```powershell
cd "C:\Users\matia\Documents\desarrollo-web-y-movil\Semana_16_Entrega_3"
docker compose down -v
docker compose up --build -d
docker compose ps
```

*Tener listo:* tres pestañas del navegador (catálogo, perfil, pago), una terminal con logs, otra con `curl`, y el expediente con los IDs abiertos.

*No aparecer en pantalla:* `.env`, tokens, cookies ni el valor de la contraseña. Para preparar la cookie de `curl` sin mostrarla:

```powershell
$body = @{username='ana';password='1234'} | ConvertTo-Json -Compress
curl.exe -s -c c.txt -X POST localhost:8000/auth/login -H "Content-Type: application/json" -d $body | Out-Null
```

## Identificadores que se usarán en el video

| Requisito | Flujo | Criterio | Prueba | Ejecución | Evidencia |
|---|---|---|---|---|---|
| R01 consultar catálogo con stock real | F01 | CA01 muestra precio y stock del servicio | P01 | RUN01, RUN02 | E01 captura escritorio, E02 móvil |
| R02 comprar y pagar con reserva | F02 | CA02 pedido persistido y pago aprobado | P02 | RUN01, RUN02 | E03 respuesta, E04 log, E05 BD |
| R03 acceso protegido y propiedad | F03 | CA03 dueño ve sus pedidos; ajeno 404; admin gestiona | P03 | RUN01, RUN02 | E06 perfil, E07 admin, E08 404 |
| R04 GraphQL agregado en pantalla | F04 | CA04 perfil consume `orderSummary` de Orders + Inventory | P04 | RUN01 | E09 Network + E10 logs |
| R05 analítica gRPC | F05 | CA05 venta persistida tras pago | P05 | RUN01 | E11 log analytics + E12 BD |

Incidencia: `INC-01` — pasarela mostraba `Cannot read properties of undefined (reading 'id')` por usar `resultado.order.id` con el contrato nuevo. Corregida en `e9d97da`.

---

## Parte 1 — Versión, entorno y alcance (00:00 – 01:30)

**Quién habla:** Christian.

**Decir:**

> "Defendemos la versión final de `Semana_16_Entrega_3` en la rama `main`; el código de la aplicación quedó en `cc95e38` y el expediente en el commit siguiente. El entorno es Docker Compose con ocho servicios de aplicación más Vault; solo se publican 8080 y 8000. El caso es Heladería Frío Natural y el alcance son cinco requisitos: catálogo con stock real, compra y pago, acceso protegido, agregación GraphQL y analítica gRPC."

> "Los componentes propios —Gateway, Clients, Inventory, Orders, Payments, GraphQL y Analytics— son reales y se ejecutan. El proveedor de pagos es un **doble de prueba** con callback firmado: demo el contrato simulado, no interoperabilidad con un proveedor real. No acreditamos TLS ni producción."

**Mostrar:**

```powershell
git log -1 --format='%h %an %s'
docker compose ps --format 'table {{.Service}}\t{{.Status}}\t{{.Ports}}'
```

*Pantalla:* el inventario de flujos con su criticidad y la tabla de dependencias reales/sandbox/doble.

---

## Parte 2 — Criterios y protocolo definidos antes de ejecutar (01:30 – 03:00)

**Quién habla:** Matías.

**Decir:**

> "Antes de ejecutar definimos los criterios observables y tres escenarios por recorrido: éxito, rechazo y recuperación. Cada ficha de prueba tiene precondiciones, cuenta, datos, secuencia, resultado esperado, resultado observado, fuente de evidencia y restauración. La ejecución se identifica como RUN01 y se repite como RUN02 desde el mismo estado inicial."

**Mostrar:** la ficha `P02`:

- **ID:** P02 · flujo F02 · requisito R02 · criterio CA02.
- **Precondiciones:** versión `4001219`, `docker compose down -v && up -d`, cuenta `ana` rol `user`, producto #8 con stock suficiente, proveedor de pago disponible.
- **Procedimiento:** login en interfaz → agregar Paleta de Mango → pagar en `pago.html` → consultar pedido en perfil → consultar SQLite.
- **Esperado:** HTTP 201 en el pedido con total calculado en servidor, pago `aprobado` y `confirmado: true`, estado `pagado` en BD, stock descontado.
- **Verificación:** E03 (respuesta), E04 (logs con el mismo `pedido_id`), E05 (fila SQLite).
- **Restauración:** `docker compose down -v` y nuevo arranque.

**No decir** "funciona bien". Decir el resultado esperado exacto.

---

## Parte 3 — Flujo crítico F02 desde el frontend (03:00 – 07:00)

**Quién habla:** ambos, alternando.

**Decir:**

> "Ejecutamos RUN01. Toda la acción nace en la interfaz; la petición entra al Gateway, pasa por Clients y termina en Inventory, Orders y Payments. El número de pedido será nuestro identificador de correlación."

**Pasos en pantalla (navegador):**

1. Abrir `http://localhost:8080`, iniciar sesión con `ana` en el modal (contraseña oculta por el campo).
2. Ver el catálogo con el badge de stock real (E01). Repetir en móvil (E02) y anotar viewport 390×844, emulación declarada.
3. "Ver producto" → agregar al carrito → "Proceder al pago".
4. Completar la pasarela → capturar "¡Pago aprobado! Pedido #N" (E03).
5. Ir a "Mi perfil" → "Actividad y Pedidos" → ver el pedido #N con su estado (E06).
6. En la pestaña Network, filtrar por `8000`: deben verse `/auth/login`, `/api/products`, `/api/orders`, `/api/payments/N` y, desde el perfil, **`POST /graphql`** (E09).

**Comandos de corroboración (terminal):**

```powershell
docker compose logs api-gateway --tail 30 | Select-String 'introspect|enrutando'
docker compose logs inventory-service --tail 30 | Select-String 'Reserva confirmada'
docker compose logs orders-service --tail 30 | Select-String "<N>|confirmado"
docker compose logs payments-service --tail 30 | Select-String 'callback firmado'
docker compose logs analytics-service --tail 30 | Select-String 'Venta persistida'
docker compose exec -T payments-service python -c "import sqlite3; print(sqlite3.connect('/data/orders.db').execute('select id,user_id,total,estado from pedidos where id=<N>').fetchone())"
docker compose exec -T payments-service python -c "import sqlite3; print(sqlite3.connect('/data/analytics.db').execute('select pedido_id,total from ventas where pedido_id=<N>').fetchone())"
```

**Resultado esperado = observado:** el mismo `#N` aparece en pantalla, en los logs de tres contenedores y en dos bases distintas. Si algún número no coincide, se dice y se clasifica como fallida.

---

## Parte 4 — Rechazo y fallo controlado (07:00 – 09:00)

**Quién habla:** Christian.

**Decir:**

> "Ahora mostramos que el sistema rechaza lo que debe rechazar y qué hace cuando falla una dependencia. Un rechazo previsto cuenta como prueba aprobada."

**Ejecutar y mostrar:**

```powershell
# 1) Stock insuficiente: se espera 409 y stock sin cambios
curl.exe -i -b c.txt -X POST localhost:8000/api/orders -H "Content-Type: application/json" -d '{"items":[{"product_id":8,"quantity":99}]}'
docker compose logs inventory-service --tail 20 | Select-String 'Stock insuficiente'

# 2) Pedido ajeno: se espera 404 sin revelar datos
curl.exe -i -b c.txt http://localhost:8000/api/orders/2

# 3) Callback con firma inválida: se espera 403
$body = '{"payment_id":"x","pedido_id":1,"monto":1}'
curl.exe -i -X POST localhost:8000/api/payments/callback -H "Content-Type: application/json" -H "X-Provider-Signature: falsa" -d $body
docker compose logs payments-service --tail 20 | Select-String 'firma INVALIDA'

# 4) Caída de Inventory: se espera 502 y devolución del stock
docker compose stop inventory-service
curl.exe -i -b c.txt -X POST localhost:8000/api/orders -H "Content-Type: application/json" -d '{"items":[{"product_id":8,"quantity":1}]}'
docker compose start inventory-service
```

**Resultado esperado:** `409`, `404`, `403`, `502`; el stock de la reserva fallida queda disponible. Explicar que la recuperación es la compensación y que el mensaje de la interfaz debe ser comprensible, no un error crudo.

---

## Parte 5 — Repetibilidad y responsivo (09:00 – 11:00)

**Quién habla:** Matías.

**Decir:**

> "Repetimos los recorridos críticos como RUN02 desde un estado inicial controlado, sin mezclar resultados de versiones distintas. Usamos el mismo protocolo, mismos datos ficticios y misma cuenta."

**Mostrar:**

```powershell
docker compose down -v
docker compose up --build -d
# repetir pasos de la Parte 3 y capturar E01b, E03b, E06b
```

*En el navegador:* alternar a viewport móvil 390×844 (emulación declarada) y repetir: catálogo → producto → pago → perfil. Capturar E02.

**Decir:**

> "Esto acredita repetibilidad básica, no disponibilidad de producción. No medimos concurrencia masiva, por lo que no conclusiones sobre ese escenario."

---

## Parte 6 — Cadena probatoria de una conclusión (11:00 – 12:30)

**Quién habla:** Christian.

**Decir:**

> "Elijo la conclusión CA02: 'el pedido queda registrado y pagado en la versión evaluada'. Reconstruyo su cadena: R02 → CA02 → P02 → RUN01 → E03, E04 y E05 → conclusión. La captura de pantalla sola no demostraría la persistencia; por eso se contrasta con la respuesta, el log y la consulta SQLite con el mismo `pedido_id`."

**Mostrar en pantalla:** la matriz de trazabilidad con esa fila resaltada y los tres archivos de evidencia abiertos uno al lado del otro.

**Limitación que debe decir:**

> "El proveedor de pago es simulado, así que la conclusión se limita al contrato firmado, no a un cobro real."

---

## Parte 7 — Corrección y regresión (12:30 – 13:30)

**Quién habla:** Matías.

**Decir:**

> "Durante la integración apareció `INC-01`: la pasarela mostraba éxito pero lanzaba `Cannot read properties of undefined (reading 'id')` porque esperaba `resultado.order.id` y el servicio devuelve `pedido_id` y `monto`. La causa se confirmó en el código del cliente. La corrección quedó en el commit `e9d97da` y se repitió la misma prueba: pago aprobado y pedido confirmado. REG01 ejecuta las 42 pruebas y pasa."

**Mostrar:**

```powershell
git show 987d0f2:"entrega 3 v2/frontend/js/matias.js" | Select-String 'resultado.order'
git show e9d97da:"entrega 3 v2/frontend/js/matias.js" | Select-String 'resultado.pedido_id'
cd backend
pytest -q
```

*Si no se registran más incidencias:* decir explícitamente que la búsqueda se hizo con los controles negativos de la Parte 4 y con la regresión, y que no se inventaron incidencias.

---

## Parte 8 — Indicadores, conclusiones y aportes (13:30 – 15:00)

**Quién habla:** ambos.

**Decir con números reales calculados del expediente:**

> "Cobertura del diseño: 5/5 = 100%. Ejecución del plan: 13/13 = 100%. Aprobación observada: 13/13 = 100%. Logro demostrado: 3/5 = 60%, porque R01 queda parcial sin móvil y R05 sin efecto visible en interfaz. Un requisito parcialmente probado no cuenta como demostrado."

**Conclusiones por flujo:** una frase por R01…R05, cada una con su límite de validez.

**Limitaciones que deben aparecer:**

- Proveedor de pagos simulado; no se concluye interoperabilidad real.
- Vista móvil por emulación, no dispositivo físico.
- Datos ficticios y entorno local; no se concluye sobre producción.
- GraphQL agregado desde el perfil, con dos servicios reales; no se midió concurrencia masiva.
- Sin TLS en el tramo REST local; declarado como deuda.

**Cierre (cada integrante):**

> "Christian: yo integré el catálogo con stock real, el panel de administración y el perfil; mis aportes están en los commits `9490bc6` y `beedc75`."
> "Matías: yo dejé la arquitectura distribuida, los contratos, las pruebas y las evidencias; mis aportes están en los commits `ea62e53` a `e9d97da`."

---

## Control final antes de grabar

- [x] README declara la versión final y el commit del código de aplicación (`cc95e38`).
- [x] Inventario de flujos con criticidad y prioridad (`INFORME_E3.md`).
- [x] Fichas `P01`–`P13` con esperado, observado y restauración (`PROTOCOLO_PRUEBAS.md`).
- [x] Matriz de trazabilidad con `R/F/CA/P/RUN/E` (`MATRIZ_TRAZABILIDAD.md`).
- [x] `RUN01` y `RUN02` desde estado restaurado (`REGISTRO_EJECUCIONES.md`).
- [ ] **Pendiente en vivo:** viewport móvil 390×844; ejecutar en la Parte 5 y capturar E02.
- [x] `INC-01` con corrección y regresión (`REGISTRO_EJECUCIONES.md`).
- [x] Indicadores calculados y matriz de conclusiones (`INFORME_E3.md`).
- [x] Evidencias sin contraseñas, tokens ni cookies (`INDICE_EVIDENCIAS_E3.md`).

---

## Apéndice A — Secuencia de pantalla ya ejecutada (no hace falta otro guion)

Esta es la secuencia exacta que se ejecutó antes de grabar, con capturas guardadas. Síguela en el mismo orden; el guion de las 8 partes sigue siendo el vigente.

| Orden | Movimiento en pantalla | Resultado observado | Captura |
|---|---|---|---|
| 1 | Cerrar sesión y recargar `index.html` | "Inicia sesión para consultar los sabores…" y 2 botones "Iniciar sesión" | `E3_DEMO_01_sin_sesion.png` |
| 2 | Clic en **INICIAR SESIÓN** (catálogo) | Modal "Iniciar Sesión" con usuario y contraseña | — |
| 3 | Escribir `ana` / `1234` y clic en **INGRESAR** | "Hola, ana", 11 tarjetas con `Stock disponible: 12 kg` | `E3_DEMO_02_catalogo.png` |
| 4 | Clic en **VER PRODUCTO** de Paleta de Mango | Detalle con `$2.800 CLP` y `Stock disponible: 8 kg` | `E3_DEMO_03_producto.png` |
| 5 | Clic en **AGREGAR AL CARRITO** | "✓ Agregado al carrito"; carrito con id 8, cantidad 1 | `E3_DEMO_03_producto.png` |
| 6 | Clic en **PASARELA DE PAGO** → completar nombre, tarjeta `4242…`, vencimiento y CVV → **PAGAR AHORA** | "¡Pago aprobado! Pedido #8 — $2.800 CLP — pago aprobado y pedido confirmado" | `E3_DEMO_04_pago.png` |
| 7 | Clic en **MI PERFIL** | "Datos agregados por GraphQL desde orders-service e inventory-service", pedido #8 entre otros | `E3_DEMO_05_perfil.png` |
| 8 | Cerrar sesión, iniciar como `ernesto` / `admin123`, clic en **ADMIN** | Panel con "Inventario Actual (SQLite)" y 11 productos | `E3_DEMO_06_admin.png` |
| 9 | Terminal: pedir 99 unidades, consultar pedido #2, callback con firma falsa, llamar al catálogo sin sesión | `409`, `404`, `403`, `401` | `E3_DEMO_07_negativos.txt` |
| 10 | DevTools → dispositivo 390×844 → repetir pasos 3 a 7 | **Pendiente**: ejecutar en vivo durante la Parte 5 y capturar E02 | — |

**Conclusión sobre el guion:** no se necesita un guion nuevo. El cambio de código (GraphQL en el perfil) ya estaba reflejado en las Parte 3 y 4 del `GUION_DEFENSA_E3.md`; este apéndice solo añade la ruta de clics verificada.
