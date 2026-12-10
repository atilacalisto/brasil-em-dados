from fastapi import HTTPException
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError
from app.core.validadores import sanitizar_regex, validar_codigo_municipio
from app.models.municipio import MunicipioCreate, MunicipioUpdate


def filtro_regex(texto: str) -> dict:
    return {"$regex": sanitizar_regex(texto), "$options": "i"}


def ids_por_regiao(db: Database, regiao: str) -> list[str]:
    estados = db.estados.find({"regiao": filtro_regex(regiao)}, {"_id": 1, "codigo_uf": 1})
    codigos = []
    for est in estados:
        cod = est.get("codigo_uf") or est.get("_id")
        if cod:
            codigos.append(str(cod))
    return codigos


def mapa_populacao(db: Database, ids_municipios: list[str] | None = None) -> dict[str, int]:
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

    def validar_uf_existente(self, uf_id: str | None) -> str:
        if not uf_id or not self.estados.find_one({"_id": uf_id.strip()}):
            raise HTTPException(status_code=400, detail="Estado (uf_id) não encontrado.")
        return uf_id.strip()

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
            codigos_uf = ids_por_regiao(self.db, regiao)
            if "uf_id" in filtro:
                filtro["uf_id"] = filtro["uf_id"] if filtro["uf_id"] in codigos_uf else "__nenhum__"
            else:
                filtro["uf_id"] = {"$in": codigos_uf}

        if mesorregiao:
            filtro["mesorregiao"] = filtro_regex(mesorregiao)

        mapa_pop = None
        if pop_min is not None or pop_max is not None:
            if pop_min is not None and pop_max is not None and pop_min > pop_max:
                raise HTTPException(status_code=400, detail="pop_min não pode ser maior que pop_max.")

            mapa_pop = mapa_populacao(self.db)
            ids_filtrados = [
                mun_id
                for mun_id, pop in mapa_pop.items()
                if (pop_min is None or pop >= pop_min) and (pop_max is None or pop <= pop_max)
            ]
            filtro["_id"] = {"$in": ids_filtrados}

        if nome:
            filtro["nome"] = filtro_regex(nome)

        cursor = self.collection.find(filtro).skip(skip).limit(limit)
        if sort_campo and sort_campo != "populacao":
            cursor = cursor.sort(sort_campo, sort_direcao)

        municipios = list(cursor)

        if mapa_pop is None:
            ids_pagina = [m.get("codigo_ibge") or m.get("_id") for m in municipios]
            mapa_pop = mapa_populacao(self.db, ids_pagina)

        for m in municipios:
            cod = m.get("codigo_ibge") or m.get("_id")
            m["populacao"] = mapa_pop.get(cod)

        if sort_campo == "populacao":
            municipios.sort(
                key=lambda m: (m["populacao"] is None, m["populacao"] or 0),
                reverse=(sort_direcao == -1),
            )

        return municipios

    def obter(self, codigo_ibge: str):
        codigo = validar_codigo_municipio(codigo_ibge)
        municipio = self.collection.find_one({"_id": codigo})
        if not municipio:
            raise HTTPException(status_code=404, detail="Município não encontrado.")
        return municipio

    def criar(self, municipio: MunicipioCreate):
        dados = municipio.model_dump()
        codigo = validar_codigo_municipio(str(dados.get("codigo_ibge", "")))
        uf_id = self.validar_uf_existente(dados.get("uf_id") or dados.get("codigo_uf"))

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

        return self.obter(codigo)

    def atualizar(self, codigo_ibge: str, municipio: MunicipioUpdate):
        codigo = validar_codigo_municipio(codigo_ibge)
        dados_atualizados = {
            k: v for k, v in municipio.model_dump().items() if v is not None
        }
        if not dados_atualizados:
            raise HTTPException(status_code=400, detail="Nenhum campo para atualizar.")

        if "uf_id" in dados_atualizados:
            dados_atualizados["uf_id"] = self.validar_uf_existente(dados_atualizados["uf_id"])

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
