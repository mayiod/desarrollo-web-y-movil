workspace {
    model {
        cliente = person "Cliente de la heladería" "Compra helados y paletas desde el navegador"

        frio = softwareSystem "Frío Natural" "Plataforma de comercio electrónico" {
            frontend = container "Frontend" "nginx :8080; HTML, CSS y JavaScript" "nginx" "Interfaz de catálogo, carrito y pasarela; todas sus llamadas van al Gateway"
            gateway = container "API Gateway" "FastAPI :8000" "Python/FastAPI" "Único punto de entrada: sesión, autorización por rol, secretos y enrutamiento"
            vault = container "Vault" "Vault dev :8200, solo en backend-net" "HashiCorp Vault" "Guarda secretos técnicos por servicio; vault-init los carga al arrancar"

            clients = container "Clients Service" "FastAPI :8100" "Python/FastAPI" "Usuarios PBKDF2, sesiones persistentes e introspección"
            inventory = container "Inventory Service" "FastAPI :9200" "Python/FastAPI" "Catálogo y reservas atómicas de stock"
            orders = container "Orders Service" "FastAPI :9300" "Python/FastAPI" "Pedidos, precios oficiales y compensación de reservas"
            payments = container "Payments Service" "FastAPI :9400" "Python/FastAPI" "Intenciones de pago, callback firmado e idempotencia"
            provider = container "Payment Provider" "FastAPI :9500" "Python/FastAPI" "Proveedor simulado: envía callback con firma HMAC"
            graphql = container "GraphQL Service" "Strawberry :8050" "Python/Strawberry" "Agregación de Orders e Inventory"
            analytics = container "Analytics Service" "gRPC :50051" "Python/gRPC" "Persiste las ventas confirmadas"

            dbClients = container "clients.db" "Usuarios y sesiones" "SQLite"
            dbInventory = container "inventory.db" "Productos y reservas" "SQLite"
            dbOrders = container "orders.db" "Pedidos y detalle" "SQLite"
            dbPayments = container "payments.db" "Intenciones de pago" "SQLite"
            dbAnalytics = container "analytics.db" "Ventas" "SQLite"

            cliente -> frontend "Compra y consulta" "HTTPS"
            frontend -> gateway "Llamadas a la API con cookie HttpOnly" "HTTP/JSON :8000"
            gateway -> vault "Obtiene secretos por servicio" "HTTP :8200"
            gateway -> clients "Valida la sesión (/introspect)" "HTTP :8100"
            gateway -> inventory "Enruta catálogo y reservas" "HTTP :9200"
            gateway -> orders "Enruta pedidos" "HTTP :9300"
            gateway -> payments "Enruta pagos" "HTTP :9400"
            gateway -> graphql "Enruta consultas" "HTTP :8050"

            orders -> inventory "Consulta precios y reserva stock" "HTTP :9200"
            payments -> orders "Consulta pedido y confirma pago" "HTTP :9300"
            payments -> provider "Solicita el cobro" "HTTP :9500"
            provider -> payments "Callback con X-Provider-Signature (HMAC)" "HTTP :9400"
            payments -> analytics "Notifica la venta (LogSale)" "gRPC :50051"
            graphql -> orders "Obtiene el pedido" "HTTP :9300"
            graphql -> inventory "Obtiene cada producto" "HTTP :9200"

            clients -> dbClients "Lee y escribe" "SQL"
            inventory -> dbInventory "Lee y escribe" "SQL"
            orders -> dbOrders "Lee y escribe" "SQL"
            payments -> dbPayments "Lee y escribe" "SQL"
            analytics -> dbAnalytics "Escribe" "SQL"
        }

        views {
            container frio {
                title "Contenedores — Entrega 3 v2"
                include *
                autolayout lr
            }

            dynamic frio "Flujo de compra y pago" {
                title "Flujo dinámico — verificación de pago firmado"
                cliente -> frontend "1. Pagar ahora"
                frontend -> gateway "2. POST /api/orders y /api/payments/{id}"
                gateway -> clients "3. Introspección de la sesión"
                gateway -> orders "4. POST /orders"
                orders -> inventory "5. POST /reservations (descuento atómico)"
                gateway -> payments "6. POST /payments/{id}"
                payments -> orders "7. GET /orders/{id} (monto oficial)"
                payments -> provider "8. POST /charge"
                provider -> payments "9. Callback firmado con HMAC"
                payments -> orders "10. POST /orders/{id}/confirm"
                payments -> analytics "11. gRPC LogSale"
                autolayout lr
            }
        }
    }
}
