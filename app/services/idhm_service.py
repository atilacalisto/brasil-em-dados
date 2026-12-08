from bson import ObjectId
from fastapi import HTTPException
from pymongo.database import Database
from app.core.utils import serializar_documento, serializar_lista_documentos
from app.core.validadores import validar_codigo_municipio
from app.models.idhm import IdhmCreate, idhmUpdate


class IdhmService:
    def __init__(self, db: Database):
        self.collection = db.idhm
        self.municipios = db.municipios

    def listar(
        self,
        skip: int = 0,
        limit: int = 20,
        sort_campo: str | None = None,
        sort_direcao: int = 1,
        municipio_id: str | None = None,
        ano: int | None = None,
        ano_inicio: int | None = None,
        ano_fim: int | None = None,
        classificacao: str | None = None,
    ):
        filtro = {}
        if municipio_id is not None:
            filtro["municipio_id"] = validar_codigo_municipio(municipio_id)

        filtro_ano = {}
        if ano is not None:
            filtro_ano["$eq"] = ano
        if ano_inicio is not None:
            filtro_ano["$gte"] = ano_inicio
        if ano_fim is not None:
            filtro_ano["$lte"] = ano_fim
        if filtro_ano:
            filtro["ano"] = ano if len(filtro_ano) == 1 and "$eq" in filtro_ano else filtro_ano

        if classificacao is not None:
            filtro["classificacao"] = {"$regex": classificacao, "$options": "i"}

        cursor = self.collection.find(filtro).skip(skip).limit(limit)
        if sort_campo:
            cursor = cursor.sort(sort_campo, sort_direcao)
        return serializar_lista_documentos(list(cursor))

    def ranking(self, ano: int | None = None, limit: int = 10):
        filtro = {}
        if ano is not None:
            filtro["ano"] = ano

        cursor = (
            self.collection.find(filtro)
            .sort("idhm_geral", -1)
            .limit(limit)
        )
        return serializar_lista_documentos(list(cursor))

    def obter(self, id_idhm: str):
        if not ObjectId.is_valid(id_idhm):
            raise HTTPException(status_code=400, detail="ID inválido.")

        registro = self.collection.find_one({"_id": ObjectId(id_idhm)})
        if not registro:
            raise HTTPException(status_code=404, detail="Registro de IDHM não encontrado.")
        return serializar_documento(registro)

    def criar(self, idhm: IdhmCreate):
        dados = idhm.model_dump()
        codigo = validar_codigo_municipio(dados["municipio_id"])
        if not self.municipios.find_one({"_id": codigo}):
            raise HTTPException(status_code=400, detail="Município não encontrado.")

        dados["municipio_id"] = codigo
        resultado = self.collection.insert_one(dados)
        criado = self.collection.find_one({"_id": resultado.inserted_id})
        return serializar_documento(criado)

    def atualizar(self, id_idhm: str, idhm: idhmUpdate):
        if not ObjectId.is_valid(id_idhm):
            raise HTTPException(status_code=400, detail="ID inválido.")

        dados_atualizados = {k: v for k, v in idhm.model_dump().items() if v is not None}
        if not dados_atualizados:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")

        resultado = self.collection.update_one(
            {"_id": ObjectId(id_idhm)}, {"$set": dados_atualizados}
        )
        if resultado.matched_count == 0:
            raise HTTPException(status_code=404, detail="Registro de IDHM não encontrado.")
        return self.obter(id_idhm)

    def deletar(self, id_idhm: str):
        if not ObjectId.is_valid(id_idhm):
            raise HTTPException(status_code=400, detail="ID inválido.")

        resultado = self.collection.delete_one({"_id": ObjectId(id_idhm)})
        if resultado.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Registro de IDHM não encontrado.")
        return {"mensagem": "Registro de IDHM deletado com sucesso."}