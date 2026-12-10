import logging
import urllib.parse
import requests
from app.core.utils import converter_float

logger = logging.getLogger(__name__)

SERIES_IDHM = {
    "ADH_IDHM": "idhm_geral",
    "ADH_IDHM_R": "idhm_renda",
    "ADH_IDHM_L": "idhm_longevidade",
    "ADH_IDHM_E": "idhm_educacao",
}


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


def normalizar_idhm(valor_bruto):
    valor = converter_float(valor_bruto, padrao=None)
    if valor is None:
        return None
    if 1.0 < valor <= 100.0:
        valor = valor / 100.0
    if not (0.0 <= valor <= 1.0):
        return None
    return round(valor, 3)


def alvos_municipio(item: dict, codigos_municipios_validos: set[str] | None, mapa_6: dict[str, list[str]]) -> list[str]:
    digitos = "".join(ch for ch in str(item.get("TERCODIGO") or "").strip() if ch.isdigit())
    if len(digitos) == 7:
        if codigos_municipios_validos is None or digitos in codigos_municipios_validos:
            return [digitos]
        return []
    if len(digitos) == 6 and digitos in mapa_6:
        return mapa_6[digitos]
    return []


def extrair_ano(item: dict) -> int | None:
    ano_texto = "".join(ch for ch in str(item.get("VALDATA") or "").strip()[:10] if ch.isdigit())
    if len(ano_texto) < 4:
        return None
    return int(ano_texto[:4])


def extrair_idhm(codigos_municipios_validos=None):
    logger.info("Consultando séries de IDHM (geral e dimensões) via API OData...")
    filtro = urllib.parse.quote("NIVNOME eq 'Municípios'")

    mapa_6: dict[str, list[str]] = {}
    if codigos_municipios_validos:
        for cod in codigos_municipios_validos:
            if len(cod) == 7:
                mapa_6.setdefault(cod[:6], []).append(cod)

    agrupado: dict[tuple[str, int], dict] = {}

    for codigo_serie, campo_destino in SERIES_IDHM.items():
        url = (
            f"https://www.ipeadata.gov.br/api/odata4/ValoresSerie(SERCODIGO='{codigo_serie}')"
            f"?$filter={filtro}"
        )
        response = requests.get(url, timeout=120)
        response.raise_for_status()
        itens = response.json().get("value", [])

        if not itens and codigo_serie == "ADH_IDHM":
            raise RuntimeError("Ipeadata retornou 0 itens para ADH_IDHM.")

        for item in itens:
            if not isinstance(item, dict):
                continue

            alvos = alvos_municipio(item, codigos_municipios_validos, mapa_6)
            if not alvos:
                continue

            ano = extrair_ano(item)
            if ano is None:
                continue

            valor = normalizar_idhm(item.get("VALVALOR"))
            if valor is None:
                continue

            for municipio_id in alvos:
                chave = (municipio_id, ano)
                if chave not in agrupado:
                    agrupado[chave] = {
                        "municipio_id": municipio_id,
                        "ano": ano,
                        "idhm_geral": None,
                        "idhm_renda": None,
                        "idhm_longevidade": None,
                        "idhm_educacao": None,
                        "fonte": "Atlas do Desenvolvimento Humano / Ipeadata OData v4",
                        "classificacao": None,
                        "metodologia": "Média geométrica das dimensões renda, longevidade e educação",
                    }
                agrupado[chave][campo_destino] = valor

    documentos = []
    for doc in agrupado.values():
        if doc["idhm_geral"] is None:
            continue
        doc["classificacao"] = classificar_idhm(doc["idhm_geral"])
        documentos.append(doc)

    if not documentos:
        raise RuntimeError("Nenhum registro válido de IDHM foi montado após a limpeza.")

    return documentos
