import logging
import requests
from app.core.utils import calcular_pib_per_capita, converter_float, fatiar_periodos

logger = logging.getLogger(__name__)

VARIAVEIS_PIB = {
    37: "pib_total",
    513: "va_agropecuaria",
    517: "va_industria",
    6575: "va_servicos",
    525: "va_administracao_publica",
    543: "impostos",
}


def obter_anos_disponiveis_pib() -> list[str]:
    """Consulta os períodos disponíveis na tabela SIDRA 5938 e retorna os últimos 4 anos."""
    url = "https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos"
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    periodos = [
        str(item.get("id")).strip()
        for item in response.json()
        if isinstance(item, dict) and str(item.get("id", "")).strip().isdigit()
    ]
    periodos.sort()
    return periodos[-4:] if periodos else ["-1"]


def _consultar_bloco_pib(bloco_per: str, ids_vars: str) -> list[dict]:
    url = (
        f"https://servicodados.ibge.gov.br/api/v3/agregados/5938/periodos/{bloco_per}"
        f"/variaveis/{ids_vars}?localidades=N6[all]"
    )
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    return response.json()


def extrair_pib_api(populacao_por_mun_ano=None, periodos: str | None = None):
    logger.info("Buscando PIB municipal e componentes setoriais na API do IBGE...")
    ids_vars = ",".join(str(v) for v in VARIAVEIS_PIB.keys())

    if periodos is None:
        anos = obter_anos_disponiveis_pib()
        periodos_resolvidos = "|".join(anos)
    else:
        periodos_resolvidos = periodos

    blocos_periodo = fatiar_periodos(periodos_resolvidos, tamanho_bloco=2)

    agrupado: dict[tuple[str, int], dict] = {}
    descartados_sem_pib = 0

    for bloco_per in blocos_periodo:
        dados = _consultar_bloco_pib(bloco_per, ids_vars)

        for bloco in dados:
            try:
                var_id = int(str(bloco.get("id", "")).strip())
            except ValueError:
                continue

            campo_destino = VARIAVEIS_PIB.get(var_id)
            if not campo_destino:
                continue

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

                        valor_num = converter_float(valor, padrao=None)
                        chave = (municipio_id, ano)

                        if chave not in agrupado:
                            agrupado[chave] = {
                                "municipio_id": municipio_id,
                                "ano": ano,
                                "pib_total": None,
                                "pib_per_capita": None,
                                "va_agropecuaria": None,
                                "va_industria": None,
                                "va_servicos": None,
                                "va_administracao_publica": None,
                                "impostos": None,
                            }

                        agrupado[chave][campo_destino] = valor_num

    documentos = []
    for (_, ano), doc in agrupado.items():
        pib_total = doc["pib_total"]
        if pib_total is None or pib_total < 0:
            descartados_sem_pib += 1
            continue

        pop = (populacao_por_mun_ano or {}).get((doc["municipio_id"], ano))
        doc["pib_per_capita"] = calcular_pib_per_capita(pib_total, pop)
        documentos.append(doc)

    logger.info(
        f"PIB processado: {len(documentos)} registros válidos | {descartados_sem_pib} descartados por PIB ausente/inválido."
    )
    return documentos
