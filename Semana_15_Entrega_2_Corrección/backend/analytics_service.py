"""Servicio de analítica gRPC: persistencia de ventas en su propia base de datos."""
import os
from concurrent import futures

import grpc

import analytics_pb2
import analytics_pb2_grpc
import db_analytics
from log_setup import get_logger

logger = get_logger("analytics-service")
PUERTO = int(os.getenv("ANALYTICS_PORT", "50051"))


class AnalyticsServicer(analytics_pb2_grpc.AnalyticsServiceServicer):
    def LogSale(self, request, context):
        venta_id = db_analytics.registrar(request.order_id, request.total)
        logger.info(
            "Venta persistida #%s -> pedido %s por $%s",
            venta_id,
            request.order_id,
            request.total,
        )
        return analytics_pb2.SaleResponse(success=True)


def serve():
    db_analytics.init_db()
    servidor = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    analytics_pb2_grpc.add_AnalyticsServiceServicer_to_server(AnalyticsServicer(), servidor)
    servidor.add_insecure_port(f"[::]:{PUERTO}")
    logger.info("Servicio gRPC de analítica escuchando en %s", PUERTO)
    servidor.start()
    servidor.wait_for_termination()


if __name__ == "__main__":
    serve()
