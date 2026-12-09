from typing import Optional
from fastapi import APIRouter, Depends, Query, status, HTTPException
from app.core.database import get_database
from app.core.dependencias import ParametrosPaginacao
from app.core.validadores import validar_codigo_municipio, validar_intervalo_anos, validar_ano
from app.models.populacao import PopulacaoCreate, PopulacaoResponse, PopulacaoUpdate
from app.services.populacao_service import PopulacaoService

router = APIRouter(prefix="/populacao", tags=["População"])

@router.get("/", response_model=list[PopulacaoResponse])
def listar_populacao(
    db=Depends(get_database),
    pag: ParametrosPaginacao = Depends(),
    municipio_id: Optional[str] = Query(None, description="Código IBGE do município (7 dígitos)"),
    ano_inicio: Optional[int] = Query(None, description="Ano inicial do filtro ($gte)"),
    ano_fim: Optional[int] = Query(None, description="Ano final do filtro ($lte)"),
    pop_min: Optional[int] = Query(None, ge=0, description="População maior que ($gt)"),
    pop_max: Optional[int] = Query(None, ge=0, description="População menor que ($lt)"),
    ano_ignorado: Optional[int] = Query(None, description="Ano a ser excluído da busca ($ne)"),
    ano_ou_1: Optional[int] = Query(None, description="Busca ano 1 (usar com ano_ou_2 para $or)"),
    ano_ou_2: Optional[int] = Query(None, description="Busca ano 2 (usar com ano_ou_1 para $or)"),
):
    if municipio_id is not None:
        municipio_id = validar_codigo_municipio(municipio_id)
    
    ano_inicio, ano_fim = validar_intervalo_anos(ano_inicio, ano_fim)
    
    if (ano_ou_1 is not None and ano_ou_2 is None) or (ano_ou_1 is None and ano_ou_2 is not None):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ambos os parâmetros 'ano_ou_1' e 'ano_ou_2' devem ser fornecidos juntos para usar o filtro $or."
        )
    
    service = PopulacaoService(db)
    return service.listar(
        skip=pag.skip, limit=pag.limit, sort_campo=pag.sort_campo, sort_direcao=pag.sort_direcao,
        municipio_id=municipio_id, ano_inicio=ano_inicio, ano_fim=ano_fim,
        pop_min=pop_min, pop_max=pop_max, ano_ignorado=ano_ignorado, ano_ou_1=ano_ou_1, ano_ou_2=ano_ou_2
    )

@router.delete("/lote")
def deletar_populacao_por_ano(
    ano: int = Query(..., description="Ano dos registros a serem deletados em massa (delete_many)"),
    db = Depends(get_database)
):
    validar_ano(ano)
    service = PopulacaoService(db)
    return service.deletar_muitos(ano)

@router.patch("/lote")
def atualizar_populacao_em_massa(
    ano: int = Query(..., description="Ano dos registros a serem atualizados em massa (update_many)"),
    nova_fonte: str = Query(..., min_length=2, description="Nova fonte a ser aplicada (ex: 'IBGE - Censo 2022')"),
    db = Depends(get_database)
):
    validar_ano(ano)
    service = PopulacaoService(db)
    return service.atualizar_muitos(ano, nova_fonte)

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