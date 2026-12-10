"""Parsers e normalização: funções puras, sem banco."""
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.importacao.normalizacao import (
    chave_estabelecimento,
    detectar_parcela,
    hash_dedup,
    normalizar_descricao,
    similaridade,
)
from app.importacao.parsers import ArquivoInvalido, ler_extrato, ler_valor

FIXTURES = Path(__file__).parent / "fixtures"


def ler(nome):
    return ler_extrato(nome, (FIXTURES / nome).read_bytes())


def test_ofx_sgml_le_lancamentos_banco_e_linha_quebrada():
    r = ler("banco_exemplo_dez.ofx")
    assert (r.formato, r.perfil, r.cartao) == ("ofx", "ofx:nubank", False)
    assert len(r.linhas) == 6
    salario = r.linhas[0]
    assert (salario.data, salario.valor, salario.fitid) == (date(2026, 12, 5), Decimal("28000.00"), "a1b2-salario")
    assert r.linhas[2].descricao == "Compra no débito - IFOOD *RESTAURANTE SABOR"
    quebrada = r.linhas[-1]
    assert quebrada.erro and "valor" in quebrada.erro
    assert all(l.erro is None for l in r.linhas[:-1])


def test_csv_nubank_conta_mantem_linha_invalida_sem_derrubar_o_resto():
    r = ler("nubank_conta_dez.csv")
    assert r.perfil == "csv:nubank_conta"
    assert [l.valor for l in r.linhas if not l.erro] == [Decimal("-38.90"), Decimal("-38.90"), Decimal("-212.45"), Decimal("-55.90")]
    assert [l.numero for l in r.linhas if l.erro] == [4]


def test_csv_cartao_nubank_inverte_sinal_e_inter_em_cp1252():
    cartao = ler("nubank_cartao_dez.csv")
    assert cartao.cartao and cartao.perfil == "csv:nubank_cartao"
    assert cartao.linhas[0].valor == Decimal("-900.00")  # gasto vira saída
    assert cartao.linhas[-1].valor == Decimal("1800.00")  # pagamento da fatura vira entrada
    inter = ler("inter_conta_dez.csv")
    assert inter.perfil == "csv:inter_conta"
    assert inter.linhas[0].valor == Decimal("-1234.56")
    assert inter.linhas[0].descricao == "Pix enviado Mercado Central"


def test_arquivo_invalido():
    with pytest.raises(ArquivoInvalido):
        ler_extrato("x.csv", b"\x00\x01binario")
    with pytest.raises(ArquivoInvalido):
        ler_extrato("x.csv", b"coluna1;coluna2\n1;2\n")
    with pytest.raises(ArquivoInvalido):
        ler_extrato("x.ofx", b"isto nao e ofx")
    with pytest.raises(ArquivoInvalido):
        ler_extrato("x.csv", b"a" * (2 * 1024 * 1024 + 1))


@pytest.mark.parametrize("texto,esperado", [
    ("1.234,56", Decimal("1234.56")), ("-45,90", Decimal("-45.90")), ("1234.56", Decimal("1234.56")),
    ("R$ 10,00", Decimal("10.00")), ("(10,00)", Decimal("-10.00")), ("1,234.56", Decimal("1234.56")),
])
def test_ler_valor(texto, esperado):
    assert ler_valor(texto) == esperado


@pytest.mark.parametrize("descricao,normalizada,chave", [
    ("Compra no débito - IFOOD *RESTAURANTE SABOR", "ifood restaurante sabor", "ifood"),
    ("UBER *TRIP 12/04", "uber trip", "uber"),
    ("PAG*PadariaDoBairro", "padariadobairro", "padariadobairro"),
    ("Pix enviado - GABRIELA EXEMPLO", "gabriela exemplo", "gabriela"),
    ("Notebook Loja Exemplo - Parcela 2/6", "notebook loja exemplo", "notebook"),
    ("POSTO SHELL 1234567 SAO PAULO", "posto shell sao paulo", "posto shell"),
])
def test_normalizacao_e_chave(descricao, normalizada, chave):
    assert normalizar_descricao(descricao) == normalizada
    assert chave_estabelecimento(normalizada) == chave


@pytest.mark.parametrize("descricao,parcela", [
    ("LOJA X PARC 03/10", (3, 10)), ("Notebook - Parcela 2/6", (2, 6)), ("CURSO PARCELA 3 DE 12", (3, 12)),
    ("Compra 05/12/2026", None), ("UBER TRIP", None), ("LOJA 13/10", None),
])
def test_detectar_parcela(descricao, parcela):
    assert detectar_parcela(descricao) == parcela


def test_hash_dedup_distingue_ocorrencias_e_prefere_fitid():
    base = (1, "conta", date(2026, 12, 3), Decimal("-38.90"), "uber trip")
    assert hash_dedup(*base, 1, None) != hash_dedup(*base, 2, None)
    assert hash_dedup(*base, 1, None) == hash_dedup(*base, 1, None)
    assert hash_dedup(*base, 1, "F1") == hash_dedup(1, "conta", date(2027, 1, 1), Decimal("1"), "outra", 9, "F1")


def test_similaridade():
    assert similaridade("supermercado bom preco", "bom preco supermercado") == 1.0
    assert similaridade("condominio", "condominio edificio exemplo") == 1.0  # versão curta da mesma coisa
    assert similaridade("uber trip", "ifood") == 0.0
