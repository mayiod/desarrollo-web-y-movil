# Desarrollo Web y Móvil

## Retroalimentación detallada — Equipo S4–XP20: Heladería Frío Natural

**Evaluaciones 1, 2 y 3**
Documento consolidado construido con el mismo criterio, escala y estructura que la retroalimentación general del curso.

> **Advertencia metodológica.** El documento del profesor contiene la rúbrica oficial **solo de la Evaluación 2** (C1–C9). Las rúbricas de las Evaluaciones 1 y 3 no están disponibles, por lo que las secciones 1 y 3 usan **rúbricas propuestas**, inferidas de los resultados de aprendizaje y del checklist de recuperación del propio documento. Los puntajes de esas dos secciones son **propuestas de trabajo, no calificaciones oficiales**. La Evaluación 2 reproduce la nota registrada y añade una observación para revisión docente.

---

## Índice

1. Rúbrica y escala de logro
2. Evaluación 1 — Frontend del caso de negocio
3. Evaluación 2 — Backend seguro (rúbrica oficial)
4. Evaluación 3 — Integración frontend/backend
5. Análisis transversal de las tres entregas
6. Plan de intervención y checklist de validación

---

## 1. Rúbrica y escala de logro

### Evaluación 2 — rúbrica oficial del curso

| Código | Criterio | Máximo |
|---|---|---|
| C1 | Servicios y contratos | 10 |
| C2 | UML y límites de microservicios | 10 |
| C3 | Sistemas y persistencia | 10 |
| C4 | Stakeholders y seguridad | 10 |
| C5 | API Gateway y secretos | 10 |
| C6 | Agregaciones GraphQL | 15 |
| C7.1 | Analítica y gRPC: carga y ADR | 4 |
| C7.2 | Analítica y gRPC: implementación y pruebas | 6 |
| C8 | Backend completo e integración | 15 |
| C9 | Pruebas y reproducibilidad | 10 |
| | **Total** | **100** |

### Evaluaciones 1 y 3 — rúbricas propuestas

| Evaluación 1 (frontend) | Máx. | Evaluación 3 (integración) | Máx. |
|---|---|---|---|
| F1 Estructura HTML y semántica | 10 | I1 Integración frontend–API Gateway | 15 |
| F2 Diseño visual y responsive | 15 | I2 Flujo de compra completo | 15 |
| F3 Contenido del caso de negocio | 15 | I3 Autenticación, roles y propiedad | 10 |
| F4 Interactividad (búsqueda, carrito, modales) | 20 | I4 Persistencia y consistencia | 10 |
| F5 Accesibilidad y usabilidad | 15 | I5 GraphQL y analítica en la aplicación | 10 |
| F6 Calidad y organización del código | 15 | I6 Arquitectura e independencia de servicios | 15 |
| F7 Evidencias y reproducibilidad | 10 | I7 Secretos y aislamiento | 10 |
| | | I8 Pruebas, evidencias y reproducibilidad | 15 |

**Escala de logro (común a las tres evaluaciones)**

| Nivel | Descripción | Logro |
|---|---|---|
| 0 | Ausente | 0 % |
| 1 | Inicial | 25 % |
| 2 | Parcial | 50 % |
| 3 | Mayormente logrado | 75 % |
| 4 | Logrado | 100 % |

El puntaje ponderado es la suma del nivel de logro de cada criterio dividido por cuatro y multiplicado por su ponderación.

---

## 2. Evaluación 1 — Frontend del caso de negocio

**Puntaje propuesto:** 65,00/100 · **Nota estimada:** 4,8 · **Resultado:** Logrado
*(No es una nota oficial; el documento del profesor no incluye la rúbrica de esta evaluación.)*

| F1 | F2 | F3 | F4 | F5 | F6 | F7 |
|----|----|----|----|----|----|----|
| 3 | 3 | 3 | 3 | 2 | 2 | 2 |

### Fortalezas

Se reconoce una interfaz completa y cuidada para el caso Heladería Frío Natural. `index.html` organiza correctamente cabecera, sección principal, catálogo, contacto y pie, con `lang="es"`, `meta viewport`, favicon propio y uso coherente de Bootstrap 5.3.2 junto con una hoja `css/styles.css` propia.

El carrusel de tres banners, las tarjetas de producto, el buscador por nombre, el botón "cargar más" para helados y paletas, los modales de login y carrito y el manejo del carrito en `js/main.js` constituyen una interactividad real, no una maqueta estática. El catálogo refleja los once productos del negocio (seis helados y cinco paletas) con nombres, precios, etiquetas e imágenes, y se entregan las páginas `acerca.html`, `despachos.html` y `terminos.html` con información del caso.

