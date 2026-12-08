from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from app.core.database import get_database
from app.core.dependencias import ParametrosPaginacao
from app.core.validadores import validar_codigo_municipio, validar_intervalo_anos
from app.models.pib import PibCreate, PibResponse, PibUpdate
from app.services.pib_service import PibService

router = APIRouter(prefix="/pib", tags=["PIB"])


@router.get("/", response_model=list[PibResponse])
def listar_pib(
    db=Depends(get_database),
    pag: ParametrosPaginacao = Depends(),
    municipio_id: Optional[str] = Query(None, description="Código IBGE do município (7 dígitos)."),
    ano_inicio: Optional[int] = Query(None, description="Ano inicial do filtro."),
    ano_fim: Optional[int] = Query(None, description="Ano final do filtro."),
):
    codigo = validar_codigo_municipio(municipio_id) if municipio_id is not None else None
    ano_inicio, ano_fim = validar_intervalo_anos(ano_inicio, ano_fim)
    service = PibService(db)
    return service.listar(
        pag.skip,
        pag.limit,
        pag.sort_campo,
        pag.sort_direcao,
        codigo,
        ano_inicio,
        ano_fim,
    )


@router.get("/{id_pib}", response_model=PibResponse)
def detalhe_pib(id_pib: str, db=Depends(get_database)):
    service = PibService(db)
    return service.obter(id_pib)


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=PibResponse)
def criar_pib(pib: PibCreate, db=Depends(get_database)):
    service = PibService(db)
    return service.criar(pib)


@router.put("/{id_pib}", response_model=PibResponse)
def atualizar_pib(id_pib: str, pib: PibUpdate, db=Depends(get_database)):
    service = PibService(db)
    return service.atualizar(id_pib, pib)


@router.delete("/{id_pib}")
def deletar_pib(id_pib: str, db=Depends(get_database)):
    service = PibService(db)
    return service.deletar(id_pib)
