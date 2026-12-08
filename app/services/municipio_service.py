import re
from fastapi import HTTPException
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError
from app.core.validadores import validar_codigo_municipio
from app.models.municipio import MunicipioCreate, MunicipioUpdate


class MunicipioService:
    def __init__(self, db: Database):
        self.collection = db.municipios
        self.estados = db.estados

    def listar(
        self,
        skip: int = 0,
        limit: int = 100,
        sort_campo: str | None = None,
        sort_direcao: int = 1,
        uf_id: str | None = None,
        nome: str | None = None,
    ):
        filtro = {}
        if uf_id:
            filtro["uf_id"] = uf_id.strip()
        if nome:
            filtro["nome"] = {"$regex": re.escape(nome.strip()), "$options": "i"}

        cursor = self.collection.find(filtro).skip(skip).limit(limit)
        if sort_campo:
            cursor = cursor.sort(sort_campo, sort_direcao)
        return list(cursor)

    def obter(self, codigo_ibge: str):
        codigo = validar_codigo_municipio(codigo_ibge)
        municipio = self.collection.find_one({"_id": codigo})
        if not municipio:
            raise HTTPException(status_code=404, detail="Município não encontrado.")
        return municipio

    def criar(self, municipio: MunicipioCreate):
        dados = municipio.model_dump()
        codigo = validar_codigo_municipio(dados["codigo_ibge"])
        uf_id = dados.get("uf_id") or dados.get("codigo_uf")

        if not uf_id or not self.estados.find_one({"_id": uf_id}):
            raise HTTPException(status_code=400, detail="Estado (uf_id) não encontrado.")

        documento = {
            **dados,
            "_id": codigo,
            "codigo_ibge": codigo,
            "uf_id": uf_id,
        }
        try:
            self.collection.insert_one(documento)
        except DuplicateKeyError:
            raise HTTPException(status_code=400, detail="Município já cadastrado.")

        return self.collection.find_one({"_id": codigo})

    def atualizar(self, codigo_ibge: str, municipio: MunicipioUpdate):
        codigo = validar_codigo_municipio(codigo_ibge)
        dados_atualizados = {
            k: v for k, v in municipio.model_dump().items() if v is not None
        }
        if not dados_atualizados:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")

        if "uf_id" in dados_atualizados:
            if not self.estados.find_one({"_id": dados_atualizados["uf_id"]}):
                raise HTTPException(status_code=400, detail="Estado (uf_id) não encontrado.")

        dados_atualizados.pop("codigo_ibge", None)
        dados_atualizados.pop("_id", None)

        resultado = self.collection.update_one(
            {"_id": codigo}, {"$set": dados_atualizados}
        )
        if resultado.matched_count == 0:
            raise HTTPException(status_code=404, detail="Município não encontrado.")
        return self.obter(codigo)

    def deletar(self, codigo_ibge: str):
        codigo = validar_codigo_municipio(codigo_ibge)
        resultado = self.collection.delete_one({"_id": codigo})
        if resultado.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Município não encontrado.")
        return {"mensagem": "Município deletado com sucesso."}