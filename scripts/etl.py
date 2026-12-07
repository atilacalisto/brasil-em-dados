import requests
import logging
from datetime import datetime
from app.core.database import connect_to_mongo, get_database

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger(__name__)

def extrair_estados_e_municipios():
    logger.info("Extraindo estados e municípios da API de Localidades do IBGE...")
    url_estados = "https://servicodados.ibge.gov.br/api/v1/localidades/estados"
    response = requests.get(url_estados)
    response.raise_for_status()
    estados_brutos = response.json()
    
    estados_docs = []
    municipios_docs = []
    
    for est in estados_brutos:
        estados_docs.append({
            "_id": str(est["id"]),
            "codigo_uf": str(est["id"]),
            "nome": est["nome"],
            "sigla": est["sigla"],
            "regiao": est["regiao"]["nome"],
            "populacao_total": 0,
            "pib_total": 0.0,
            "area_km2": None,
            "numero_municipios": 0,
            "idhm_medio": None
        })
        
        url_mun = f"https://servicodados.ibge.gov.br/api/v1/localidades/estados/{est['id']}/municipios"
        res_mun = requests.get(url_mun).json()
        
        for mun in res_mun:
            municipios_docs.append({
                "_id": str(mun["id"]),
                "codigo_ibge": str(mun["id"]),
                "nome": mun["nome"],
                "uf_id": str(est["id"]),
                "mesorregiao": mun["microrregiao"]["mesorregiao"]["nome"] if mun.get("microrregiao") else None,
                "microrregiao": mun["microrregiao"]["nome"] if mun.get("microrregiao") else None,
                "regiao_imediata": mun["regiao-imediata"]["nome"] if mun.get("regiao-imediata") else None,
                "regiao_intermediaria": mun["regiao-imediata"]["regiao-intermediaria"]["nome"] if mun.get("regiao-imediata") else None,
                "area_km2": None,
                "latitude": None,
                "longitude": None
            })
            
    return estados_docs, municipios_docs

def extrair_populacao():
    logger.info("Extraindo estimativas populacionais do IBGE...")
    url = "https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/-1/variaveis/9324?localidades=N6[all]"
    response = requests.get(url)
    response.raise_for_status()
    dados_brutos = response.json()
    
    populacao_docs = []
    
    for resultado in dados_brutos[0]["resultados"]:
        for serie in resultado["series"]:
            municipio_id = str(serie["localidade"]["id"])
            for ano, valor in serie["serie"].items():
                if valor not in ["-", "..."]:
                    populacao_docs.append({
                        "municipio_id": municipio_id,
                        "ano": int(ano),
                        "populacao_estimada": int(valor),
                        "populacao_censo": None,
                        "fonte": "IBGE — Estimativas",
                        "data_referencia": datetime(int(ano), 7, 1),
                        "taxa_crescimento": None
                    })
    return populacao_docs

def executar_etl():
    connect_to_mongo()
    db = get_database()
    
    if db is None:
        logger.error("Não foi possível conectar ao banco de dados. Abortando ETL.")
        return

    estados, municipios = extrair_estados_e_municipios()
    populacao = extrair_populacao()
    
    logger.info("Limpando coleções antigas para evitar duplicatas...")
    db.estados.drop()
    db.municipios.drop()
    db.populacao.drop()
    
    logger.info("Inserindo dados (insert_many)...")
    
    if estados:
        db.estados.insert_many(estados)
        logger.info(f"{len(estados)} estados inseridos.")
        
    if municipios:
        db.municipios.insert_many(municipios)
        logger.info(f"{len(municipios)} municípios inseridos.")
        
    if populacao:
        lote_tamanho = 5000
        for i in range(0, len(populacao), lote_tamanho):
            db.populacao.insert_many(populacao[i:i+lote_tamanho])
        logger.info(f"{len(populacao)} registros de população inseridos.")

    logger.info("ETL concluído com sucesso!")

if __name__ == "__main__":
    executar_etl()