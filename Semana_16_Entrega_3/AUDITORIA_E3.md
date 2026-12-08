# Auditoría minuciosa — Evaluación 3

**Equipo:** S4–XP20 · Heladería Frío Natural
**Versión revisada:** `Semana_16_Entrega_3/` en `main` (commits `8b40665` → `4001219`)
**Fecha de revisión:** 2026-12-08
**Fuente:** `Evaluacion 3.pdf` (consigna de la Unidad 3, 14 páginas)

> Esta auditoría describe lo que está disponible en el repositorio. La calificación la decide el docente. Estado: ✅ cumple / ⚠️ parcial / ❌ no acreditado con lo entregado.

## 1. Hallazgo principal

El **código** está en muy buen estado: los cuatro dominios son procesos reales, hay persistencia, reservas, pago con callback firmado, GraphQL, analítica gRPC y un frontend que consume APIs reales (catálogo con stock, perfil, panel administrador). Las **41 pruebas backend pasan** (`41 passed` verificado sobre esta carpeta).

Pero la consigna dice explícitamente que **el 80% del puntaje es proceso de validación, evidencias, análisis y reproducibilidad**, y solo el 20% integración funcional. Ahí es donde el expediente está incompleto: **no hay línea base con IDs, ni protocolo de pruebas, ni matriz de trazabilidad, ni dos ejecuciones, ni evidencia móvil, ni registro de incidencias, ni indicadores**.

Además, las evidencias actuales (`evidencias/01`–`13`) corresponden a la corrida del **2026-12-04 de la versión anterior (v2)**. Los cambios posteriores de la Entrega 3 (stock real en catálogo, perfil de usuario, panel admin, hechos por Chris en `9490bc6`, `beedc75`) **no tienen evidencia nueva**.

## 2. Etapa 1 — Línea base y alcance

| Requisito de la guía | Estado | Observación |
|---|---|---|
| Caso, integrantes, versión inicial y estado de flujos | ⚠️ | `README.md` identifica el caso pero dice "Entrega 3 v2" y apunta a la carpeta antigua; no declara commit/versión evaluada ni el estado inicial de los flujos |
| Inventario de flujos con pantallas, roles, servicios, criticidad y prioridad | ❌ | No existe |
| Al menos tres recorridos críticos (lectura, cambio persistente, acceso protegido) | ❌ | No están declarados con IDs |
| Clasificación de componentes reales, sandbox o dobles | ⚠️ | El README menciona el proveedor de pago simulado, pero no hay tabla formal de dependencias |
| Entorno reproducible, sin secretos, datos ficticios, cuentas por rol, restauración | ⚠️ | `docker-compose.yml`, `.env.example` y cuentas de laboratorio existen; falta procedimiento de restauración del estado inicial |
| Diagrama actualizado del recorrido de solicitudes | ⚠️ | `arquitectura.dsl` describe la arquitectura v2; no incorpora perfil, panel admin ni consumo de GraphQL desde pantalla |

## 3. Etapa 2 — Criterios y protocolos de prueba

| Requisito | Estado | Observación |
|---|---|---|
| Criterios observables por flujo (interfaz, contrato, datos) | ❌ | No hay criterios `CA01`, `CA02`… definidos antes de ejecutar |
| Tres escenarios por recorrido crítico: éxito, rechazo/fallo, límite/recuperación | ❌ | La guía EVIDENCIAS tiene comandos, pero no escenarios diseñados por flujo |
| Ficha por prueba: precondiciones, procedimiento, esperado, verificación, restauración | ❌ | No existe |
| Verificación de datos independiente de la pantalla | ⚠️ | Hay consultas SQLite en `EVIDENCIAS.md`, pero no vinculadas a IDs de prueba |
| Umbrales de carga definidos antes de medir | ⚠️ | El ADR tiene p95 objetivo y medición real, pero no se registró como protocolo previamente aprobado |
| Revisión del protocolo entre integrantes y control de versiones | ❌ | No hay registro |

## 4. Etapa 3 — Integración incremental

| Requisito | Estado | Observación |
|---|---|---|
| Contratos frontend/backend coincidentes | ✅ | `api.js` usa rutas y campos que existen en el Gateway; el bug de `resultado.order.id` se corrigió |
| Flujo acotado interfaz → servicio real, luego autenticación y cambios de estado | ✅ | Commits `ea62e53`–`4001219` muestran la evolución |
| Carga, éxito, ausencia de datos, rechazo y fallo de comunicación en la interfaz | ⚠️ | El código trata esos casos, pero no hay ejecución registrada de cada uno desde la interfaz |
| Secuencia por Gateway y sistemas privados con recuperación de secretos | ⚠️ | Los logs v2 lo muestran; la versión E3 no tiene logs nuevos |
| **GraphQL de dos subsistemas consumido desde una pantalla real** | ❌ | El servicio GraphQL funciona, pero **ninguna pantalla lo consume**: `usuario.html` usa `/api/orders` y `pago.html` usa REST. La guía lo pide explícitamente |
| Analítica/gRPC con resultado visible o frescura desde el recorrido | ⚠️ | `Venta persistida` aparece en logs, pero no se muestra efecto visible en la interfaz |
| Bitácora de integración (incremento, fecha, commit, diferencia, prueba, estado) | ❌ | Los commits existen, pero no la bitácora |

