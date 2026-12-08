# Entrega 3 — Heladería Frío Natural (`Semana_16_Entrega_3`)

**Equipo:** S4–XP20 (Christian Ayo González y Matías)  
**Rama:** `main` · **Versión evaluada:** `<HASH_COMMIT_FINAL>`  
**Caso de negocio:** Plataforma web de pedidos y gestión de inventario para Heladería Frío Natural.

Aplicación web responsiva integrada de extremo a extremo con una arquitectura de microservicios en FastAPI/Uvicorn, API Gateway, autenticación mediante cookies `HttpOnly`, gestión de secretos en HashiCorp Vault, agregación GraphQL y analítica persistente vía gRPC.

---

## Qué integra esta versión

* **Microservicios reales por dominio (`backend/`):** `clients-service`, `inventory-service`, `orders-service`, `payments-service`, `graphql-service` y `analytics-service`, cada uno con su propia base SQLite persistente en volumen Docker.
* **Seguridad y secretos:** Todo el tráfico del navegador pasa por `api-gateway` (`:8000`), que valida sesión vía `/introspect` y utiliza secretos independientes gestionados en HashiCorp Vault (`:8200`). Solo se exponen los puertos `8080` (frontend) y `8000` (gateway).
* **Catálogo e inventario en tiempo real (`index.html`, `pages/producto.html`):** Grillas de helados y paletas hidratadas desde `GET /api/products` con stock en kilogramos (`stock_kg`), alertas de últimas unidades y conciliación del carrito (`localStorage`) contra disponibilidad real.
* **Compra, reserva atómica y pago firmado (`pages/pago.html`):** Creación de órdenes con reserva de stock en `inventory-service`, compensación automática ante fallos y confirmación mediante webhook firmado con HMAC-SHA256 desde `payment-provider` (**doble de prueba** que simula la pasarela externa).
* **Agregación GraphQL en interfaz (`pages/usuario.html`):** El perfil de usuario consume `POST /graphql` (`orderSummary`) combinando datos de `orders-service` e `inventory-service` para mostrar el detalle consolidado de cada pedido.
* **Control de acceso por rol (`pages/admin.html`):** Panel exclusivo para rol `admin` con creación, actualización de stock en kg y eliminación de productos en SQLite.

### Dependencias y limitaciones declaradas

* **Componentes reales:** Frontend Nginx, API Gateway, Clients, Inventory, Orders, Payments, GraphQL, Analytics (gRPC) y HashiCorp Vault.
* **Doble de prueba:** `payment-provider` simula el contrato de una pasarela externa con firma HMAC-SHA256; acredita el flujo contractual firmado, no interoperabilidad bancaria real.
* **Limitaciones del entorno:** Ejecución local en Docker Compose sobre HTTP sin TLS y pruebas responsivas realizadas mediante emulación de viewport móvil (`390×844`).

---

## Arranque y restauración del entorno reproducible

### 1. Configuración inicial

Verifica que `backend/.env` exista a partir de `backend/.env.example` con los siete secretos requeridos (el archivo `.env` real está excluido en `.gitignore`).

### 2. Iniciar servicios

Desde `Semana_16_Entrega_3/backend` en PowerShell:

```powershell
docker compose up --build -d
docker compose ps