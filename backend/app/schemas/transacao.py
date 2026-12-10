import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, computed_field

from app.models.enums import PapelCategoria, TipoTransacao

StatusConta = Literal["pago", "aberto", "atrasado"]


def status_da_conta(pago_em: date | None, vencimento: date | None, hoje: date | None = None) -> StatusConta:
    if pago_em is not None:
        return "pago"
    if vencimento is not None and vencimento < (hoje or date.today()):
        return "atrasado"
    return "aberto"


class CategoriaResumo(BaseModel):
    id: int
    nome: str
    tipo: TipoTransacao
    papel: PapelCategoria
    icone: str | None

    model_config = {"from_attributes": True}


class TransacaoCreate(BaseModel):
    descricao: str = Field(min_length=2, max_length=255)
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    data: date
    categoria_id: int
    da_casa: bool = False
    pago_por: int | None = None
    vencimento: date | None = None
    cartao_id: int | None = None
    parcelas: int = Field(1, ge=1, le=48)
    client_id: uuid.UUID | None = Field(None, description="Chave de idempotência gerada no aparelho (fila offline)")


class TransacaoUpdate(TransacaoCreate):
    pass


class TransacaoResponse(BaseModel):
    id: int
    tipo: TipoTransacao
    descricao: str
    valor: Decimal
    data: date
    competencia: date
    vencimento: date | None
    pago_em: date | None
    usuario_id: int
    lar_id: int | None
    pago_por: int | None
    cartao_id: int | None
    recorrencia_id: int | None
    parcela_num: int | None
    parcela_total: int | None
    categoria: CategoriaResumo
    created_at: datetime

    model_config = {"from_attributes": True}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def da_casa(self) -> bool:
        return self.lar_id is not None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def status(self) -> StatusConta:
        return status_da_conta(self.pago_em, self.vencimento)
