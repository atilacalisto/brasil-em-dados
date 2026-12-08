import logging
from pymongo import MongoClient, ASCENDING
from pymongo.database import Database as MongoDatabase
from pymongo.errors import PyMongoError
from app.core.config import settings

logger = logging.getLogger(__name__)


class Database:
    client: MongoClient | None = None
    db: MongoDatabase | None = None


db_instance = Database()


def connect_to_mongo():
    """Inicializa a conexão com o MongoDB e cria os índices."""
    try:
        client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=3000)
        client.admin.command("ping")

        db_instance.client = client
        db_instance.db = client[settings.mongo_db_name]

        logger.info(
            f"Conectado com sucesso ao banco MongoDB: {settings.mongo_db_name}"
        )
        criar_indices()

    except PyMongoError as e:
        db_instance.client = None
        db_instance.db = None
        logger.error(f"Falha crítica ao conectar no MongoDB: {e}")


def close_mongo_connection():
    """Fecha a conexão quando a API for encerrada."""
    if db_instance.client is not None:
        db_instance.client.close()
        db_instance.client = None
        db_instance.db = None
        logger.info("Conexão com o MongoDB encerrada.")


def get_database() -> MongoDatabase | None:
    """Dependência (Dependency Injection) para ser usada nas rotas."""
    return db_instance.db


def criar_indices():
    """RNF02: Cria índices para otimizar as consultas."""
    db = get_database()
    if db is None:
        return

    try:
        db.populacao.create_index(
            [("municipio_id", ASCENDING), ("ano", ASCENDING)],
            name="idx_populacao_mun_ano",
        )
        db.pib.create_index(
            [("municipio_id", ASCENDING), ("ano", ASCENDING)],
            name="idx_pib_mun_ano",
        )
        db.idhm.create_index(
            [("municipio_id", ASCENDING), ("ano", ASCENDING)],
            name="idx_idhm_mun_ano",
        )
        db.municipios.create_index(
            [("uf_id", ASCENDING)],
            name="idx_municipios_uf",
        )
        db.estados.create_index(
            [("codigo_uf", ASCENDING)],
            name="idx_estados_codigo",
        )
        logger.info("Índices do MongoDB criados/verificados com sucesso.")
    except PyMongoError as e:
        logger.error(f"Erro ao criar índices: {e}")
