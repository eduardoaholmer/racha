"""Classificador, conciliação e assinaturas: funções puras, sem banco."""
from datetime import date
from decimal import Decimal as D

from app.importacao.assinaturas import Ocorrencia, detectar_assinaturas
from app.importacao.classificador import Categorizador, Exemplo, MemoriaEstabelecimentos, NaiveBayes
from app.importacao.conciliacao import (
    ContaAberta,
    Contexto,
    FaturaAberta,
    ItemExtrato,
    LancamentoExistente,
    RendaEsperada,
    conciliar,
)
from app.importacao.normalizacao import chave_estabelecimento, detectar_parcela, normalizar_descricao

MERCADO, DELIVERY, TRANSPORTE = 1, 2, 3


def ex(desc, cat):
    n = normalizar_descricao(desc)
    return Exemplo(n, chave_estabelecimento(n), cat)


def item(desc, valor, dia=5, mes=12):
    n = normalizar_descricao(desc)
    return ItemExtrato(date(2026, mes, dia), D(valor), desc, n, chave_estabelecimento(n), detectar_parcela(desc))


HISTORICO = [
    ex("SUPERMERCADO BOM PRECO", MERCADO), ex("SUPERMERCADO BOM PRECO LJ 2", MERCADO), ex("ATACADAO EXEMPLO", MERCADO),
    ex("HORTIFRUTI DO BAIRRO", MERCADO), ex("IFOOD *RESTAURANTE A", DELIVERY), ex("IFOOD *PIZZARIA B", DELIVERY),
    ex("RAPPI *LANCHE", DELIVERY), ex("UBER *TRIP", TRANSPORTE), ex("UBER *TRIP", TRANSPORTE), ex("99 *POP", TRANSPORTE),
]


def test_naive_bayes_generaliza_para_estabelecimento_novo():
    nb = NaiveBayes().treinar(HISTORICO)
    classe, prob = nb.prever(normalizar_descricao("SUPERMERCADO PRECO BOM FILIAL"), "supermercado")[0]
    assert classe == MERCADO and prob > 0.5
    assert abs(sum(p for _, p in nb.prever("x", "y")) - 1) < 1e-9


def test_memoria_exige_suporte_e_consistencia():
    mem = MemoriaEstabelecimentos(HISTORICO)
    categoria, conf, vezes = mem.sugerir("uber")
    assert (categoria, vezes) == (TRANSPORTE, 2) and conf == 0.85
    assert mem.sugerir("rappi") is None  # só 1 ocorrência


def test_cascata_regra_memoria_modelo_nenhuma():
    nomes = {MERCADO: "Mercado", DELIVERY: "Delivery", TRANSPORTE: "Transporte"}
    regra = lambda desc, estab: (DELIVERY, "iFood é delivery") if estab == "ifood" else None  # noqa: E731
    cat = Categorizador(HISTORICO, nomes, regras=regra)
    classes = {MERCADO, DELIVERY, TRANSPORTE}
    assert cat.sugerir("ifood x", "ifood", classes).origem == "regra"
    memoria = cat.sugerir("uber trip", "uber", classes)
    assert (memoria.origem, memoria.categoria_id, memoria.automatica) == ("memoria", TRANSPORTE, True)
    assert cat.sugerir("supermercado novo", "supermercado", classes).categoria_id == MERCADO
    assert Categorizador([], nomes).sugerir("algo", "algo", classes).origem == "nenhuma"


def test_pouco_historico_nunca_decide_sozinho():
    # 3 exemplos, nenhum do estabelecimento consultado: só o modelo opina, e com pouco treino não decide sozinho.
    cat = Categorizador(HISTORICO[2:5], {MERCADO: "Mercado", DELIVERY: "Delivery"})
    sugestao = cat.sugerir("hortifruti central", "hortifruti", {MERCADO})
    assert sugestao.origem == "modelo" and sugestao.categoria_id == MERCADO
    assert sugestao.confianca < 0.80 and not sugestao.automatica


