from pymongo.database import Database
from fastapi import HTTPException
from app.models.populacao import PopulacaoCreate, PopulacaoUpdate

class PopulacaoService:
    def __init__(self, db: Database):
        self.collection = db.populacao

    def listar(self, skip: int, limit: int, sort_campo: str, sort_direcao: int, ano_inicio: int = None, ano_fim: int = None):
        filtro = {}
        if ano_inicio is not None or ano_fim is not None:
            filtro["ano"] = {}
            if ano_inicio is not None:
                filtro["ano"]["$gte"] = ano_inicio
            if ano_fim is not None:
                filtro["ano"]["$lte"] = ano_fim

        cursor = self.collection.find(filtro).skip(skip).limit(limit)
        if sort_campo:
            cursor = cursor.sort(sort_campo, sort_direcao)
        return list(cursor)

    def obter(self, id_populacao: str):
        from bson import ObjectId
        if not ObjectId.is_valid(id_populacao):
            raise HTTPException(status_code=400, detail="ID inválido.")
            
        pop = self.collection.find_one({"_id": ObjectId(id_populacao)})
        if not pop:
            raise HTTPException(status_code=404, detail="Registro de população não encontrado.")
        return pop

    def criar(self, populacao: PopulacaoCreate):
        pop_dict = populacao.model_dump()
        resultado = self.collection.insert_one(pop_dict)
        pop_dict["_id"] = str(resultado.inserted_id)
        return pop_dict

    def atualizar(self, id_populacao: str, populacao: PopulacaoUpdate):
        from bson import ObjectId
        if not ObjectId.is_valid(id_populacao):
            raise HTTPException(status_code=400, detail="ID inválido.")
            
        dados_atualizados = {k: v for k, v in populacao.model_dump().items() if v is not None}
        resultado = self.collection.update_one(
            {"_id": ObjectId(id_populacao)}, {"$set": dados_atualizados}
        )
        if resultado.matched_count == 0:
            raise HTTPException(status_code=404, detail="Registro não encontrado.")
        return self.obter(id_populacao)

    def deletar(self, id_populacao: str):
        from bson import ObjectId
        if not ObjectId.is_valid(id_populacao):
            raise HTTPException(status_code=400, detail="ID inválido.")
            
        resultado = self.collection.delete_one({"_id": ObjectId(id_populacao)})
        if resultado.deleted_count == 0:
            raise HTTPException(status_code=404, detail="Registro não encontrado.")
        return {"mensagem": "Registro deletado com sucesso."}