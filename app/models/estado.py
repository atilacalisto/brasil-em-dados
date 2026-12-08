from typing import Optional

from pydantic import BaseModel, Field


class EstadoBase(BaseModel):
    codigo_uf: str = Field(..., pattern=r"^\d{2}$", examples=["23"])
    nome: str = Field(..., min_length=1, examples=["Ceará"])
    sigla: str = Field(..., min_length=2, max_length=2, examples=["CE"])
    regiao: str = Field(..., min_length=1, examples=["Nordeste"])
    populacao_total: Optional[int] = Field(None, ge=0)
    pib_total: Optional[float] = Field(None, ge=0)
    area_km2: Optional[float] = Field(None, ge=0)
    numero_municipios: Optional[int] = Field(None, ge=0)
    idhm_medio: Optional[float] = Field(None, ge=0, le=1)


class EstadoCreate(EstadoBase):
    pass


class EstadoUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=1)
    sigla: Optional[str] = Field(None, min_length=2, max_length=2)
    regiao: Optional[str] = Field(None, min_length=1)
    populacao_total: Optional[int] = Field(None, ge=0)
    pib_total: Optional[float] = Field(None, ge=0)
    area_km2: Optional[float] = Field(None, ge=0)
    numero_municipios: Optional[int] = Field(None, ge=0)
    idhm_medio: Optional[float] = Field(None, ge=0, le=1)


class EstadoResponse(EstadoBase):
    id: str = Field(..., alias="_id")
    model_config = {"populate_by_name": True}