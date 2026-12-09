from bson import ObjectId
from app.core.utils import serializar_documento, serializar_lista_documentos


def test_serializar_documento_none():
    assert serializar_documento(None) is None


def test_serializar_documento_com_object_id():
    oid = ObjectId()
    doc = {"_id": oid, "nome": "Quixadá", "uf": "CE"}

    resultado = serializar_documento(doc)

    assert resultado == {"_id": str(oid), "nome": "Quixadá", "uf": "CE"}
    # Garante que o dicionário original não foi alterado por referência
    assert isinstance(doc["_id"], ObjectId)


def test_serializar_documento_com_id_string():
    doc = {"_id": "2311306", "nome": "Quixadá"}

    resultado = serializar_documento(doc)

    assert resultado == {"_id": "2311306", "nome": "Quixadá"}


def test_serializar_documento_sem_id():
    doc = {"ano": 2021, "valor": 150000.0}

    resultado = serializar_documento(doc)

    assert resultado == {"ano": 2021, "valor": 150000.0}


def test_serializar_lista_documentos():
    oid1 = ObjectId()
    oid2 = ObjectId()
    docs = [
        {"_id": oid1, "municipio": "Fortaleza"},
        {"_id": oid2, "municipio": "Quixadá"},
    ]

    resultado = serializar_lista_documentos(docs)

    assert resultado == [
        {"_id": str(oid1), "municipio": "Fortaleza"},
        {"_id": str(oid2), "municipio": "Quixadá"},
    ]


def test_serializar_lista_documentos_vazia_e_com_none():
    oid = ObjectId()
    assert serializar_lista_documentos([]) == []
    assert serializar_lista_documentos([None, {"_id": oid, "nome": "Sobral"}]) == [
        {"_id": str(oid), "nome": "Sobral"}
    ]