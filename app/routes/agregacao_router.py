from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from app.core.database import get_database
from app.core.validadores import validar_codigo_municipio
from app.services.agregacao_service import AgregacaoService
from app.services.grafico_service import GraficoService
from typing import Optional
from pymongo.database import Database
from app.core.dependencias import ParametrosPaginacao


router = APIRouter(prefix="/agregacoes", tags=["Agregações"])

@router.get("/top-municipios-populosos")
def get_top_municipios(
    limite: int = Query(10, ge=1, le=50, description="Quantidade de municípios a retornar"),
    db = Depends(get_database)
):
    service = AgregacaoService(db)
    return service.top_municipios_populosos(limite)

@router.get("/serie-historica/{codigo_ibge}")
def get_serie_historica(
    codigo_ibge: str,
    db = Depends(get_database)
):
    codigo_ibge = validar_codigo_municipio(codigo_ibge)
    service = AgregacaoService(db)
    resultado = service.serie_historica(codigo_ibge)
    
    if not resultado:
        raise HTTPException(status_code=404, detail="Município não encontrado.")
        
    return resultado

@router.get("/grafico-populacao/{codigo_ibge}", response_class=StreamingResponse)
def gerar_grafico(codigo_ibge: str, db = Depends(get_database)):
    codigo_ibge = validar_codigo_municipio(codigo_ibge)
    service = GraficoService(db)
    imagem, nome = service.gerar_grafico_populacao(codigo_ibge)
    
    if not imagem:
        raise HTTPException(status_code=404, detail="Sem dados populacionais para este município.")
    
    return StreamingResponse(imagem, media_type="image/png")

@router.get("/media-pib-por-estado")
def media_pib_por_estado(
    db: Database = Depends(get_database),
    pag: ParametrosPaginacao = Depends(),
    ano: Optional[int] = Query(None, description="Ano específico de referência."),
    ano_inicio: Optional[int] = Query(None, description="Ano inicial do filtro."),
    ano_fim: Optional[int] = Query(None, description="Ano final do filtro."),
):
    service = AgregacaoService(db)
    return service.media_pib_por_estado(
        ano=ano,
        ano_inicio=ano_inicio,
        ano_fim=ano_fim,
        skip=pag.skip,
        limit=pag.limit,
    )

@router.get("/pib-top-municipios")
def grafico_pib_top_municipios(
    ano: int | None = Query(default=None),
    limite: int = Query(default=10, ge=1, le=50),
):
    db = get_database()
    match_stage = {}
    if ano is not None:
        match_stage["ano"] = ano
    else:
        ultimo = db.pib.find_one(sort=[("ano", -1)])
        if ultimo:
            match_stage["ano"] = ultimo["ano"]

    pipeline = [
        {"$match": match_stage},
        {"$sort": {"pib_total": -1}},
        {"$limit": limite},
        {
            "$lookup": {
                "from": "municipios",
                "localField": "municipio_id",
                "foreignField": "_id",
                "as": "municipio",
            }
        },
        {"$unwind": {"path": "$municipio", "preserveNullAndEmptyArrays": True}},
        {
            "$lookup": {
                "from": "estados",
                "localField": "municipio.uf_id",
                "foreignField": "_id",
                "as": "estado",
            }
        },
        {"$unwind": {"path": "$estado", "preserveNullAndEmptyArrays": True}},
        {
            "$project": {
                "_id": 0,
                "municipio_id": 1,
                "nome": "$municipio.nome",
                "uf": "$estado.sigla",
                "ano": 1,
                "pib_total": 1,
                "pib_per_capita": 1,
            }
        },
    ]

    dados = list(db.pib.aggregate(pipeline))
    return {
        "ano": match_stage.get("ano"),
        "labels": [f"{d.get('nome', d['municipio_id'])} ({d.get('uf', '')})" for d in dados],
        "valores_pib_total": [d["pib_total"] for d in dados],
        "valores_pib_per_capita": [d.get("pib_per_capita") for d in dados],
        "itens": dados,
    }


@router.get("/pib-por-regiao")
def grafico_pib_por_regiao(ano: int | None = Query(default=None)):
    db = get_database()
    match_stage = {}
    if ano is not None:
        match_stage["ano"] = ano
    else:
        ultimo = db.pib.find_one(sort=[("ano", -1)])
        if ultimo:
            match_stage["ano"] = ultimo["ano"]

    pipeline = [
        {"$match": match_stage},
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
                "foreignField": "_id",
                "as": "estado",
            }
        },
        {"$unwind": "$estado"},
        {
            "$group": {
                "_id": "$estado.regiao",
                "pib_total_regiao": {"$sum": "$pib_total"},
                "quantidade_municipios": {"$sum": 1},
            }
        },
        {"$sort": {"pib_total_regiao": -1}},
        {
            "$project": {
                "_id": 0,
                "regiao": "$_id",
                "pib_total_regiao": 1,
                "quantidade_municipios": 1,
            }
        },
    ]

    dados = list(db.pib.aggregate(pipeline))
    return {
        "ano": match_stage.get("ano"),
        "labels": [d["regiao"] for d in dados],
        "valores": [round(d["pib_total_regiao"], 2) for d in dados],
        "itens": dados,
    }

@router.get("/municipio-completo/{codigo_ibge}")
def get_municipio_completo(
    codigo_ibge: str,
    db = Depends(get_database)
):
    codigo_ibge = validar_codigo_municipio(codigo_ibge)
    service = AgregacaoService(db)
    resultado = service.municipio_completo(codigo_ibge)
    
    if not resultado:
        raise HTTPException(status_code=404, detail="Município não encontrado.")
        
    return resultado