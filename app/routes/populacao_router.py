from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from app.core.database import get_database
from app.core.dependencias import ParametrosPaginacao
from app.core.validadores import validar_codigo_municipio, validar_intervalo_anos
from app.models.populacao import PopulacaoCreate, PopulacaoResponse, PopulacaoUpdate
from app.services.populacao_service import PopulacaoService

router = APIRouter(prefix="/populacao", tags=["População"])


@router.get("/", response_model=list[PopulacaoResponse])
def listar_populacao(
    db=Depends(get_database),
    pag: ParametrosPaginacao = Depends(),
    municipio_id: Optional[str] = Query(None, description="Código IBGE do município (7 dígitos)"),
    ano_inicio: Optional[int] = Query(None, description="Ano inicial do filtro"),
    ano_fim: Optional[int] = Query(None, description="Ano final do filtro"),
):
    if municipio_id is not None:
        municipio_id = validar_codigo_municipio(municipio_id)
    ano_inicio, ano_fim = validar_intervalo_anos(ano_inicio, ano_fim)
    service = PopulacaoService(db)
    return service.listar(
        pag.skip, pag.limit, pag.sort_campo, pag.sort_direcao, municipio_id, ano_inicio, ano_fim
    )
@router.get("/{id_populacao}", response_model=PopulacaoResponse)
def detalhe_populacao(id_populacao: str, db = Depends(get_database)):
    service = PopulacaoService(db)
    return service.obter(id_populacao)

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=PopulacaoResponse)
def criar_populacao(populacao: PopulacaoCreate, db = Depends(get_database)):
    service = PopulacaoService(db)
    return service.criar(populacao)

@router.put("/{id_populacao}", response_model=PopulacaoResponse)
def atualizar_populacao(id_populacao: str, populacao: PopulacaoUpdate, db = Depends(get_database)):
    service = PopulacaoService(db)
    return service.atualizar(id_populacao, populacao)

@router.delete("/{id_populacao}")
def deletar_populacao(id_populacao: str, db = Depends(get_database)):
    service = PopulacaoService(db)
    return service.deletar(id_populacao)