import logging

from fastapi import FastAPI

from app.core.error_handlers import registrar_handlers
from app.core.logging_config import setup_logging

setup_logging()
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Brasil em Dados",
    description="API RESTful para explorar dados abertos do IBGE: localidades, população e PIB dos municípios.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

registrar_handlers(app)


@app.get("/", tags=["Raiz"])
def raiz():
    return {"mensagem": "API Brasil em Dados no ar", "docs": "/docs", "redoc": "/redoc"}