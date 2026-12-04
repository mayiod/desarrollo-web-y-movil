"""Configuración de logs de los servicios.

Cada contenedor escribe a stdout con el formato::

    2026-11-17 20:10:03 [INFO] [api-gateway] Enrutando GET /api/products -> ...

Así `docker logs <contenedor>` muestra la traza completa del flujo
Frontend -> Gateway -> Auth Service -> Backend -> SQLite.
"""
import logging
import os
import sys

_configured: set[str] = set()


def get_logger(service: str) -> logging.Logger:
    """Devuelve un logger con el nombre del servicio en cada línea."""
    logger = logging.getLogger(f"frio.{service}")
    if service not in _configured:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter(
                f"%(asctime)s [%(levelname)s] [{service}] %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
        )
        logger.addHandler(handler)
        logger.setLevel(os.getenv("LOG_LEVEL", "INFO").upper())
        logger.propagate = False
        _configured.add(service)
    return logger
