from fastapi import APIRouter, Depends, Query, status
from pymongo.database import Database

from app.core.database import get_database
from app.core.dependencias import ParametrosPaginacao
from app.models.municipio import MunicipioCreate, MunicipioResponse, MunicipioUpdate
from app.services.municipio_service import MunicipioService

router = APIRouter(prefix="/municipios", tags=["Municípios"])

@router.get("/{codigo_ibge}", response_model=MunicipioResponse)
def obter_municipio(codigo_ibge: str,db: Database = Depends(get_database)):
    service = MunicipioService(db)
    return service.obter(codigo_ibge)


@router.post("/", response_model=MunicipioResponse, status_code=status.HTTP_201_CREATED)
def criar_municipio(municipio: MunicipioCreate,db: Database = Depends(get_database)):
    service = MunicipioService(db)
    return service.criar(municipio)