from pymongo.database import Database
from fastapi import HTTPException
from app.models.estado import EstadoCreate, EstadoUpdate

class EstadoService:
    def __init__(self, db: Database):
        self.collection = db.estados

    def listar(self, skip: int, limit: int, sort_campo: str, sort_direcao: int):
        cursor = self.collection.find().skip(skip).limit(limit)
        if sort_campo:
            cursor = cursor.sort(sort_campo, sort_direcao)
        return list(cursor)

    def obter(self, codigo_uf: str):
        estado = self.collection.find_one({"_id": codigo_uf})
        if not estado:
            raise HTTPException(status_code=404, detail="Estado não encontrado.")
        return estado

    def criar(self, estado: EstadoCreate):
        estado_dict = estado.model_dump()
        estado_dict["_id"] = estado_dict["codigo_uf"]
        
        if self.collection.find_one({"_id": estado_dict["_id"]}):
            raise HTTPException(status_code=400, detail="Estado já cadastrado.")
            
        self.collection.insert_one(estado_dict)
        return estado_dict

    def atualizar(self, codigo_uf: str, estado: EstadoUpdate):
        dados_atualizados = {k: v for k, v in estado.model_dump().items() if v is not None}
        if not dados_atualizados:
            raise HTTPException(status_code=400, detail="Nenhum dado para atualizar.")
            
        resultado = self.collection.update_one({"_id": codigo_uf}, {"$set": dados_atualizados})
        if resultado.matched_count == 0:
            raise HTTPException(status_code=404, detail="Estado não encontrado.")
        return self.obter(codigo_uf)

    def deletar(self, codigo_uf: str):
        resultado = self.collection.delete_one({"_id": codigo_uf})
        if resultado.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Estado não encontrado.")
        return {"mensagem": "Estado deletado com sucesso."}