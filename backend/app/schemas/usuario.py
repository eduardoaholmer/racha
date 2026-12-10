from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, EmailStr, Field


class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)


class UsuarioResponse(BaseModel):
    id: int
    nome: str
    email: EmailStr
    orcamento_dia_a_dia: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}


class MeResponse(UsuarioResponse):
    lar_id: int | None


class UsuarioUpdate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    orcamento_dia_a_dia: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
