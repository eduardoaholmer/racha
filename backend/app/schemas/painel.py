from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.models.enums import RegraDivisao
from app.schemas.transacao import StatusConta


class ItemConta(BaseModel):
    tipo: Literal["transacao", "fatura"]
    id: int
    cartao_id: int | None
    descricao: str
    valor: Decimal
    vencimento: date
    status: StatusConta
    da_casa: bool


class DiaConta(BaseModel):
    dia: int
    quantidade: int
    total: Decimal


class ContasAPagar(BaseModel):
    total: Decimal
    em_aberto: Decimal
    pagas: int
    quantidade: int
    proxima: date | None
    dias: list[DiaConta]
    itens: list[ItemConta]


class SaldoPrevisto(BaseModel):
    salario: Decimal
    casa: Decimal
    pessoais: Decimal
    dia_a_dia: Decimal
    sobra: Decimal
    pct_casa: Decimal
    pct_pessoais: Decimal
    pct_dia_a_dia: Decimal
    pct_sobra: Decimal
    tem_lar: bool


class MembroDivisao(BaseModel):
    usuario_id: int
    nome: str
    cor: str
    eu: bool
    pago: Decimal
    pct_pago: Decimal
    parte_justa: Decimal


class LinhaDivisao(BaseModel):
    id: int
    descricao: str
    valor: Decimal
    pago_por: int


class AcertoPendente(BaseModel):
    de_usuario: int
    para_usuario: int
    valor: Decimal


class Divisao(BaseModel):
    regra: RegraDivisao
    total: Decimal
    membros: list[MembroDivisao]
    linhas: list[LinhaDivisao]
    pendente: AcertoPendente | None
    acertado: Decimal


class ItemMoradia(BaseModel):
    descricao: str
    icone: str | None
    valor: Decimal


class Moradia(BaseModel):
    base: Literal["pessoal", "casal"]
    valor: Decimal
    renda: Decimal
    pct: Decimal
    faixa: Literal["boa", "atencao", "alta"]
    referencia: Decimal
    itens: list[ItemMoradia]


class PontoReserva(BaseModel):
    competencia: date
    acumulado: Decimal


class Reserva(BaseModel):
    casa: Decimal
    pessoal: Decimal
    total: Decimal
    meta: Decimal | None
    pct_meta: Decimal | None
    serie: list[PontoReserva]


class Destaque(BaseModel):
    id: int
    descricao: str
    valor: Decimal
    estimado: bool
    vencimento: date | None
    status: StatusConta
    categoria: str
    icone: str | None
