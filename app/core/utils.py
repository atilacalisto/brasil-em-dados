from bson import ObjectId


def serializar_documento(documento: dict | None) -> dict | None:
    if documento is None:
        return None
    resultado = {}
    for chave, valor in documento.items():
        if chave == "_id" and isinstance(valor, ObjectId):
            resultado["_id"] = str(valor)
        else:
            resultado[chave] = _serializar_valor(valor)
    return resultado


def serializar_lista_documentos(documentos: list[dict]) -> list[dict]:
    return [
        doc_serializado
        for doc in documentos
        if (doc_serializado := serializar_documento(doc)) is not None
    ]

def _serializar_valor(valor):
    if isinstance(valor, ObjectId):
        return str(valor)
    if isinstance(valor, list):
        return [_serializar_valor(item) for item in valor]
    if isinstance(valor, dict):
        return serializar_documento(valor)
    return valor


def converter_float(valor, padrao=None):
    if valor is None:
        return padrao
    texto = str(valor).strip()
    if texto in {"", "-", "...", "X", "None", "null", "NA"}:
        return padrao
    try:
        return float(texto.replace(",", "."))
    except ValueError:
        return padrao


def fatiar_periodos(periodos_str: str, tamanho_bloco: int = 2) -> list[str]:
    partes = [p.strip() for p in str(periodos_str).split("|") if p.strip()]
    if not partes:
        return [str(periodos_str)]
    if len(partes) <= tamanho_bloco:
        return [",".join(partes)]
    return [",".join(partes[i : i + tamanho_bloco]) for i in range(0, len(partes), tamanho_bloco)]


def calcular_pib_per_capita(pib_mil_reais: float | None, populacao: int | float | None) -> float | None:
    if pib_mil_reais is None or pib_mil_reais < 0 or populacao is None or populacao <= 0:
        return None
    return round((pib_mil_reais * 1000) / populacao, 2)