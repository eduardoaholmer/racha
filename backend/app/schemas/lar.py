from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.models.enums import RegraDivisao


class MembroResponse(BaseModel):
    usuario_id: int
    nome: str
    cor: str
    eu: bool


class LarResponse(BaseModel):
    id: int
    nome: str
    regra_divisao: RegraDivisao
    meta_reserva: Decimal | None
    membros: list[MembroResponse]


class LarUpdate(BaseModel):
    nome: str = Field(min_length=2, max_length=80)
    regra_divisao: RegraDivisao
    meta_reserva: Decimal | None = Field(None, ge=0, max_digits=12, decimal_places=2)


class MembroUpdate(BaseModel):
    cor: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")


class ConviteResponse(BaseModel):
    codigo: str
    expira_em: datetime


class ConviteInfo(BaseModel):
    lar_nome: str
    convidado_por: str
    valido: bool
    motivo: str | None
