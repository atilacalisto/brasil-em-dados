from datetime import date
from typing import Optional
from pydantic import BaseModel, Field


class PopulacaoBase(BaseModel):
    municipio_id: str = Field(..., pattern=r"^\d{7}$", examples=["2311306"])
    ano: int = Field(..., ge=1900, le=2100, examples=[2026])
    populacao_estimada: Optional[int] = Field(None, ge=0)
    populacao_censo: Optional[int] = Field(None, ge=0)
    fonte: str = "IBGE — Estimativas"
    data_referencia: Optional[date] = None
    taxa_crescimento: Optional[float] = None


class PopulacaoCreate(PopulacaoBase):
    pass

class PopulacaoUpdate(BaseModel):
    populacao_estimada: Optional[int] = Field(None, ge=0)
    populacao_censo: Optional[int] = Field(None, ge=0)
    fonte: Optional[str] = None
    data_referencia: Optional[date] = None
    taxa_crescimento: Optional[float] = None


class PopulacaoResponse(PopulacaoBase):
    id: str = Field(..., alias="_id")
    model_config = {"populate_by_name": True}