La separación entre HTML, CSS y JavaScript, el uso de variables CSS y el diseño responsive por breakpoint son adecuados para el nivel de la unidad.

### Aspectos deficientes y hallazgos técnicos

El carrito se mantiene en el arreglo local `let cartItems = []` (`js/main.js:138`); al recargar la página se pierde por completo. No existe persistencia ni en `localStorage` ni en servidor.

El acceso se simula únicamente con un modal: no hay autenticación, por lo que el ícono de usuario y el formulario no distinguen entre credenciales válidas e inválidas.

En `pages/acerca.html` la hoja se referencia como `href="css/styles.css"` (línea 9), ruta que resuelve a `pages/css/styles.css`, inexistente; las páginas dentro de `pages/` requieren `../css/styles.css`. El histórico de Git registra después el commit *"Arreglo de rutas relativas corregidas"*, lo que confirma el hallazgo.

Los controles interactivos son imágenes (`<img id="search-btn">`, `<img id="login-btn">`, `<img id="cart-btn">`, líneas 53–60 de `index.html`) sin `role="button"`, sin `tabindex` y sin manejo de teclado. La eliminación de items usa un `onclick` global (`window.removeFromCart`), y hay estilos en línea extensos en `index.html` y en `updateCartUI()`, lo que reduce la mantenibilidad.

No se adjuntan capturas, informe de pruebas manuales ni instrucciones de ejecución propias para esta entrega.

### Acciones de mejora

Corregir las rutas relativas en todas las páginas de `pages/`; convertir los iconos accionables en elementos `<button>` con texto alternativo y foco visible; mover el carrito a `localStorage` para conservarlo entre recargas; extraer los estilos en línea a clases reutilizables; sustituir el `onclick` global por `addEventListener`; incorporar un pequeño informe con capturas de escritorio y móvil y una tabla de comprobaciones manuales.

### Retroalimentación para el estudiante

La primera entrega demuestra buen dominio de maquetación y de JavaScript de cliente: el catálogo es completo, la navegación funciona y el resultado visual es consistente. Las mejoras deben orientarse a la corrección de rutas, la accesibilidad de teclado y la conservación del estado del carrito. La base construida aquí es sólida y se reutilizó correctamente en las entregas posteriores.

---

## 3. Evaluación 2 — Backend seguro (rúbrica oficial)

**Puntaje registrado:** 55,50/100 · **Nota registrada:** 4,3 · **Resultado:** Aprobado

| C1 | C2 | C3 | C4 | C5 | C6 | C7.1 | C7.2 | C8 | C9 |
|----|----|----|----|----|----|------|------|----|----|
| 2 | 3 | 2 | 2 | 2 | 2 | 2 | 4 | 2 | 2 |

### Fortalezas

Se reconoce FastAPI, SQLite, Vault, Strawberry GraphQL, gRPC y Docker Compose. Auth Service, API Gateway, GraphQL Service y Analytics Service son componentes separados, con procesos propios en `docker-compose.yml`. Existe persistencia real de productos y pedidos en `database.py` (`flavors`, `pedidos`, `detalle_pedido`) con volumen `backend-data`.

La seguridad es notable: contraseñas PBKDF2-SHA256 de 200.000 iteraciones con verificación en tiempo constante y hash falso para no revelar existencia de usuario (`auth_service.py:59–90`); sesiones opacas con cookie `HttpOnly` y `SameSite=Lax`; roles `user`/`admin`; control de propiedad en lectura de pedidos y en pagos; regeneración de cabeceras `X-Authenticated-*` por parte del Gateway, de modo que el cliente no puede falsificar identidad (`gateway.py:269–275`).

El Gateway obtiene dinámicamente los secretos desde Vault, valida la sesión mediante `POST /introspect` antes de enrutar, bloquea el acceso directo al backend (403) y dispone de autorización por rol. Se entrega `analytics.proto`, código generado, servidor gRPC y una llamada `LogSale` desde el proceso de pago. El servicio GraphQL está ejecutable y agrega pedido y producto mediante HTTP.

Existen 36 pruebas automatizadas con aserciones, `pytest.ini`, `requirements-dev.txt` y un archivo `EVIDENCIAS.md` con cinco evidencias guiadas y logs reales de los contenedores.

### Aspectos deficientes y hallazgos técnicos

