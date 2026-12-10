from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, computed_field, model_validator

from app.models.enums import TipoTransacao
from app.schemas.transacao import CategoriaResumo


class RecorrenciaCreate(BaseModel):
    descricao: str = Field(min_length=2, max_length=255)
    valor_previsto: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    categoria_id: int
    dia_vencimento: int = Field(ge=1, le=31)
    inicio: date
    fim: date | None = None
    da_casa: bool = False
    pago_por: int | None = None
    cartao_id: int | None = None
    estimado: bool = False
    destaque: bool = False
    ativa: bool = True

    @model_validator(mode="after")
    def fim_depois_do_inicio(self):
        if self.fim is not None and self.fim < self.inicio:
            raise ValueError("O fim precisa ser depois do início")
        return self


class RecorrenciaResponse(BaseModel):
    id: int
    descricao: str
    valor_previsto: Decimal
    tipo: TipoTransacao
    categoria: CategoriaResumo
    dia_vencimento: int
    inicio: date
    fim: date | None
    usuario_id: int
    lar_id: int | None
    pago_por: int | None
    cartao_id: int | None
    estimado: bool
    destaque: bool
    ativa: bool

    model_config = {"from_attributes": True}

    @computed_field  # type: ignore[prop-decorator]
    @property
    def da_casa(self) -> bool:
        return self.lar_id is not None
