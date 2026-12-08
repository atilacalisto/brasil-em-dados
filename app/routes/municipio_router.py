from fastapi import APIRouter, Depends, Query, status
from pymongo.database import Database

from app.core.database import get_database
from app.core.dependencias import ParametrosPaginacao
from app.models.municipio import MunicipioCreate, MunicipioResponse, MunicipioUpdate
from app.services.municipio_service import MunicipioService

router = APIRouter(prefix="/municipios", tags=["Municípios"])


@router.get("/", response_model=list[MunicipioResponse])
def listar_municipios(
    uf_id: str | None = Query(default=None, description="Código da UF (ex.: '23')"),
    regiao: str | None = Query(default=None, description="Nome da região (ex.: 'Nordeste')"),
    mesorregiao: str | None = Query(default=None, description="Nome da mesorregião"),
    pop_min: int | None = Query(default=None, ge=0, description="População mínima"),
    pop_max: int | None = Query(default=None, ge=0, description="População máxima"),
    nome: str | None = Query(default=None, description="Nome ou parte do nome do município"),
    paginacao: ParametrosPaginacao = Depends(),
    db: Database = Depends(get_database),
):
    service = MunicipioService(db)
    return service.listar(
        skip=paginacao.skip,
        limit=paginacao.limit,
        sort_campo=paginacao.sort_campo,
        sort_direcao=paginacao.sort_direcao,
        uf_id=uf_id,
        regiao=regiao,
        mesorregiao=mesorregiao,
        pop_min=pop_min,
        pop_max=pop_max,
        nome=nome,
    )


@router.get("/{codigo_ibge}", response_model=MunicipioResponse)
def obter_municipio(codigo_ibge: str,db: Database = Depends(get_database)):
    service = MunicipioService(db)
    return service.obter(codigo_ibge)


@router.post("/", response_model=MunicipioResponse, status_code=status.HTTP_201_CREATED)
def criar_municipio(municipio: MunicipioCreate,db: Database = Depends(get_database)):
    service = MunicipioService(db)
    return service.criar(municipio)


@router.put("/{codigo_ibge}", response_model=MunicipioResponse)
def atualizar_municipio(codigo_ibge: str,municipio: MunicipioUpdate,db: Database = Depends(get_database)):
    service = MunicipioService(db)
    return service.atualizar(codigo_ibge, municipio)


@router.delete("/{codigo_ibge}")
def deletar_municipio(codigo_ibge: str,db: Database = Depends(get_database)):
    service = MunicipioService(db)
    return service.deletar(codigo_ibge)