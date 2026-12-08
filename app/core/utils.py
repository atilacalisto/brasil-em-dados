from bson import ObjectId


def serializar_documento(documento: dict | None) -> dict | None:
    if documento is None:
        return None
    resultado = dict(documento)
    if "_id" in resultado and isinstance(resultado["_id"], ObjectId):
        resultado["_id"] = str(resultado["_id"])
    return resultado


def serializar_lista_documentos(documentos: list[dict]) -> list[dict]:
    return [
        doc_serializado
        for doc in documentos
        if (doc_serializado := serializar_documento(doc)) is not None
    ]
