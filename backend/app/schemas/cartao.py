from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, computed_field

StatusFatura = Literal["aberta", "fechada", "paga"]


class CartaoCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=60)
    cor: str = Field("#1b1d23", pattern=r"^#[0-9a-fA-F]{6}$")
    limite: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    dia_fechamento: int = Field(ge=1, le=31)
    dia_vencimento: int = Field(ge=1, le=31)
    da_casa: bool = False


class CartaoResponse(BaseModel):
    id: int
    nome: str
    cor: str
    limite: Decimal
    dia_fechamento: int
    dia_vencimento: int
    usuario_id: int
    lar_id: int | None

    model_config = {"from_attributes": True}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def da_casa(self) -> bool:
        return self.lar_id is not None


class FaturaResumo(BaseModel):
    competencia: date
    valor: Decimal
    status: StatusFatura
    fechamento: date
    vencimento: date


class CartaoComFaturas(CartaoResponse):
    titular: str
    limite_livre: Decimal
    fatura: FaturaResumo
    proximas: list[FaturaResumo]


class CartoesResumo(BaseModel):
    total_mes: Decimal
    cartoes: list[CartaoComFaturas]
