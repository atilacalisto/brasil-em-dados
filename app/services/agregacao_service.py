from pymongo.database import Database
from fastapi import HTTPException
from app.core.validadores import validar_ano, validar_codigo_municipio, validar_intervalo_anos
from bson import ObjectId
from app.core.utils import serializar_documento

class AgregacaoService:
    def __init__(self, db: Database):
        self.db = db
        self.pib = db.pib

    def top_municipios_populosos(self, limite: int = 10):
        pipeline = [
            {"$sort": {"ano": -1}},
            {
                "$group": {
                    "_id": "$municipio_id",
                    "doc_mais_recente": {"$first": "$$ROOT"}
                }
            },
            {"$replaceRoot": {"newRoot": "$doc_mais_recente"}},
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

    def media_pib_por_estado(
        self,
        ano: int | None = None,
        ano_inicio: int | None = None,
        ano_fim: int | None = None,
        skip: int = 0,
        limit: int = 27,
    ) -> list[dict]:
        match = {}
        if ano is not None:
            match["ano"] = validar_ano(ano)
        else:
            validar_intervalo_anos(ano_inicio, ano_fim)
            faixa = {}
            if ano_inicio is not None:
                faixa["$gte"] = ano_inicio
            if ano_fim is not None:
                faixa["$lte"] = ano_fim
            if faixa:
                match["ano"] = faixa

        pipeline = []
        if match:
            pipeline.append({"$match": match})

        pipeline.extend([
            {
                "$lookup": {
                    "from": "municipios",
                    "localField": "municipio_id",
                    "foreignField": "_id",
                    "as": "municipio",
                }
            },
            {"$unwind": "$municipio"},
            {
                "$lookup": {
                    "from": "estados",
                    "localField": "municipio.uf_id",
                    "foreignField": "codigo_uf",
                    "as": "estado",
                }
            },
            {"$unwind": "$estado"},
            {
                "$group": {
                    "_id": "$estado.codigo_uf",
                    "codigo_uf": {"$first": "$estado.codigo_uf"},
                    "estado": {"$first": "$estado.nome"},
                    "sigla": {"$first": "$estado.sigla"},
                    "regiao": {"$first": "$estado.regiao"},
                    "media_pib": {"$avg": "$pib_total"},
                    "total_pib": {"$sum": "$pib_total"},
                    "quantidade_registros": {"$sum": 1},
                }
            },
            {
                "$project": {
                    "_id": 0,
                    "codigo_uf": 1,
                    "estado": 1,
                    "sigla": 1,
                    "regiao": 1,
                    "media_pib": {"$round": ["$media_pib", 2]},
                    "total_pib": {"$round": ["$total_pib", 2]},
                    "quantidade_registros": 1,
                }
            },
            {"$sort": {"media_pib": -1}},
            {"$skip": skip},
            {"$limit": limit},
        ])

        return list(self.pib.aggregate(pipeline))

    def municipio_completo(self, codigo_ibge: str) -> dict | None:
        codigo = validar_codigo_municipio(codigo_ibge)
        pipeline = [
            {"$match": {"_id": codigo}},
            {
                "$lookup": {
                    "from": "estados",
                    "localField": "uf_id",
                    "foreignField": "codigo_uf",
                    "as": "estado",
                }
            },
            {
                "$lookup": {
                    "from": "populacao",
                    "localField": "_id",
                    "foreignField": "municipio_id",
                    "as": "populacao",
                }
            },
            {
                "$lookup": {
                    "from": "pib",
                    "localField": "_id",
                    "foreignField": "municipio_id",
                    "as": "pib",
                }
            },
            {
                "$lookup": {
                    "from": "idhm",
                    "localField": "_id",
                    "foreignField": "municipio_id",
                    "as": "idhm",
                }
            },
            {
                "$project": {
                    "_id": 1,
                    "codigo_ibge": 1,
                    "nome": 1,
                    "uf_id": 1,
                    "mesorregiao": 1,
                    "microrregiao": 1,
                    "regiao_imediata": 1,
                    "regiao_intermediaria": 1,
                    "area_km2": 1,
                    "latitude": 1,
                    "longitude": 1,
                    "estado": {"$arrayElemAt": ["$estado", 0]},
                    "populacao": 1,
                    "pib": 1,
                    "idhm": 1,
                }
            },
        ]
        resultado = list(self.db.municipios.aggregate(pipeline))
        return serializar_documento(resultado[0]) if resultado else None