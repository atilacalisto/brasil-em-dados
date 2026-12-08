import re
from fastapi import HTTPException
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError
from app.core.validadores import sanitizar_regex, validar_codigo_municipio
from app.models.municipio import MunicipioCreate, MunicipioUpdate


def _ids_por_regiao(db: Database, regiao: str) -> list[str]:
    padrao = sanitizar_regex(regiao)
    estados = db.estados.find({"regiao": {"$regex": padrao, "$options": "i"}}, {"_id": 1, "codigo_uf": 1})
    codigos = []
    for est in estados:
        cod = est.get("codigo_uf") or est.get("_id")
        if cod:
            codigos.append(str(cod))
    return codigos


def _mapa_populacao(db: Database, ids_municipios: list[str] | None = None) -> dict[str, int]:
    filtro = {}
    if ids_municipios is not None:
        if not ids_municipios:
            return {}
        filtro["municipio_id"] = {"$in": ids_municipios}

    docs = db.populacao.find(
        filtro,
        {"municipio_id": 1, "populacao_estimada": 1, "populacao_censo": 1, "ano": 1},
    ).sort("ano", -1)

    mapa = {}
    for doc in docs:
        mun_id = doc.get("municipio_id")
        if mun_id and mun_id not in mapa:
            valor = doc.get("populacao_estimada")
            if valor is None:
                valor = doc.get("populacao_censo")
            if valor is not None:
                mapa[mun_id] = valor
    return mapa


class MunicipioService:
    def __init__(self, db: Database):
        self.collection = db.municipios
        self.estados = db.estados
        self.db = db

    def listar(
        self,
        skip: int = 0,
        limit: int = 100,
        sort_campo: str | None = None,
        sort_direcao: int = 1,
        uf_id: str | None = None,
        regiao: str | None = None,
        mesorregiao: str | None = None,
        pop_min: int | None = None,
        pop_max: int | None = None,
        nome: str | None = None,
    ):
        filtro = {}
        if uf_id:
            filtro["uf_id"] = uf_id.strip()

        if regiao:
            codigos_uf = _ids_por_regiao(self.db, regiao)
            if "uf_id" in filtro:
                filtro["uf_id"] = filtro["uf_id"] if filtro["uf_id"] in codigos_uf else "__nenhum__"
            else:
                filtro["uf_id"] = {"$in": codigos_uf}

        if mesorregiao:
            filtro["mesorregiao"] = {"$regex": sanitizar_regex(mesorregiao), "$options": "i"}

        mapa_pop = None
        if pop_min is not None or pop_max is not None:
            if pop_min is not None and pop_max is not None and pop_min > pop_max:
                raise HTTPException(status_code=400, detail="pop_min não pode ser maior que pop_max.")

            mapa_pop = _mapa_populacao(self.db)
            ids_filtrados = [
                mun_id
                for mun_id, pop in mapa_pop.items()
                if (pop_min is None or pop >= pop_min) and (pop_max is None or pop <= pop_max)
            ]
            filtro["_id"] = {"$in": ids_filtrados}

        if nome:
            filtro["nome"] = {"$regex": re.escape(nome.strip()), "$options": "i"}

        cursor = self.collection.find(filtro).skip(skip).limit(limit)
        if sort_campo and sort_campo != "populacao":
            cursor = cursor.sort(sort_campo, sort_direcao)

        municipios = list(cursor)

        if mapa_pop is None:
            ids_pagina = [m.get("codigo_ibge") or m.get("_id") for m in municipios]
            mapa_pop = _mapa_populacao(self.db, ids_pagina)

        for m in municipios:
            cod = m.get("codigo_ibge") or m.get("_id")
            m["populacao"] = mapa_pop.get(cod)

        if sort_campo == "populacao":
            municipios.sort(
                key=lambda m: (m["populacao"] is None, m["populacao"] or 0),
                reverse=(sort_direcao == -1),
            )

        return municipios