from typing import Optional 
from pydantic import BaseModel, Field




class PibBase(BaseModel):
    municipio_id: str = Field(..., pattern=r"^\d{7}$", examples=["2311306"])
    ano: int = Field(..., ge=1900, le=2100, examples=[2023])
    pib_total: float = Field(..., ge=0, examples=[1424438.0])
    pib_per_capita: Optional[float] = Field(None, ge=0, examples=[15970.82])
    va_agropecuaria: Optional[float] = Field(None, examples=[112340.5])
    va_industria: Optional[float] = Field(None, examples=[185420.0])
    va_servicos: Optional[float] = Field(None, examples=[680120.3])
    va_administracao_publica: Optional[float] = Field(None, examples=[340557.2])
    impostos: Optional[float] = Field(None, examples=[106000.0])


class PibCreate(PibBase): 
    pass



class PibUpdate(BaseModel):
    pib_total: Optional[float] = Field(None, ge=0)
    pib_per_capita: Optional[float] = Field(None, ge=0)
    va_agropecuaria: Optional[float] = None
    va_industria: Optional[float] = None
    va_servicos:  Optional[float] = None
    va_administracao_publica: Optional[float] = None
    impostos: Optional[float] = None



class PibResponse(PibBase): 
    id: str = Field(..., alias = "_id")
    model_config={"populate_by_name": True}