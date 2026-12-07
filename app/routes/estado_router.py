from fastapi import APIRouter, Depends, status
from app.core.database import get_database
from app.core.dependencias import ParametrosPaginacao
from app.core.validadores import validar_codigo_uf
from app.models.estado import EstadoCreate, EstadoUpdate, EstadoResponse
from app.services.estado_service import EstadoService

router = APIRouter(prefix="/estados", tags=["Estados"])

@router.get("/", response_model=list[EstadoResponse])
def listar_estados(
    db = Depends(get_database), 
    pag: ParametrosPaginacao = Depends()
):
    service = EstadoService(db)
    return service.listar(pag.skip, pag.limit, pag.sort_campo, pag.sort_direcao)

@router.get("/{codigo_uf}", response_model=EstadoResponse)
def detalhe_estado(codigo_uf: str, db = Depends(get_database)):
    codigo_uf = validar_codigo_uf(codigo_uf)
    service = EstadoService(db)
    return service.obter(codigo_uf)

@router.post("/", status_code=status.HTTP_201_CREATED, response_model=EstadoResponse)
def criar_estado(estado: EstadoCreate, db = Depends(get_database)):
    service = EstadoService(db)
    return service.criar(estado)

@router.put("/{codigo_uf}", response_model=EstadoResponse)
def atualizar_estado(codigo_uf: str, estado: EstadoUpdate, db = Depends(get_database)):
    codigo_uf = validar_codigo_uf(codigo_uf)
    service = EstadoService(db)
    return service.atualizar(codigo_uf, estado)

@router.delete("/{codigo_uf}")
def deletar_estado(codigo_uf: str, db = Depends(get_database)):
    codigo_uf = validar_codigo_uf(codigo_uf)
    service = EstadoService(db)
    return service.deletar(codigo_uf)