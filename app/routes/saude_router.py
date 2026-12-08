import logging
from fastapi import APIRouter, HTTPException, status
from app.core.config import settings
from app.core.database import db_instance

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["Saúde da API"])


@router.get("", summary="Verifica o status da API e da conexão com o MongoDB")
def verificar_saude():
    """Retorna o estado operacional da aplicação e testa o ping no banco de dados."""
    if db_instance.client is None:
        logger.warning("Verificação de saúde falhou: cliente MongoDB não inicializado.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Conexão com o MongoDB não inicializada.",
        )

    try:
        db_instance.client.admin.command("ping")
        return {
            "status": "ok",
            "api": "Brasil em Dados",
            "versao": "0.1.0",
            "banco_dados": {
                "nome": settings.mongo_db_name,
                "conectado": True,
            },
        }
    except Exception as exc:
        logger.error(f"Falha no ping ao MongoDB durante health check: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Banco de dados MongoDB indisponível no momento.",
        )