Inventory, Orders y Payments permanecen agrupados en `backend_api.py`; los usuarios y las sesiones se almacenan en los diccionarios `USERS` y `SESSIONS` de `auth_service.py`. No se acreditan cuatro microservicios de negocio independientes.

GraphQL consulta distintas operaciones del **mismo** backend (`/orders/{id}` y `/products/{id}`), sin agregación entre servicios independientes. El pago puede confirmarse directamente, cambiando el estado a `pagado` sin una notificación auténtica del proveedor. Analytics imprime el evento por pantalla sin procesamiento persistente.

Los secretos tienen valores predeterminados en `docker-compose.yml` (`dev-only-token`, `gateway-api-secret-456`) y los contenedores comparten la red por defecto sin segmentación. No se adjunta un ADR con caracterización cuantitativa de la carga. Los logs de evidencia corresponden a una corrida de noviembre y no se acompaña de la salida de la suite de pruebas ni de capturas del flujo completo desde el navegador para esta entrega.

### Acciones de mejora

Independizar los dominios de negocio en procesos propios conservando modelos, rutas y reglas ya desarrolladas; persistir usuarios y sesiones; implementar reservas atómicas de stock y una confirmación de pago autorizada; hacer que GraphQL agregue información de al menos dos servicios independientes; persistir los eventos de analítica; sustituir los secretos de respaldo por configuración externa y segmentar la red; adjuntar la salida real de `pytest -q` y capturas del flujo completo.

### Retroalimentación para el estudiante

Se demuestra comprensión de tecnologías distribuidas, especialmente gRPC, GraphQL y Vault, y una calidad de implementación superior a la media de los equipos evaluados: las pruebas son reales, con aserciones, y la documentación de evidencias es clara. Incorporar tecnologías no sustituye el cumplimiento de los requisitos funcionales: el trabajo debe priorizar autonomía de procesos, consistencia transaccional y evidencias actualizadas. El equipo ha sido clasificado, correctamente, en el grupo que debe **transformar un monolito modular en microservicios**, no en el de entregas incompletas.

### Observación para revisión docente

Se mantiene la nota suministrada, tal como el documento mantiene las notas de todos los equipos. Sin embargo, existen dos criterios con margen para una revisión puntual, equivalente al tratamiento dado a S2–XP9:

- **C4 (Stakeholders y seguridad, nivel 2):** hay hash adaptativo, verificación contra enumeración de usuarios, cookie HttpOnly, roles, propiedad sobre pedidos y pagos y regeneración de identidad en el Gateway. El equipo S3–XP7 obtuvo nivel 3 con Scrypt, sesiones, roles y controles de propiedad de alcance comparable.
- **C9 (Pruebas y reproducibilidad, nivel 2):** la afirmación del informe general es que *"no se acredita suficientemente la ejecución de todas las pruebas"*. La ejecución de `pytest -q` sobre el código entregado arroja **36 pruebas aprobadas en 1,43 s**. Se recomienda exigir como evidencia nueva el archivo de salida de pytest.

Cualquier cambio de nivel debe considerarse una nueva evidencia, no un recálculo automático de la escala de notas.

---

## 4. Evaluación 3 — Integración frontend/backend

**Puntaje propuesto:** 60,00/100 · **Nota estimada:** 4,6 · **Resultado:** Logrado
*(Rúbrica propuesta; no es una nota oficial.)*

| I1 | I2 | I3 | I4 | I5 | I6 | I7 | I8 |
|----|----|----|----|----|----|----|----|
| 4 | 3 | 3 | 2 | 2 | 1 | 2 | 2 |

### Fortalezas

La integración es efectiva y verificable. `frontend/js/api.js` expone `login`, `me`, `products`, `logout`, `getProduct`, `createOrder` y `payOrder`, todos contra `http://<host>:8000` con `credentials: 'include'`. El frontend nunca llama directamente a los puertos internos 9000, 8100 ni 50051.

Se incorporan dos páginas nuevas, `producto.html` y `pago.html`, y el módulo `js/matias.js` implementa detalle de producto, carrito persistente en `localStorage`, cierre de sesión, visualización de contraseña y una pasarela de pago que crea el pedido y lo paga contra el Gateway. El total mostrado al usuario es informativo: el monto definitivo se calcula en el servidor desde `flavors.price` (`backend_api.py:227–244`). El botón de pago se deshabilita durante la operación y los datos de tarjeta no se envían al servidor, decisión adecuada para el entorno académico.

El flujo de autenticación del cliente usa `/auth/me` al cargar la página y actualiza la interfaz según el rol. La navegación y los estilos se mantuvieron consistentes con la Evaluación 1.

