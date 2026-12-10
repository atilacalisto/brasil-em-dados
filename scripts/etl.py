import requests
import logging
from datetime import datetime
from app.core.database import connect_to_mongo, get_database
import urllib.parse
from app.core.utils import converter_float
from scripts.etl_pib import extrair_pib_api
from scripts.etl_idhm import extrair_idhm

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

def atualizar_totais_estados(db):
    logger.info("Calculando totais agregados de estados a partir das coleções carregadas...")

    contagem_mun = {
        doc["_id"]: doc["total"]
        for doc in db.municipios.aggregate([
            {"$group": {"_id": "$uf_id", "total": {"$sum": 1}}}
        ])
    }

    pop_recente_mun = {
        doc["_id"]: doc["pop"]
        for doc in db.populacao.aggregate([
            {"$sort": {"ano": -1}},
            {
                "$group": {
                    "_id": "$municipio_id",
                    "pop": {"$first": "$populacao_estimada"},
                }
            },
        ])
    }

    ultimo_pib = db.pib.find_one(sort=[("ano", -1)])
    pib_por_mun = {}
    if ultimo_pib:
        ano_pib = ultimo_pib["ano"]
        pib_por_mun = {
            doc["_id"]: doc["pib"]
            for doc in db.pib.aggregate([
                {"$match": {"ano": ano_pib}},
                {"$group": {"_id": "$municipio_id", "pib": {"$sum": "$pib_total"}}},
            ])
        }

    
    ultimo_idhm = db.idhm.find_one(sort=[("ano", -1)])
    idhm_por_mun = {}
    if ultimo_idhm:
        ano_idhm = ultimo_idhm["ano"]
        idhm_por_mun = {
            doc["_id"]: doc["idhm"]
            for doc in db.idhm.aggregate([
                {"$match": {"ano": ano_idhm}},
                {"$group": {"_id": "$municipio_id", "idhm": {"$avg": "$idhm_geral"}}},
            ])
        }

    
    mun_para_uf = {
        m["_id"]: m["uf_id"]
        for m in db.municipios.find({}, {"_id": 1, "uf_id": 1})
    }

    pop_uf: dict[str, int] = {}
    pib_uf: dict[str, float] = {}
    idhm_vals_uf: dict[str, list[float]] = {}

    for mun_id, uf_id in mun_para_uf.items():
        if mun_id in pop_recente_mun and pop_recente_mun[mun_id] is not None:
            pop_uf[uf_id] = pop_uf.get(uf_id, 0) + int(pop_recente_mun[mun_id])
        if mun_id in pib_por_mun and pib_por_mun[mun_id] is not None:
            pib_uf[uf_id] = pib_uf.get(uf_id, 0.0) + float(pib_por_mun[mun_id])
        if mun_id in idhm_por_mun and idhm_por_mun[mun_id] is not None:
            idhm_vals_uf.setdefault(uf_id, []).append(float(idhm_por_mun[mun_id]))

    for est in db.estados.find({}, {"_id": 1}):
        uf = est["_id"]
        lista_idhm = idhm_vals_uf.get(uf, [])
        idhm_medio = round(sum(lista_idhm) / len(lista_idhm), 3) if lista_idhm else None

        db.estados.update_one(
            {"_id": uf},
            {
                "$set": {
                    "numero_municipios": contagem_mun.get(uf, 0),
                    "populacao_total": pop_uf.get(uf, 0),
                    "pib_total": round(pib_uf.get(uf, 0.0), 2),
                    "idhm_medio": idhm_medio,
                }
            },
        )

    logger.info("Totais de estados atualizados com sucesso.")


def extrair_populacao(periodos: str = "-14"):
    logger.info("Extraindo estimativas populacionais do IBGE...")
    url = (
        f"https://servicodados.ibge.gov.br/api/v3/agregados/6579/periodos/{periodos}"
        "/variaveis/9324?localidades=N6[all]"
    )
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    dados_brutos = response.json()

    populacao_docs = []
    for bloco in dados_brutos:
        for resultado in bloco.get("resultados", []):
            for serie in resultado.get("series", []):
                municipio_id = str(serie.get("localidade", {}).get("id", "")).strip()
                if len(municipio_id) != 7 or not municipio_id.isdigit():
                    continue
                for ano_str, valor in serie.get("serie", {}).items():
                    numero = converter_float(valor, padrao=None)
                    if numero is None or numero < 0:
                        continue
                    ano = int(ano_str)
                    populacao_docs.append({
                        "municipio_id": municipio_id,
                        "ano": ano,
                        "populacao_estimada": int(numero),
                        "populacao_censo": None,
                        "fonte": "IBGE — Estimativas",
                        "data_referencia": datetime(ano, 7, 1),
                        "taxa_crescimento": None,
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
    pop_map = {(doc["municipio_id"], doc["ano"]): doc["populacao_estimada"] for doc in populacao}
    pib_docs = extrair_pib_api(populacao_por_mun_ano=pop_map)
    codigos_validos = {doc["_id"] for doc in municipios}
    idhm_docs = extrair_idhm(codigos_municipios_validos=codigos_validos)

    extractions = {
        "estados": estados,
        "municipios": municipios,
        "populacao": populacao,
        "pib": pib_docs,
        "idhm": idhm_docs,
    }
    vazias = [nome for nome, itens in extractions.items() if not itens]
    if vazias:
        logger.error(
            f"Extração vazia para: {', '.join(vazias)}. Abortando ETL antes de apagar dados existentes."
        )
        return

    logger.info("Limpando documentos antigos (preservando índices)...")
    for colecao in (db.estados, db.municipios, db.populacao, db.pib, db.idhm):
        colecao.delete_many({})

    logger.info("Inserindo dados (insert_many)...")

    db.estados.insert_many(estados)
    logger.info(f"{len(estados)} estados inseridos.")

    db.municipios.insert_many(municipios)
    logger.info(f"{len(municipios)} municípios inseridos.")

    lote_tamanho = 5000
    for i in range(0, len(populacao), lote_tamanho):
        db.populacao.insert_many(populacao[i : i + lote_tamanho])
    logger.info(f"{len(populacao)} registros de população inseridos.")

    for i in range(0, len(pib_docs), lote_tamanho):
        db.pib.insert_many(pib_docs[i : i + lote_tamanho])
    logger.info(f"{len(pib_docs)} registros de PIB inseridos.")

    for i in range(0, len(idhm_docs), lote_tamanho):
        db.idhm.insert_many(idhm_docs[i : i + lote_tamanho])
    logger.info(f"{len(idhm_docs)} registros de IDHM inseridos.")

    atualizar_totais_estados(db)
    logger.info("ETL concluído com sucesso!")



if __name__ == "__main__":
    executar_etl()
