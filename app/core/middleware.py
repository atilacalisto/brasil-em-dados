import logging
import time
from fastapi import Request

logger = logging.getLogger(__name__)


async def registrar_tempo_requisicao(request: Request, call_next):
    """Middleware que registra método, rota, status e latência (ms) de cada requisição."""
    inicio = time.perf_counter()
    resposta = await call_next(request)
    duracao_ms = (time.perf_counter() - inicio) * 1000

    logger.info(
        f"{request.method} {request.url.path} -> {resposta.status_code} ({duracao_ms:.2f} ms)"
    )
    resposta.headers["X-Process-Time-Ms"] = f"{duracao_ms:.2f}"
    return resposta