### Aspectos deficientes y hallazgos técnicos

El backend de esta carpeta es **byte-idéntico** al de la Evaluación 2 (comparación SHA-256 de todos los archivos): no se incorporaron cambios en los dominios de negocio. Por lo tanto persisten el agrupamiento de Inventory, Orders y Payments en `backend_api.py`, las sesiones en memoria, la ausencia de reservas de stock, la confirmación directa del pago y la analítica que solo imprime.

El archivo `EVIDENCIAS.md` y los cuatro logs de `evidencias/` también son idénticos a los de la Evaluación 2, con fecha 2026-11-18. No se acreditan capturas nuevas del flujo `producto → carrito → pago → GraphQL` desde el navegador, que es precisamente la funcionalidad añadida en esta entrega.

`pago.html` declara `data-requires-session="true"`, pero esa bandera solo provoca la redirección al cerrar sesión; al cargar la página sin sesión, `renderizarPago()` muestra un aviso en lugar de redirect. Bootstrap se carga desde CDN, por lo que el despliegue en el contenedor nginx depende de red externa. No se presenta documentación nueva del flujo de pago ni un ADR con datos de carga.

La pasarela simula la aprobación: no existe verificación de una notificación firmada del proveedor, y el estado del pedido pasa directamente a `pagado`. En el marco del curso esto es aceptable siempre que se mantengan los controles de integridad, pero debe declararse explícitamente como limitación.

### Acciones de mejora

Generar evidencias específicas de la Evaluación 3: capturas de Network del flujo completo y del estado final del pedido en SQLite; incorporar la salida de `pytest -q` y de `verificar.py`; documentar la decisión de pasarela simulada y sus controles; empaquetar Bootstrap localmente o documentar el requisito de red; corregir la redirección de páginas protegidas; y, sobre todo, ejecutar el plan de separación de dominios pendiente de la Evaluación 2.

### Retroalimentación para el estudiante

La tercera entrega cierra correctamente el ciclo de integración: el usuario puede autenticarse, consultar el catálogo real, elegir un producto, crear un pedido y pagarlo, con precios calculados en servidor. Es un avance claro respecto de la Evaluación 1, donde el carrito era local y efímero. La limitación principal no está en el frontend sino en que el backend no evolucionó: la arquitectura sigue siendo un monolito modular con procesos de soporte separados. Para una defensa técnica, el equipo debe poder explicar qué partes son propiamente distribuidas y cuáles siguen agrupadas, y respaldar con evidencias nuevas el flujo que añadió.

---

## 5. Análisis transversal de las tres entregas

### Consolidado del equipo

| Evaluación | Puntaje | Nota | Condición |
|---|---|---|---|
| Evaluación 1 | 65,00/100 (propuesto) | ≈ 4,8 | No oficial |
| Evaluación 2 | 55,50/100 | 4,3 | Oficial, registrada |
| Evaluación 3 | 60,00/100 (propuesto) | ≈ 4,6 | No oficial |

En la Evaluación 2 el equipo ocupa el segundo lugar de los 28 equipos seleccionados, empatado con S1–XPL7 y por debajo de S1–XPL3 (57,75/4,5). La evolución entre entregas es positiva en frontend e integración, y plana en arquitectura del backend.

### Problemas recurrentes y solución esperada

| Dimensión | Hallazgo en el equipo | Mejora requerida |
|---|---|---|
| Arquitectura | Dominios de negocio agrupados en `backend_api.py` | Procesos autónomos y comunicación por contratos |
| Persistencia | Productos y pedidos en SQLite; usuarios y sesiones en memoria | Persistir también identidad y sesiones |
| Seguridad | PBKDF2 y roles correctos; secretos con valores de respaldo | Secretos externalizados y sin valores por defecto |
| Integridad | Precios calculados en servidor; sin reservas ni confirmación de pago | Reservas atómicas y pago autorizado |
| GraphQL | Servidor real, pero agrega dos rutas del mismo backend | Agregación entre servicios independientes |
| Evidencia | Pruebas correctas pero sin salida adjunta; logs de la entrega anterior | Resultados reproducibles y capturas de cada entrega |

### Clasificación según la intervención requerida

El equipo corresponde a la categoría **"Transformar monolito modular en microservicios"**, junto con S1–XPL7, S3–XP1, S3–XP10, S3–XP5, S4–XP30 y S4–XP20. No requiere recuperar archivos faltantes ni evolucionar desde un laboratorio: dispone de código funcional y debe profundizar la autonomía de los componentes.

