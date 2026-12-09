"""Quanto da renda vai para morar, com a referência de 30%."""
from dataclasses import dataclass
from decimal import Decimal

from app.services.dinheiro import ZERO, centavos, percentual

REFERENCIA = Decimal("30")
LIMITE_ATENCAO = Decimal("40")


@dataclass(frozen=True)
class MoradiaCalculada:
    valor: Decimal
    renda: Decimal
    pct: Decimal
    faixa: str
    itens: list[tuple[str, str | None, Decimal]]


def faixa_moradia(pct: Decimal) -> str:
    if pct <= REFERENCIA:
        return "boa"
    if pct <= LIMITE_ATENCAO:
        return "atencao"
    return "alta"


def calcular_moradia(itens: list[tuple[str, str | None, Decimal]], renda: Decimal) -> MoradiaCalculada:
    valor = centavos(sum((v for _, _, v in itens), ZERO))
    pct = percentual(valor, renda)
    return MoradiaCalculada(valor=valor, renda=centavos(renda), pct=pct, faixa=faixa_moradia(pct), itens=itens)
