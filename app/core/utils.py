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