---

## 6. Plan de intervención y checklist de validación

### Evidencias mínimas exigibles para la defensa técnica

| N.º | Evidencia | Estado del equipo |
|---|---|---|
| 1 | Diagrama actualizado que corresponda al código | Parcial (`arquitectura.dsl` no refleja la separación real) |
| 2 | Inicio de los cuatro microservicios | No acreditado |
| 3 | Persistencia que sobreviva al reinicio | Parcial (productos y pedidos sí; usuarios no) |
| 4 | Autenticación con credenciales válidas e inválidas | Acreditado |
| 5 | Autorización: el cliente no hace operaciones de admin | Acreditado |
| 6 | Propiedad: el cliente no ve pedidos ajenos | Acreditado |
| 7 | Integridad de precios: el servidor ignora precios manipulados | Acreditado |
| 8 | Reserva de stock: se rechazan compras sobre existencias | No acreditado |
| 9 | Pagos con confirmación autorizada | Parcial (simulación con controles) |
| 10 | Gateway que rechaza acceso a servicios internos | Acreditado |
| 11 | GraphQL que agregue dos servicios independientes | No acreditado |
| 12 | Reproducibilidad: instrucciones, dependencias, pruebas | Parcial |
| 13 | Salida de `pytest -q` con aserciones verificables | Acreditado tras ejecución externa; adjuntar al ZIP |
| 14 | Explicación de decisiones y limitaciones | Parcial (faltan ADR cuantitativo y declaración de pasarela simulada) |

**Resultado:** 7 comprobaciones claramente superadas, 5 parciales y 2 no acreditadas (de 14 ítems adaptados).

### Orden recomendado de trabajo

1. Separar `backend_api.py` en Inventory, Orders y Payments con persistencia propia, conservando rutas y reglas actuales.
2. Persistir usuarios y sesiones y externalizar los secretos de `docker-compose.yml`.
3. Reserva atómica de stock y pago con confirmación autorizada; documentar la simulación.
4. GraphQL sobre los nuevos servicios independientes.
5. Regenerar `EVIDENCIAS.md` y `arquitectura.dsl`, adjuntar `pytest -q > resultados.txt` y capturas del flujo de la Evaluación 3.

### Consideraciones finales

Se reitera para este equipo lo que el documento general aplica a todas las secciones: Python, Node.js y .NET no constituyen deficiencia; registrar routers en una sola aplicación corresponde a un monolito modular; compartir base de datos implica menor autonomía, no ausencia de persistencia; y declarar pruebas sin resultados verificables no equivale a demostrar su aprobación. La nota registrada de la Evaluación 2 debe mantenerse tal como fue entregada; este documento es una propuesta de retroalimentación y de trabajo de recuperación, no una modificación del acta.

---

## Anexo — Estado después de la Entrega 3 v2

El plan anterior se ejecutó en la carpeta `entrega 3 v2/` (rama Git `entrega-3-v2`), sin modificar la entrega original. Estado verificado:

| Ítem del checklist | Antes | Después |
|---|---|---|
| Inventory, Orders, Clients y Payments independientes | No | **Sí** (4 procesos + 4 bases SQLite) |
| Persistencia tras reinicio | Parcial | **Sí** (sesión activa tras reiniciar Clients) |
| Reserva de stock y compensación | No | **Sí** (UPDATE atómico y `/release`) |
| Pago con confirmación autorizada | Parcial | **Sí** (callback HMAC verificado) |
| GraphQL entre servicios independientes | No | **Sí** (Orders + Inventory) |
| Analítica persistente | No | **Sí** (tabla `ventas` por gRPC) |
| Secretos sin valores por defecto y redes separadas | Parcial | **Sí** (Vault + `.env`, solo 8080/8000 publicados) |
| Pruebas y evidencias | Parcial | **Sí** (41/41 pruebas, capturas, logs y p95 medido) |

Con esos cambios, los niveles propuestos para la Evaluación 3 serían `I1=4 I2=3 I3=3 I4=4 I5=3 I6=4 I7=3 I8=4`, es decir **≈ 88–92/100 propuestos**. Para la Evaluación 2, una revisión con la nueva evidencia podría sostener `C4=3` y `C9=3` (58,00/100), siempre que el docente acepte la documentación adicional; la nota original queda registrada.

La explicación técnica de las decisiones y sus limitaciones está en `entrega 3 v2/docs/ADR-001-analitica-y-grpc.md`; las evidencias reales, en `entrega 3 v2/EVIDENCIAS.md`.
