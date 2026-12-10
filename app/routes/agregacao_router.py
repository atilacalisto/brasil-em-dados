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
    ano: Optional[int] = Query(None, description="Ano específico de referência."),
    ano_inicio: Optional[int] = Query(None, description="Ano inicial do filtro."),
    ano_fim: Optional[int] = Query(None, description="Ano final do filtro."),
    skip: int = Query(default=0, ge=0, description="Quantidade de registros a pular."),
    limit: int = Query(default=27, ge=1, le=100, description="Quantidade de estados."),
):
   

    service = AgregacaoService(db)
    return service.media_pib_por_estado(
        ano=ano,
        ano_inicio=ano_inicio,
        ano_fim=ano_fim,
        skip=skip,
        limit=limit,
    )

@router.get("/pib-top-municipios")
def grafico_pib_top_municipios(
    db=Depends(get_database),
    ano: int | None = Query(default=None, description="Ano de referência do PIB."),
    limite: int = Query(default=10, ge=1, le=50, description="Quantidade de municípios (1 a 50)."),
):
    buf, ano_ref = GraficoService(db).gerar_grafico_pib_top_municipios(ano=ano, limite=limite)
    if buf is None:
        raise HTTPException(status_code=404, detail="Nenhum dado de PIB encontrado para gerar o gráfico.")
    filename = f"pib_top_municipios_{ano_ref or 'recente'}.png"
    return StreamingResponse(
        buf,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.get("/pib-por-regiao")
def grafico_pib_por_regiao(
    db=Depends(get_database),
    ano: int | None = Query(default=None, description="Ano de referência do PIB."),
):
    buf, ano_ref = GraficoService(db).gerar_grafico_pib_por_regiao(ano=ano)
    if buf is None:
        raise HTTPException(status_code=404, detail="Nenhum dado de PIB encontrado para gerar o gráfico.")
    filename = f"pib_por_regiao_{ano_ref or 'recente'}.png"
    return StreamingResponse(
        buf,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )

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