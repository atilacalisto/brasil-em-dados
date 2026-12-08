from typing import Optional

from pydantic import BaseModel, Field


class MunicipioBase(BaseModel):
    nome: str = Field(..., min_length=1, examples=["Quixadá"])
    uf_id: str = Field(..., pattern=r"^\d{2}$", examples=["23"])
    mesorregiao: Optional[str] = None
    microrregiao: Optional[str] = None
    regiao_imediata: Optional[str] = None
    regiao_intermediaria: Optional[str] = None
    area_km2: Optional[float] = Field(None, ge=0)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)


class MunicipioCreate(MunicipioBase):
    codigo_ibge: str = Field(..., pattern=r"^\d{7}$", examples=["2311306"])


class MunicipioUpdate(BaseModel):
    nome: Optional[str] = Field(None, min_length=1)
    uf_id: Optional[str] = Field(None, pattern=r"^\d{2}$")
    mesorregiao: Optional[str] = None
    microrregiao: Optional[str] = None
    regiao_imediata: Optional[str] = None
    regiao_intermediaria: Optional[str] = None
    area_km2: Optional[float] = Field(None, ge=0)
    latitude: Optional[float] = Field(None, ge=-90, le=90)
    longitude: Optional[float] = Field(None, ge=-180, le=180)


class MunicipioResponse(MunicipioBase):
    codigo_ibge: str
    populacao: Optional[int] = None