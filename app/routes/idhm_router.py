from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from app.core.database import get_database
from app.core.dependencias import ParametrosPaginacao
from app.core.validadores import sanitizar_regex, validar_codigo_municipio, validar_intervalo_anos
from app.models.idhm import IdhmCreate, IdhmResponse, idhmUpdate
from app.services.idhm_service import IdhmService

router = APIRouter(prefix="/idhm", tags=["IDHM"])


@router.get("/", response_model=list[IdhmResponse])
def listar_idhm(
    db=Depends(get_database),
    pag: ParametrosPaginacao = Depends(),
    municipio_id: Optional[str] = Query(None, description="Código IBGE do município (7 dígitos)."),
    ano: Optional[int] = Query(None, ge=1991, le=2100, description="Ano de referência."),
    ano_inicio: Optional[int] = Query(None, description="Ano inicial do filtro."),
    ano_fim: Optional[int] = Query(None, description="Ano final do filtro."),
    classificacao: Optional[str] = Query(None, description="Faixa de desenvolvimento (ex: Médio, Alto)."),
):
    codigo = validar_codigo_municipio(municipio_id) if municipio_id is not None else None
    ano_inicio, ano_fim = validar_intervalo_anos(ano_inicio, ano_fim)
    faixa = sanitizar_regex(classificacao) if classificacao is not None else None
    service = IdhmService(db)
    return service.listar(
        pag.skip,
        pag.limit,
        pag.sort_campo,
        pag.sort_direcao,
        codigo,
        ano,
        ano_inicio,
        ano_fim,
        faixa,
    )


@router.get("/ranking", response_model=list[IdhmResponse])
def ranking_idhm(
    db=Depends(get_database),
    ano: Optional[int] = Query(None, ge=1991, le=2100, description="Ano de referência."),
    limit: int = Query(10, ge=1, le=100, description="Quantidade de municípios no ranking."),
):
    service = IdhmService(db)
    return service.ranking(ano, limit)


@router.get("/{id_idhm}", response_model=IdhmResponse)
def detalhe_idhm(id_idhm: str, db=Depends(get_database)):
    service = IdhmService(db)
    return service.obter(id_idhm)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=IdhmResponse)
def criar_idhm(idhm: IdhmCreate, db=Depends(get_database)):
    service = IdhmService(db)
    return service.criar(idhm)


@router.put("/{id_idhm}", response_model=IdhmResponse)
def atualizar_idhm(id_idhm: str, idhm: idhmUpdate, db=Depends(get_database)):
    service = IdhmService(db)
    return service.atualizar(id_idhm, idhm)


@router.delete("/{id_idhm}")
def deletar_idhm(id_idhm: str, db=Depends(get_database)):
    service = IdhmService(db)
    return service.deletar(id_idhm)