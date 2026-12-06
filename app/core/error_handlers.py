import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pymongo.errors import ServerSelectionTimeoutError, ConnectionFailure

logger = logging.getLogger(__name__)


def resposta_erro(status_code: int, mensagem: str, detalhes=None) -> JSONResponse:
    corpo = {"erro": {"codigo": status_code, "mensagem": mensagem}}
    if detalhes is not None:
        corpo["erro"]["detalhes"] = detalhes
    return JSONResponse(status_code=status_code, content=corpo)


async def tratar_http_exception(request: Request, exc: StarletteHTTPException):
    logger.warning("HTTP %s em %s: %s", exc.status_code, request.url.path, exc.detail)
    return resposta_erro(exc.status_code, str(exc.detail))


async def tratar_validacao(request: Request, exc: RequestValidationError):
    erros = [
        {"campo": ".".join(str(p) for p in e["loc"]), "mensagem": e["msg"]}
        for e in exc.errors()
    ]
    logger.warning("Validação falhou em %s: %s", request.url.path, erros)
    return resposta_erro(422, "Dados de entrada inválidos.", erros)


async def tratar_erro_conexao_db(request: Request, exc: Exception):
    logger.error("Falha de conexão com o MongoDB na rota %s: %s", request.url.path, str(exc))
    return resposta_erro(
        status_code=503,
        mensagem="Serviço indisponível: não foi possível comunicar com o banco de dados. Tente novamente mais tarde."
    )


async def tratar_erro_inesperado(request: Request, exc: Exception):
    logger.exception("Erro inesperado em %s", request.url.path)
    return resposta_erro(500, "Erro interno do servidor.")


def registrar_handlers(app: FastAPI) -> None:
    app.add_exception_handler(StarletteHTTPException, tratar_http_exception)
    app.add_exception_handler(RequestValidationError, tratar_validacao)
    app.add_exception_handler(ServerSelectionTimeoutError, tratar_erro_conexao_db)
    app.add_exception_handler(ConnectionFailure, tratar_erro_conexao_db)
    app.add_exception_handler(Exception, tratar_erro_inesperado)