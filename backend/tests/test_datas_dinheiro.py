from datetime import date
from decimal import Decimal

import pytest

from app.services.datas import (
    competencia_da_compra,
    competencia_de,
    dia_no_mes,
    parse_mes,
    somar_meses,
    vencimento_da_fatura,
)
from app.services.dinheiro import centavos, dividir_em_parcelas, percentual


def test_parse_mes():
    assert parse_mes("2026-12") == date(2026, 12, 1)
    with pytest.raises(ValueError):
        parse_mes("2026-13")
    with pytest.raises(ValueError):
        parse_mes("dez/26")


def test_competencia_de():
    assert competencia_de(date(2026, 12, 25)) == date(2026, 12, 1)


def test_somar_meses_vira_o_ano():
    assert somar_meses(date(2026, 12, 1), 1) == date(2027, 1, 1)
    assert somar_meses(date(2026, 1, 1), -1) == date(2025, 12, 1)
    assert somar_meses(date(2026, 11, 1), 14) == date(2028, 1, 1)


def test_dia_no_mes_limita_ao_ultimo_dia():
    assert dia_no_mes(date(2027, 2, 1), 31) == date(2027, 2, 28)
    assert dia_no_mes(date(2028, 2, 1), 30) == date(2028, 2, 29)
    assert dia_no_mes(date(2026, 12, 1), 5) == date(2026, 12, 5)


def test_competencia_da_compra_respeita_fechamento():
    assert competencia_da_compra(date(2026, 12, 25), 25) == date(2026, 12, 1)
    assert competencia_da_compra(date(2026, 12, 26), 25) == date(2027, 1, 1)
    assert competencia_da_compra(date(2027, 2, 28), 31) == date(2027, 2, 1)


def test_vencimento_da_fatura():
    assert vencimento_da_fatura(date(2026, 12, 1), 25, 5) == date(2027, 1, 5)
    assert vencimento_da_fatura(date(2026, 12, 1), 3, 12) == date(2026, 12, 12)


def test_centavos_arredonda_half_up():
    assert centavos(Decimal("1.005")) == Decimal("1.01")
    assert centavos("2") == Decimal("2.00")


def test_dividir_em_parcelas_resto_na_primeira():
    assert dividir_em_parcelas(Decimal("100.00"), 3) == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]
    assert sum(dividir_em_parcelas(Decimal("10.01"), 4)) == Decimal("10.01")


def test_percentual():
    assert percentual(Decimal("7666.22"), Decimal("28000")) == Decimal("27.4")
    assert percentual(Decimal("10"), Decimal("0")) == Decimal("0.0")
