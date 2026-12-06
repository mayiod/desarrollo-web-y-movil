"""Cliente gRPC opcional para notificar ventas al servicio de analítica."""
import os

from log_setup import get_logger

logger = get_logger("analytics-client")


def log_sale(pedido_id: int, total: int) -> bool:
    host = os.getenv("GRPC_ANALYTICS_HOST", "analytics-service:50051")
    try:
        import grpc
        import analytics_pb2
        import analytics_pb2_grpc
    except Exception as exc:  # entornos sin la extensión nativa de gRPC
        logger.warning("Analítica no disponible en este entorno (%s)", exc)
        return False
    try:
        with grpc.insecure_channel(host) as channel:
            stub = analytics_pb2_grpc.AnalyticsServiceStub(channel)
            stub.LogSale(analytics_pb2.SaleRequest(order_id=pedido_id, total=total), timeout=2)
        logger.info("Venta del pedido %s notificada a analítica por gRPC", pedido_id)
        return True
    except Exception as exc:
        logger.warning("No se pudo notificar la venta del pedido %s (%s)", pedido_id, exc)
        return False
