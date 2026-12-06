import logging
from pymongo import MongoClient, ASCENDING
from pymongo.errors import ConnectionFailure
from app.core.config import settings

logger = logging.getLogger(__name__)

class Database:
    client: MongoClient = None
    db = None

db_instance = Database()

def connect_to_mongo():
    """Inicializa a conexão com o MongoDB e cria os índices."""
    try:
        db_instance.client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=3000)
        
        db_instance.client.admin.command('ping')
        db_instance.db = db_instance.client[settings.mongo_db_name]
        
        logger.info(f"Conectado com sucesso ao banco MongoDB: {settings.mongo_db_name}")
        
        criar_indices()
        
    except ConnectionFailure as e:
        logger.error(f"Falha crítica ao conectar no MongoDB: {e}")

def close_mongo_connection():
    """Fecha a conexão quando a API for encerrada."""
    if db_instance.client:
        db_instance.client.close()
        logger.info("Conexão com o MongoDB encerrada.")

def get_database():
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
            name="idx_populacao_mun_ano"
        )
        
        db.pib.create_index(
            [("municipio_id", ASCENDING), ("ano", ASCENDING)], 
            name="idx_pib_mun_ano"
        )
        
        db.idhm.create_index(
            [("municipio_id", ASCENDING), ("ano", ASCENDING)], 
            name="idx_idhm_mun_ano"
        )
        
        db.municipios.create_index(
            [("uf_id", ASCENDING)], 
            name="idx_municipios_uf"
        )
        
        db.estados.create_index(
            [("codigo_uf", ASCENDING)], 
            name="idx_estados_codigo"
        )
        
        logger.info("Índices do MongoDB criados/verificados com sucesso.")
    except Exception as e:
        logger.error(f"Erro ao criar índices: {e}")