## 5. Etapa 4 — Ejecución y evidencias trazables

| Requisito | Estado | Observación |
|---|---|---|
| ID de ejecución con fecha, hora con zona, ejecutor, navegador y viewport | ❌ | No hay registros `RUN01`, `RUN02` |
| Recorridos iniciados desde el frontend con correlación entre acción, request, traza y dato | ❌ | Las evidencias de pago son capturas y logs sin identificador común |
| Clasificación aprobada / fallida / bloqueada / no ejecutada | ❌ | No existe |
| Dos ejecuciones independientes desde estado controlado | ❌ | No existe |
| Viewport de escritorio y móvil (o emulación declarada) | ❌ | No hay capturas móviles |
| Paquete de evidencias numerado con índice y fuentes vinculadas | ⚠️ | Hay 13 archivos, sin índice formal ni vinculación a pruebas |

## 6. Etapa 5 — Corrección y nueva validación

| Requisito | Estado | Observación |
|---|---|---|
| Registro de incidencias (síntoma, impacto, reproducción, evidencia, prioridad) | ❌ | El bug real de la pasarela se corrigió, pero no quedó registrado |
| Causa confirmada vs hipótesis | ❌ | No hay análisis escrito |
| Corrección vinculada a versión/commit y nueva ejecución separada | ⚠️ | Hay commits, pero no se registró la repetición de la prueba que detectó el fallo |
| Incidencias abiertas y su impacto | ❌ | No hay declaración |

## 7. Etapa 6 — Análisis y conclusiones

| Requisito | Estado | Observación |
|---|---|---|
| Consolidado de una versión final identificada | ❌ | No hay versión declarada para E3 |
| Conteos de aprobadas, fallidas, bloqueadas, no ejecutadas | ❌ | No existen |
| Indicadores: cobertura del diseño, ejecución del plan, aprobación observada, logro demostrado | ❌ | No calculados |
| Matriz de conclusiones por requisito con límite de validez y riesgo | ❌ | No existe |
| Amenazas a validez (sandbox, emulación, datos sintéticos, observador) | ⚠️ | El ADR cubre algunas limitaciones técnicas, pero no las de validación E3 |

## 8. Etapa 7 — Entregables y defensa

| Entregable | Estado | Observación |
|---|---|---|
| 1. Aplicación integrada y versión identificada | ⚠️ | Código ✅; versión/commit no declarado en el informe |
| 2. Informe (caso, alcance, línea base, protocolos, resultados, incidencias, indicadores, conclusiones) | ❌ | No existe un informe de Evaluación 3 |
| 3. Matriz de trazabilidad (requisito, flujo, pantalla, rol, servicio, criterio, prueba, ejecución, evidencia, conclusión) | ❌ | No existe |
| 4. Paquete de evidencias con índice de IDs y rutas | ⚠️ | Archivos sí, índice no |
| 5. Pruebas y reproducción: suites de recorridos críticos y protocolo responsivo | ⚠️ | 41 pruebas backend; falta suite E2E y protocolo manual de interfaz |
| 6. Bitácora y contribuciones respaldadas por commits/tareas | ⚠️ | Git tiene autores `mayiod` y `Chris`, pero no hay mapeado de aportes |

## 9. Estimación según la rúbrica (100 puntos)

| Criterio | Máx. | Nivel que sostiene hoy lo entregado | Puntos estimados |
|---|---|---|---|
| Integración funcional lograda | 20 | 0,75–1,00 (0,50 si no se demuestra en vivo) | 15–20 |
| Plan y trazabilidad | 15 | 0,00–0,25 | 0–3,75 |
| Calidad de las evidencias | 20 | 0,25–0,50 (evidencias de versión anterior) | 5–10 |
| Ejecución sistemática | 15 | 0,25 | 3,75 |
| Corrección y aprendizaje | 10 | 0,25 (0,75 si se documenta la incidencia) | 2,5–7,5 |
| Análisis y conclusiones | 15 | 0,00–0,25 | 0–3,75 |
| Reproducibilidad y defensa | 5 | 0,50–0,75 | 2,5–3,75 |

**Conclusión:** el trabajo tiene una base funcional sólida, pero **no cumple con todo**. La mayor pérdida está en los criterios de proceso (65 puntos entre plan, evidencias, ejecución y análisis). La buena noticia: esos puntos se recuperan **documentando y ejecutando**, no reescribiendo el backend.

## 10. Trabajo previo antes de grabar el video

1. Declarar versión/commit de la Entrega 3 y corregir el README (hoy dice "Entrega 3 v2").
2. Crear el inventario de flujos y la ficha de protocolo con IDs `R`, `F`, `CA`, `P`, `RUN`, `E`, `INC`.
3. **Conectar GraphQL a una pantalla real**: el perfil puede mostrar "Mis pedidos" con `orderSummary` en vez de `/api/orders`.
4. Ejecutar dos `RUN` de los tres recorridos críticos, en escritorio y móvil, desde estado restaurado.
5. Registrar la incidencia real del pago y su corrección con commit y repetición.
6. Calcular los cuatro indicadores y redactar la matriz de conclusiones.

El guion `GUION_DEFENSA_E3.md` asume que estos seis puntos están hechos.
