"""Servicio GraphQL: agrega Orders e Inventory, que son procesos independientes."""
import os
from typing import List, Optional

import strawberry
from fastapi import FastAPI, HTTPException, Request
from strawberry.fastapi import GraphQLRouter

from common import Identity, call_internal

SECRETO = os.getenv("GRAPHQL_SECRET")
ORDERS_SECRET = os.getenv("ORDERS_SECRET")
INVENTORY_SECRET = os.getenv("INVENTORY_SECRET")
ORDERS_URL = os.getenv("ORDERS_URL", "http://orders-service:9300")
INVENTORY_URL = os.getenv("INVENTORY_URL", "http://inventory-service:9200")
for nombre, valor in (
    ("GRAPHQL_SECRET", SECRETO),
    ("ORDERS_SECRET", ORDERS_SECRET),
    ("INVENTORY_SECRET", INVENTORY_SECRET),
):
    if not valor:
        raise RuntimeError(f"{nombre} no configurado")


@strawberry.type
class Product:
    id: int
    name: str
    price: int
    category: str


@strawberry.type
class OrderDetail:
    flavor_id: int
    cantidad: int
    precio_unitario: int
    product: Optional[Product]


@strawberry.type
class OrderSummary:
    id: int
    user_id: str
    total: int
    estado: str
    detalles: List[OrderDetail]


def identidad_de(request: Request) -> Identity:
    return Identity(
        user_id=request.headers.get("X-Authenticated-User", ""),
        username=request.headers.get("X-Authenticated-Username", ""),
        roles=[r for r in request.headers.get("X-Authenticated-Roles", "").split(",") if r],
    )


async def construir_resumen(datos: dict, identidad: Identity) -> OrderSummary:
    """Agrega un pedido de Orders con los productos de Inventory."""
    detalles = []
    for item in datos.get("items", []):
        flavor_id = item["product_id"]
        producto = await call_internal(
            "GET", f"{INVENTORY_URL}/products/{flavor_id}", INVENTORY_SECRET, identity=identidad
        )
        obj = None
        if producto.status_code == 200:
            p = producto.json()
            obj = Product(id=p["id"], name=p["name"], price=p["price"], category=p["category"])
        detalles.append(
            OrderDetail(
                flavor_id=flavor_id,
                cantidad=item["quantity"],
                precio_unitario=item["unit_price"],
                product=obj,
            )
        )
    return OrderSummary(
        id=datos["id"],
        user_id=datos["user_id"],
        total=datos["total"],
        estado=datos["estado"],
        detalles=detalles,
    )


def verificar_gateway(request: Request) -> Identity:
    if request.headers.get("X-Internal-Secret") != SECRETO:
        raise HTTPException(status_code=403, detail="Debe pasar por el API Gateway")
    return identidad_de(request)


@strawberry.type
class Query:
    @strawberry.field
    async def order_summary(self, id: int, info: strawberry.Info) -> OrderSummary:
        request: Request = info.context["request"]
        identidad = verificar_gateway(request)

        pedido = await call_internal(
            "GET", f"{ORDERS_URL}/orders/{id}", ORDERS_SECRET, identity=identidad
        )
        if pedido.status_code != 200:
            raise HTTPException(status_code=pedido.status_code, detail="Pedido no encontrado o sin permisos")
        return await construir_resumen(pedido.json(), identidad)

    @strawberry.field
    async def mis_pedidos(self, info: strawberry.Info) -> List[OrderSummary]:
        """Pedidos del usuario autenticado agregados con Inventory.

        Orders ya filtra por la identidad propagada por el Gateway; si falla
        una dependencia se propaga el error y no se devuelve una lista vacía
        que parezca información completa.
        """
        request: Request = info.context["request"]
        identidad = verificar_gateway(request)

        respuesta = await call_internal(
            "GET", f"{ORDERS_URL}/orders", ORDERS_SECRET, identity=identidad
        )
        if respuesta.status_code != 200:
            raise HTTPException(status_code=respuesta.status_code, detail="No se pudo consultar Orders")
        pedidos = respuesta.json().get("orders", [])
        return [await construir_resumen(pedido, identidad) for pedido in pedidos]


schema = strawberry.Schema(query=Query)


async def get_context(request: Request):
    return {"request": request}


graphql_app = GraphQLRouter(schema, context_getter=get_context)
app = FastAPI(title="GraphQL Gateway - agregación entre servicios")
app.include_router(graphql_app, prefix="/graphql")
