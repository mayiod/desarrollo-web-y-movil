"""Medición de latencia sobre la arquitectura desplegada (no funciones locales).

Uso: python benchmark.py  (con docker compose arriba)
Salida: resultados_benchmark.json
"""
import concurrent.futures
import json
import os
import time
from datetime import datetime, timezone

import httpx

BASE = os.getenv("BASE_URL", "http://localhost:8000")
N = int(os.getenv("N_REQUESTS", "120"))
WORKERS = int(os.getenv("WORKERS", "10"))
SALIDA = os.path.join(os.path.dirname(__file__), "resultados_benchmark.json")

with httpx.Client(base_url=BASE, timeout=10) as cliente:
    login = cliente.post("/auth/login", json={"username": "ana", "password": "1234"})
    login.raise_for_status()
    token = cliente.cookies.get("session_token")


def una_llamada(_):
    inicio = time.perf_counter()
    with httpx.Client(base_url=BASE, cookies={"session_token": token}, timeout=10) as cliente:
        respuesta = cliente.get("/api/products")
    return (time.perf_counter() - inicio) * 1000, respuesta.status_code


with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as ejecutor:
    mediciones = list(ejecutor.map(una_llamada, range(N)))

latencias = sorted(latencia for latencia, _ in mediciones)
codigos = [codigo for _, codigo in mediciones]


def percentil(p):
    return round(latencias[min(len(latencias) - 1, int(p * (len(latencias) - 1)))], 2)


resultado = {
    "fecha": datetime.now(timezone.utc).isoformat(),
    "escenario": "GET /api/products autenticado via Gateway (Clients + Vault + Inventory + SQLite)",
    "peticiones": N,
    "concurrencia": WORKERS,
    "http_200": codigos.count(200),
    "latencia_p50_ms": percentil(0.50),
    "latencia_p95_ms": percentil(0.95),
    "latencia_max_ms": round(latencias[-1], 2),
}
with open(SALIDA, "w", encoding="utf-8") as archivo:
    json.dump(resultado, archivo, ensure_ascii=False, indent=2)
print(json.dumps(resultado, ensure_ascii=False, indent=2))
