from datetime import date, datetime, time
from typing import Optional
from bson import ObjectId
from fastapi import HTTPException
from pymongo.database import Database
from app.core.utils import serializar_documento, serializar_lista_documentos
from app.models.populacao import PopulacaoCreate, PopulacaoUpdate


def converter_dados(dados: dict) -> dict:
    if isinstance(dados.get("data_referencia"), date) and not isinstance(
        dados["data_referencia"], datetime
    ):
        dados["data_referencia"] = datetime.combine(dados["data_referencia"], time.min)
    return dados


class PopulacaoService:
    def __init__(self, db: Database):
        self.db = db
        self.collection = db.populacao

    def listar(
        self,
        skip: int,
        limit: int,
        sort_campo: str,
        sort_direcao: int,
        municipio_id: Optional[str] = None,
        ano_inicio: Optional[int] = None,
        ano_fim: Optional[int] = None,
    ):
        filtro: dict = {}
        if municipio_id:
            filtro["municipio_id"] = municipio_id
        if ano_inicio is not None or ano_fim is not None:
            filtro["ano"] = {}
            if ano_inicio is not None:
                filtro["ano"]["$gte"] = ano_inicio
            if ano_fim is not None:
                filtro["ano"]["$lte"] = ano_fim

        cursor = self.collection.find(filtro).skip(skip).limit(limit)
        if sort_campo:
            cursor = cursor.sort(sort_campo, sort_direcao)
        return serializar_lista_documentos(list(cursor))

    def obter(self, id_populacao: str):
        if not ObjectId.is_valid(id_populacao):
            raise HTTPException(status_code=400, detail="ID inválido.")

        pop = self.collection.find_one({"_id": ObjectId(id_populacao)})
        if not pop:
            raise HTTPException(status_code=404, detail="Registro de população não encontrado.")
        return serializar_documento(pop)

    def criar(self, populacao: PopulacaoCreate):
        if not self.db.municipios.find_one({"_id": populacao.municipio_id}):
            raise HTTPException(status_code=400, detail="Município não encontrado.")

        pop_dict = converter_dados(populacao.model_dump())
        resultado = self.collection.insert_one(pop_dict)
        pop_dict["_id"] = str(resultado.inserted_id)
        return serializar_documento(pop_dict)

    def atualizar(self, id_populacao: str, populacao: PopulacaoUpdate):
        if not ObjectId.is_valid(id_populacao):
            raise HTTPException(status_code=400, detail="ID inválido.")

        dados_atualizados = converter_dados(
            {k: v for k, v in populacao.model_dump().items() if v is not None}
        )
        if not dados_atualizados:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")

        resultado = self.collection.update_one(
            {"_id": ObjectId(id_populacao)}, {"$set": dados_atualizados}
        )
        if resultado.matched_count == 0:
            raise HTTPException(status_code=404, detail="Registro não encontrado.")
        return self.obter(id_populacao)

    def deletar(self, id_populacao: str):
        if not ObjectId.is_valid(id_populacao):
            raise HTTPException(status_code=400, detail="ID inválido.")

        resultado = self.collection.delete_one({"_id": ObjectId(id_populacao)})
        if resultado.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Registro não encontrado.")
        return {"mensagem": "Registro deletado com sucesso."}