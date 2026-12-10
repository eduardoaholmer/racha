"""Faturas são calculadas a partir das compras; só o pagamento é gravado."""
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.services.datas import fechamento_da_fatura
from app.services.dinheiro import ZERO, centavos


@dataclass(frozen=True)
class Compra:
    cartao_id: int
    competencia: date
    valor: Decimal


def totais_por_competencia(compras: Iterable[Compra]) -> dict[date, Decimal]:
    totais: dict[date, Decimal] = defaultdict(lambda: ZERO)
    for c in compras:
        totais[c.competencia] += c.valor
    return dict(totais)


def status_fatura(hoje: date, comp: date, dia_fechamento: int, paga: bool) -> str:
    if paga:
        return "paga"
    return "aberta" if hoje <= fechamento_da_fatura(comp, dia_fechamento) else "fechada"


def limite_livre(limite: Decimal, compras: Iterable[Compra], competencias_pagas: set[date]) -> Decimal:
    usado = sum((c.valor for c in compras if c.competencia not in competencias_pagas), ZERO)
    return centavos(limite - usado)
