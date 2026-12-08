from bson import ObjectId
from fastapi import HTTPException
from pymongo.database import Database
from app.core.utils import serializar_documento, serializar_lista_documentos
from app.core.validadores import validar_codigo_municipio
from app.models.pib import PibCreate, PibUpdate



class PibService:
    def __init__(self, db: Database):
        self.collection = db.pib
        self.municipios = db.municipios

    def listar(
        self,
        skip: int = 0,
        limit: int = 20,
        sort_campo: str | None = None,
        sort_direcao: int = 1,
        municipio_id: str | None = None,
        ano_inicio: int | None = None,
        ano_fim: int | None = None,
    ):
        filtro = {}
        if municipio_id is not None:
            filtro["municipio_id"] = validar_codigo_municipio(municipio_id)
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

    def obter(self, id_pib: str):
        if not ObjectId.is_valid(id_pib):
            raise HTTPException(status_code=400, detail="ID inválido.")

        registro = self.collection.find_one({"_id": ObjectId(id_pib)})
        if not registro:
            raise HTTPException(status_code=404, detail="Registro de PIB não encontrado.")
        return serializar_documento(registro)

    def criar(self, pib: PibCreate):
        dados = pib.model_dump()
        codigo = validar_codigo_municipio(dados["municipio_id"])
        if not self.municipios.find_one({"_id": codigo}):
            raise HTTPException(status_code=400, detail="Município não encontrado.")

        dados["municipio_id"] = codigo
        resultado = self.collection.insert_one(dados)
        criado = self.collection.find_one({"_id": resultado.inserted_id})
        return serializar_documento(criado)

    def atualizar(self, id_pib: str, pib: PibUpdate):
        if not ObjectId.is_valid(id_pib):
            raise HTTPException(status_code=400, detail="ID inválido.")

        dados_atualizados = {k: v for k, v in pib.model_dump().items() if v is not None}
        if not dados_atualizados:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")

        resultado = self.collection.update_one(
            {"_id": ObjectId(id_pib)}, {"$set": dados_atualizados}
        )
        if resultado.matched_count == 0:
            raise HTTPException(status_code=404, detail="Registro de PIB não encontrado.")
        return self.obter(id_pib)

    def deletar(self, id_pib: str):
        if not ObjectId.is_valid(id_pib):
            raise HTTPException(status_code=400, detail="ID inválido.")

        resultado = self.collection.delete_one({"_id": ObjectId(id_pib)})
        if resultado.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Registro de PIB não encontrado.")
        return {"mensagem": "Registro de PIB deletado com sucesso."}