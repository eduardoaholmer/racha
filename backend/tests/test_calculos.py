"""Regras de cálculo puras: saldo previsto, divisão da casa e moradia."""
from decimal import Decimal as D

from app.models.enums import RegraDivisao
from app.services.divisao import AcertoFeito, ItemCasa, calcular_divisao, fracao_de
from app.services.moradia import calcular_moradia, faixa_moradia
from app.services.previsao import calcular_saldo_previsto

A, B = 1, 2


def test_saldo_previsto_do_canvas():
    s = calcular_saldo_previsto(D("28000"), D("7666.22"), D("14529.50"), gasto_dia_a_dia=D("120"), orcamento=D("500"))
    assert s.dia_a_dia == D("500.00") and s.sobra == D("5304.28")
    assert (s.pct_casa, s.pct_pessoais, s.pct_dia_a_dia, s.pct_sobra) == (D("27.4"), D("51.9"), D("1.8"), D("18.9"))


def test_dia_a_dia_usa_o_gasto_quando_passa_do_orcamento():
    s = calcular_saldo_previsto(D("1000"), D("0"), D("0"), gasto_dia_a_dia=D("700"), orcamento=D("500"))
    assert s.dia_a_dia == D("700.00") and s.sobra == D("300.00")


def test_sem_salario_percentuais_zerados():
    s = calcular_saldo_previsto(D("0"), D("100"), D("0"), gasto_dia_a_dia=D("0"), orcamento=D("0"))
    assert s.sobra == D("-100.00") and s.pct_casa == D("0.0")


ITENS_CANVAS = [
    ItemCasa(1, "Aluguel", D("4800.00"), B), ItemCasa(2, "Reserva", D("4000.00"), A),
    ItemCasa(3, "Apartamento", D("2332.54"), B), ItemCasa(4, "Cartão da casa", D("2150.00"), A),
    ItemCasa(5, "Condomínio", D("1580.00"), A), ItemCasa(6, "Luz", D("340.00"), A),
    ItemCasa(7, "Internet", D("129.90"), A),
]


def test_divisao_meio_a_meio_do_canvas():
    d = calcular_divisao(ITENS_CANVAS, [A, B], RegraDivisao.METADE, {A: D("28000"), B: D("0")}, [])
    assert d.total == D("15332.44")
    assert (d.pago[A], d.pago[B]) == (D("8199.90"), D("7132.54"))
    assert (d.pct_pago[A], d.pct_pago[B]) == (D("53.5"), D("46.5"))
    assert d.parte_justa == {A: D("7666.22"), B: D("7666.22")}
    assert d.pendente == (B, A, D("533.68"))


def test_proporcional_a_renda_e_fallback():
    assert fracao_de(A, [A, B], RegraDivisao.PROPORCIONAL_RENDA, {A: D("28000"), B: D("12000")}) == D("0.7")
    assert fracao_de(A, [A, B], RegraDivisao.PROPORCIONAL_RENDA, {A: D("0"), B: D("0")}) == D("0.5")
    d = calcular_divisao([ItemCasa(1, "x", D("100.01"), A)], [A, B], RegraDivisao.METADE, {}, [])
    assert d.parte_justa[A] + d.parte_justa[B] == D("100.01")


def test_acerto_feito_e_residual():
    feito = [AcertoFeito(B, A, D("533.68"))]
    assert calcular_divisao(ITENS_CANVAS, [A, B], RegraDivisao.METADE, {}, feito).pendente is None
    mais = ITENS_CANVAS + [ItemCasa(8, "Gás", D("84.20"), A)]
    d = calcular_divisao(mais, [A, B], RegraDivisao.METADE, {}, feito)
    assert d.pendente == (B, A, D("42.10")) and d.acertado == D("533.68")


def test_moradia():
    itens = [("Aluguel", "key", D("2400.00")), ("Luz", "zap", D("170.00"))]
    m = calcular_moradia(itens, renda=D("28000"))
    assert (m.valor, m.pct, m.faixa) == (D("2570.00"), D("9.2"), "boa")
    assert [faixa_moradia(D(p)) for p in ("30", "30.1", "40", "40.1")] == ["boa", "atencao", "atencao", "alta"]