def test_conciliacao_conta_fixa_estimada_e_fatura():
    ctx = Contexto(
        contas=[ContaAberta(10, "Aluguel", D("4800.00"), date(2026, 12, 5)), ContaAberta(11, "Luz", D("340.00"), date(2026, 12, 12), estimada=True)],
        faturas=[FaturaAberta(7, "Cartão principal", date(2026, 12, 1), D("1800.00"), date(2027, 1, 5))],
    )
    usados = set()
    aluguel = conciliar(item("Pagamento de boleto - IMOBILIARIA", "-4800.00", dia=6), ctx, usados)
    assert (aluguel.tipo, aluguel.alvo_id) == ("conta_fixa", 10)
    luz = conciliar(item("CONTA DE LUZ EXEMPLO", "-338.20", dia=11), ctx, usados)
    assert (luz.tipo, luz.alvo_id) == ("conta_fixa", 11) and "estimada" in luz.explicacao
    assert conciliar(item("CONTA DE LUZ", "-500.00", dia=11), ctx, usados) is None  # fora da tolerância de 10%
    fatura = conciliar(item("Pagamento fatura cartao", "-1800.00", dia=5, mes=1), ctx, usados)
    assert (fatura.tipo, fatura.alvo_id) == ("fatura", 7)


def test_alvo_usado_nao_casa_duas_vezes():
    ctx = Contexto(contas=[ContaAberta(10, "Aluguel", D("4800.00"), date(2026, 12, 5))])
    usados = {("transacao", 10)}
    assert conciliar(item("Aluguel", "-4800.00"), ctx, usados) is None


def test_pix_para_parceiro_vira_acerto_e_aplicacao_e_interna():
    ctx = Contexto(nome_parceiro="gabriela")
    pix = conciliar(item("Pix enviado - GABRIELA EXEMPLO", "-533.68"), ctx, set())
    assert pix.tipo == "acerto" and "Gabriela" in pix.explicacao
    assert conciliar(item("Aplicação RDB", "-2000.00"), ctx, set()).tipo == "transferencia_interna"
    assert conciliar(item("Gabriela Restaurante", "-50.00"), ctx, set()) is None  # nome sem pix/transf não é acerto


def test_renda_parcela_e_duplicado_manual():
    ctx = Contexto(
        rendas=[RendaEsperada(20, "Salário", D("28000.00"), date(2026, 12, 5))],
        existentes=[
            LancamentoExistente(30, date(2026, 12, 2), D("900.00"), "notebook loja exemplo", "notebook", (2, 6)),
            LancamentoExistente(31, date(2026, 12, 3), D("212.45"), "supermercado bom preco", "supermercado"),
        ],
    )
    assert conciliar(item("Salário EMPRESA", "28000.00"), ctx, set()).tipo == "renda"
    parcela = conciliar(item("Notebook Loja Exemplo - Parcela 2/6", "-900.00", dia=2), ctx, set())
    assert (parcela.tipo, parcela.alvo_id) == ("parcela", 30)
    dup = conciliar(item("Compra no débito - SUPERMERCADO BOM PRECO", "-212.45", dia=4), ctx, set())
    assert (dup.tipo, dup.alvo_id) == ("duplicado", 31)
    ctx.existentes.append(LancamentoExistente(32, date(2026, 12, 5), D("1580.00"), "condominio", "condominio"))
    ctx.__post_init__()
    curto = conciliar(item("Pagamento de boleto - CONDOMINIO EDIFICIO EXEMPLO", "-1580.00", dia=5), ctx, set())
    assert (curto.tipo, curto.alvo_id) == ("duplicado", 32)
    assert conciliar(item("SUPERMERCADO BOM PRECO", "-212.45", dia=10), ctx, set()) is None  # longe demais


def test_extrato_de_cartao_ignora_pagamento_recebido():
    ctx = Contexto(extrato_cartao=True)
    assert conciliar(item("Pagamento recebido", "1800.00"), ctx, set()).tipo == "transferencia_interna"


def test_assinaturas():
    def oc(estab, d, v):
        return Ocorrencia(estab, estab.title(), d, D(v))

    hist = [
        oc("netflix", date(2026, 9, 5), "55.90"), oc("netflix", date(2026, 10, 5), "55.90"),
        oc("netflix", date(2026, 11, 5), "55.90"), oc("netflix", date(2026, 12, 5), "59.90"),
        oc("academia", date(2026, 6, 10), "120"), oc("academia", date(2026, 7, 10), "120"), oc("academia", date(2026, 8, 10), "120"),
        oc("mercado", date(2026, 10, 1), "100"), oc("mercado", date(2026, 11, 3), "350"), oc("mercado", date(2026, 12, 2), "80"),
        oc("uber", date(2026, 12, 1), "20"), oc("uber", date(2026, 12, 2), "25"),
    ]
    achadas = {a.estabelecimento: a for a in detectar_assinaturas(hist, date(2026, 12, 10))}
    assert set(achadas) == {"netflix", "academia"}
    assert achadas["netflix"].ativa and achadas["netflix"].meses == 4 and achadas["netflix"].valor_mensal == D("59.90")
    assert not achadas["academia"].ativa
