"""Saldo previsto do mês, por pessoa: salário menos tudo o que vai sair."""
from dataclasses import dataclass
from decimal import Decimal

from app.services.dinheiro import centavos, percentual


@dataclass(frozen=True)
class SaldoPrevistoCalculado:
    salario: Decimal
    casa: Decimal
    pessoais: Decimal
    dia_a_dia: Decimal
    sobra: Decimal
    pct_casa: Decimal
    pct_pessoais: Decimal
    pct_dia_a_dia: Decimal
    pct_sobra: Decimal


def calcular_saldo_previsto(
    salario: Decimal, casa: Decimal, pessoais: Decimal, *, gasto_dia_a_dia: Decimal, orcamento: Decimal
) -> SaldoPrevistoCalculado:
    # No começo do mês o gasto do dia a dia ainda é pequeno; o orçamento evita uma sobra inflada.
    dia_a_dia = centavos(max(orcamento, gasto_dia_a_dia))
    salario, casa, pessoais = centavos(salario), centavos(casa), centavos(pessoais)
    sobra = salario - casa - pessoais - dia_a_dia
    return SaldoPrevistoCalculado(
        salario=salario,
        casa=casa,
        pessoais=pessoais,
        dia_a_dia=dia_a_dia,
        sobra=sobra,
        pct_casa=percentual(casa, salario),
        pct_pessoais=percentual(pessoais, salario),
        pct_dia_a_dia=percentual(dia_a_dia, salario),
        pct_sobra=percentual(sobra, salario),
    )
