import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI

from app.core.error_handlers import registrar_handlers
from app.core.logging_config import setup_logging
from app.core.database import connect_to_mongo, close_mongo_connection
from app.core.middleware import registrar_tempo_requisicao
from app.routes.estado_router import router as estado_router
from app.routes.idhm_router import router as idhm_router
from app.routes.municipio_router import router as municipio_router
from app.routes.pib_router import router as pib_router
from app.routes.populacao_router import router as populacao_router
from app.routes.saude_router import router as saude_router
from app.routes.agregacao_router import router as agregacao_router

setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Iniciando conexão com o MongoDB...")
    connect_to_mongo()
    yield
    logger.info("Encerrando conexão com o MongoDB...")
    close_mongo_connection()


app = FastAPI(
    title="Brasil em Dados",
    description="API RESTful para explorar dados abertos do IBGE: localidades, população, PIB e IDHM dos municípios.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.middleware("http")(registrar_tempo_requisicao)
registrar_handlers(app)

app.include_router(estado_router)
app.include_router(idhm_router)
app.include_router(municipio_router)
app.include_router(populacao_router)
app.include_router(pib_router)
app.include_router(saude_router)
app.include_router(agregacao_router)

@app.get("/", tags=["Raiz"])
def raiz():
    return {
        "mensagem": "API Brasil em Dados no ar",
        "docs": "/docs",
        "redoc": "/redoc",
    }
