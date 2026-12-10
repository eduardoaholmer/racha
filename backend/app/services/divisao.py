"""Divisão das contas da casa entre os membros e o acerto do mês."""
from dataclasses import dataclass
from decimal import Decimal

from app.models.enums import RegraDivisao
from app.services.dinheiro import ZERO, centavos, percentual

METADE = Decimal("0.5")


@dataclass(frozen=True)
class ItemCasa:
    id: int
    descricao: str
    valor: Decimal
    pago_por: int


@dataclass(frozen=True)
class AcertoFeito:
    de: int
    para: int
    valor: Decimal


@dataclass(frozen=True)
class ResultadoDivisao:
    total: Decimal
    pago: dict[int, Decimal]
    pct_pago: dict[int, Decimal]
    parte_justa: dict[int, Decimal]
    pendente: tuple[int, int, Decimal] | None  # (quem paga, quem recebe, valor)
    acertado: Decimal


def fracao_de(usuario_id: int, membros: list[int], regra: RegraDivisao, rendas: dict[int, Decimal]) -> Decimal:
    """Quanto das contas da casa cabe a `usuario_id` (entre 0 e 1)."""
    if len(membros) < 2:
        return Decimal("1")
    if regra == RegraDivisao.PROPORCIONAL_RENDA:
        soma = sum((rendas.get(m, ZERO) for m in membros), ZERO)
        if soma > 0:
            return rendas.get(usuario_id, ZERO) / soma
    return METADE


def partes_justas(total: Decimal, membros: list[int], regra: RegraDivisao, rendas: dict[int, Decimal]) -> dict[int, Decimal]:
    if len(membros) < 2:
        return {m: total for m in membros}
    primeiro, segundo = membros[0], membros[1]
    parte = centavos(total * fracao_de(primeiro, membros, regra, rendas))
    # O segundo fica com o resto, para as partes sempre fecharem no total.
    return {primeiro: parte, segundo: total - parte}


def calcular_divisao(
    itens: list[ItemCasa],
    membros: list[int],
    regra: RegraDivisao,
    rendas: dict[int, Decimal],
    acertos: list[AcertoFeito],
) -> ResultadoDivisao:
    total = centavos(sum((i.valor for i in itens), ZERO))
    pago = {m: centavos(sum((i.valor for i in itens if i.pago_por == m), ZERO)) for m in membros}
    parte = partes_justas(total, membros, regra, rendas)
    pct_pago = {m: percentual(pago[m], total) for m in membros}

    pendente = None
    acertado = ZERO
    if len(membros) == 2:
        a, b = membros
        a_recebe = pago[a] - parte[a]  # positivo: b deve a a
        acertado = sum((x.valor for x in acertos if (x.de, x.para) == (b, a)), ZERO) - sum(
            (x.valor for x in acertos if (x.de, x.para) == (a, b)), ZERO
        )
        restante = a_recebe - acertado
        if restante > 0:
            pendente = (b, a, restante)
        elif restante < 0:
            pendente = (a, b, -restante)
        acertado = abs(acertado)
    return ResultadoDivisao(total, pago, pct_pago, parte, pendente, acertado)
