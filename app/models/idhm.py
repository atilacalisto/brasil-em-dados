from typing import Optional
from pydantic import BaseModel, Field


class IdhmBase(BaseModel):
    municipio_id: str = Field(..., pattern=r"^\d{7}$", examples=["2311306"])
    ano: int = Field(..., ge=1991, le=2100, examples=[2010])
    idhm_geral: float = Field(..., ge=0, le=1, examples=[0.659])
    idhm_renda: Optional[float] = Field(None, ge=0, le=1, examples=[0.604])
    idhm_longevidade: Optional[float] = Field(None, ge=0, le=1, examples=[0.785])
    idhm_educacao: Optional[float] = Field(None, ge=0, le=1, examples=[0.603])
    fonte: str = "Atlas do Desenvolvimento Humano / IBGE Cidades@"
    classificacao: Optional[str] = Field(None, examples=["Médio"])
    metodologia: Optional[str] = Field(
        None, examples=["Média geométrica das dimensões renda, longevidade e educação"]
    )


class IdhmCreate(IdhmBase):
    pass



class idhmUpdate(BaseModel):
    idhm_geral: Optional[float] = Field(None, ge=0, le=1)
    idhm_renda: Optional[float] = Field(None, ge=0, le=1)
    idhm_longevidade: Optional[float] = Field(None, ge=0, le=1)
    idhm_educacao: Optional[float] = Field(None, ge=0, le=1)
    fonte: Optional[str] = None
    classificacao: Optional[str] = None
    metodologia: Optional[str] = None



class IdhmResponse(IdhmBase):
    id: str = Field(..., alias="_id")

    model_config = {"populate_by_name": True}