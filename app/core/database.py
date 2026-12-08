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
    try:
        db_instance.client = MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=3000)
        db_instance.client.admin.command('ping')
        db_instance.db = db_instance.client[settings.mongo_db_name]
        
        logger.info(f"Conectado com sucesso ao banco MongoDB: {settings.mongo_db_name}")
        
        criar_indices()
        
    except ConnectionFailure as e:
        logger.error(f"Falha crítica ao conectar no MongoDB: {e}")

def close_mongo_connection():
    if db_instance.client:
        db_instance.client.close()
        logger.info("Conexão com o MongoDB encerrada.")

def get_database():
    if db_instance.db is None:
        connect_to_mongo()
        
    if db_instance.db is None:
        raise ConnectionFailure("Não foi possível conectar ao banco de dados.")
        
    return db_instance.db

def criar_indices():
    db = db_instance.db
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