import requests
import logging
from datetime import datetime
from app.core.database import connect_to_mongo, get_database
import urllib.parse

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


def converter_float(valor, padrao=None):
    if valor is None or str(valor).strip() in {"", "-", "...", "X", "None", "null", "NA", ""}:
        return padrao
    try:
        return float(str(valor).replace(",", "."))
    except ValueError:
        return padrao


def extrair_pib_api(populacao_por_mun_ano=None):
    logger.info("Buscando PIB municipal na API do IBGE...")
    url = "https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/-1/variaveis/37?localidades=N6[all]"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    dados = response.json()

    documentos = []
    for bloco in dados:
        for resultado in bloco.get("resultados", []):
            for serie in resultado.get("series", []):
                municipio_id = str(serie.get("localidade", {}).get("id", "")).strip()
                if len(municipio_id) != 7 or not municipio_id.isdigit():
                    continue

                for ano_str, valor in serie.get("serie", {}).items():
                    try:
                        ano = int(ano_str)
                    except ValueError:
                        continue

                    pib_total = converter_float(valor, padrao=0.0)
                    pib_per_capita = None
                    if populacao_por_mun_ano:
                        pop = populacao_por_mun_ano.get((municipio_id, ano))
                        if pop and pop > 0:
                            pib_per_capita = round(pib_total / pop, 2)

                    documentos.append({
                        "municipio_id": municipio_id,
                        "ano": ano,
                        "pib_total": pib_total,
                        "pib_per_capita": pib_per_capita,
                        "va_agropecuaria": None,
                        "va_industria": None,
                        "va_servicos": None,
                        "va_administracao_publica": None,
                        "impostos": None,
                    })

    return documentos

def classificar_idhm(valor):
    if valor is None:
        return None
    if valor >= 0.800:
        return "Muito alto"
    if valor >= 0.700:
        return "Alto"
    if valor >= 0.600:
        return "Médio"
    if valor >= 0.500:
        return "Baixo"
    return "Muito baixo"


def extrair_idhm(codigos_municipios_validos=None):
    logger.info("Consultando série de IDHM via API OData")
    filtro = urllib.parse.quote("NIVNOME eq 'Municípios'")
    series = ["ADH_IDHM", "IDHM"]
    itens = []

    for serie in series:
        url = f"https://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='{serie}')?$filter={filtro}"
        response = requests.get(url, timeout=60)
        if response.ok:
            itens = response.json().get("value", [])
            if itens:
                break

    mapa_6 = {}
    if codigos_municipios_validos:
        for cod in codigos_municipios_validos:
            if len(cod) == 7:
                mapa_6.setdefault(cod[:6], []).append(cod)

    agrupado = {}
    for item in itens:
        if not isinstance(item, dict):
            continue

        digitos = "".join(ch for ch in str(item.get("TERCODIGO") or "").strip() if ch.isdigit())
        alvos = []
        if len(digitos) == 7:
            if codigos_municipios_validos is None or digitos in codigos_municipios_validos:
                alvos = [digitos]
        elif len(digitos) == 6 and digitos in mapa_6:
            alvos = mapa_6[digitos]

        if not alvos:
            continue

        ano_texto = "".join(ch for ch in str(item.get("VALDATA") or "").strip()[:10] if ch.isdigit())
        if len(ano_texto) < 4:
            continue
        ano = int(ano_texto[:4])

        valor = converter_float(item.get("VALVALOR"), padrao=None)
        if valor is None:
            continue
        if 1.0 < valor <= 100.0:
            valor = valor / 100.0
        if not (0.0 <= valor <= 1.0):
            continue

        for municipio_id in alvos:
            agrupado[(municipio_id, ano)] = {
                "municipio_id": municipio_id,
                "ano": ano,
                "idhm_geral": round(valor, 3),
                "idhm_renda": None,
                "idhm_longevidade": None,
                "idhm_educacao": None,
                "fonte": "Atlas do Desenvolvimento Humano / Ipeadata OData v4",
                "classificacao": classificar_idhm(valor),
                "metodologia": "Média geométrica das dimensões renda, longevidade e educação",
            }

    return list(agrupado.values())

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

    
    logger.info("Limpando coleções antigas para evitar duplicatas...")
    db.estados.drop()
    db.municipios.drop()
    db.populacao.drop()
    db.pib.drop()
    db.idhm.drop()
    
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

    if pib_docs:
        lote_tamanho = 5000
        for i in range(0, len(pib_docs), lote_tamanho):
            db.pib.insert_many(pib_docs[i:i+lote_tamanho])
        logger.info(f"{len(pib_docs)} registros de PIB inseridos.")

    if idhm_docs:
        lote_tamanho = 5000
        for i in range(0, len(idhm_docs), lote_tamanho):
            db.idhm.insert_many(idhm_docs[i:i+lote_tamanho])
        logger.info(f"{len(idhm_docs)} registros de IDHM inseridos.")

    
    logger.info("ETL concluído com sucesso!")


if __name__ == "__main__":
    executar_etl()