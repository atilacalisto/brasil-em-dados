from pymongo.database import Database

class AgregacaoService:
    def __init__(self, db: Database):
        self.db = db

    def top_municipios_populosos(self, limite: int = 10):
        pipeline = [
            {"$sort": {"populacao_estimada": -1}},
            {"$limit": limite},
            {
                "$lookup": {
                    "from": "municipios",
                    "localField": "municipio_id",
                    "foreignField": "_id",
                    "as": "dados_municipio"
                }
            },
            {"$unwind": "$dados_municipio"},
            {
                "$project": {
                    "_id": 0,
                    "municipio_id": 1,
                    "nome": "$dados_municipio.nome",
                    "uf": "$dados_municipio.uf_id",
                    "populacao": "$populacao_estimada",
                    "ano": 1
                }
            }
        ]
        return list(self.db.populacao.aggregate(pipeline))

    def serie_historica(self, codigo_ibge: str):
        pipeline = [
            {"$match": {"_id": codigo_ibge}},
            {
                "$lookup": {
                    "from": "populacao",
                    "localField": "_id",
                    "foreignField": "municipio_id",
                    "as": "historico_populacao"
                }
            },
            {
                "$lookup": {
                    "from": "pib",
                    "localField": "_id",
                    "foreignField": "municipio_id",
                    "as": "historico_pib"
                }
            },
            {
                "$project": {
                    "_id": 1, "nome": 1, "uf_id": 1,
                    "historico_populacao.populacao_estimada": 1,
                    "historico_populacao.ano": 1,
                    "historico_pib.pib_total": 1,
                    "historico_pib.pib_per_capita": 1,
                    "historico_pib.ano": 1
                }
            }
        ]
        resultado = list(self.db.municipios.aggregate(pipeline))
        return resultado[0] if resultado else None