"""Conciliação: descobrir o que uma linha do extrato *é* antes de criar qualquer lançamento.

Funções puras: recebem a linha e os candidatos já carregados do banco (contas em aberto,
faturas, lançamentos existentes, rendas esperadas) e devolvem a melhor explicação.
A ordem importa: transferências e Pix entre o casal não são gasto, então são checados antes.
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.importacao.normalizacao import sem_acento, similaridade
from app.services.dinheiro import centavos

JANELA_DIAS_CONTA = 5
JANELA_DIAS_DUPLICADO = 2
TOLERANCIA_ESTIMADA = Decimal("0.10")
TOLERANCIA_FATURA = Decimal("1.00")

_INTERNAS = ("aplicacao", "resgate", "mesma titularidade", "entre contas", "rdb", "cdb", "poupanca", "transf conta propria")
_FATURA = ("fatura", "pagamento cartao", "pagto cartao", "pag cartao", "cartao de credito", "cartao credito")
_TRANSFERENCIA = ("pix", "transf", "ted", "doc")
_PAGAMENTO_NO_CARTAO = ("pagamento recebido", "pagamento efetuado", "pagamento de fatura", "pgto fatura")


@dataclass(frozen=True)
class ItemExtrato:
    data: date
    valor: Decimal  # negativo = saída
    descricao: str  # original
    normalizada: str
    estabelecimento: str
    parcela: tuple[int, int] | None = None


@dataclass(frozen=True)
class ContaAberta:
    transacao_id: int
    descricao: str
    valor: Decimal
    vencimento: date
    estimada: bool = False


@dataclass(frozen=True)
class FaturaAberta:
    cartao_id: int
    nome_cartao: str
    competencia: date
    valor: Decimal
    vencimento: date


@dataclass(frozen=True)
class LancamentoExistente:
    transacao_id: int
    data: date
    valor: Decimal  # positivo
    descricao: str  # normalizada
    estabelecimento: str
    parcela: tuple[int, int] | None = None


@dataclass(frozen=True)
class RendaEsperada:
    transacao_id: int
    descricao: str
    valor: Decimal
    data: date


@dataclass
class Contexto:
    contas: list[ContaAberta] = field(default_factory=list)
    faturas: list[FaturaAberta] = field(default_factory=list)
    existentes: list[LancamentoExistente] = field(default_factory=list)
    rendas: list[RendaEsperada] = field(default_factory=list)
    nome_parceiro: str | None = None  # primeiro nome, normalizado
    extrato_cartao: bool = False

    def __post_init__(self):
        # Duplicata e parcela exigem o mesmo valor: indexar por valor troca a varredura O(n·m) por O(1).
        self.existentes_por_valor: dict[Decimal, list[LancamentoExistente]] = {}
        for e in self.existentes:
            self.existentes_por_valor.setdefault(centavos(e.valor), []).append(e)


@dataclass(frozen=True)
class Conciliacao:
    tipo: str  # conta_fixa | fatura | acerto | transferencia_interna | renda | parcela | duplicado
    alvo_id: int | None
    explicacao: str
    pontuacao: float
    competencia: date | None = None  # fatura: qual mês foi pago


def _brl(valor: Decimal) -> str:
    inteiro, dec = f"{abs(valor):,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{dec}"


def _dm(d: date) -> str:
    return d.strftime("%d/%m")


def _texto(item: ItemExtrato) -> str:
    return sem_acento(item.descricao).lower()


def _transferencia_interna(item: ItemExtrato, ctx: Contexto) -> Conciliacao | None:
    texto = _texto(item)
    if ctx.extrato_cartao and item.valor > 0 and any(k in texto for k in _PAGAMENTO_NO_CARTAO):
        return Conciliacao("transferencia_interna", None, "Pagamento da fatura visto no extrato do cartão (não é receita)", 1.0)
    if any(k in texto for k in _INTERNAS):
        return Conciliacao("transferencia_interna", None, "Movimentação entre contas suas (não é gasto nem receita)", 0.95)
    return None


def _acerto(item: ItemExtrato, ctx: Contexto) -> Conciliacao | None:
    if not ctx.nome_parceiro or ctx.extrato_cartao:
        return None
    texto = _texto(item)
    if ctx.nome_parceiro in item.normalizada.split() and any(k in texto for k in _TRANSFERENCIA):
        sentido = f"para {ctx.nome_parceiro.title()}" if item.valor < 0 else f"de {ctx.nome_parceiro.title()}"
        return Conciliacao("acerto", None, f"Pix {sentido} de {_brl(item.valor)}: acerto da casa, não é gasto", 0.9)
    return None


def _fatura(item: ItemExtrato, ctx: Contexto, usados: set) -> Conciliacao | None:
    if item.valor >= 0 or ctx.extrato_cartao:
        return None
    texto = _texto(item)
    melhor = None
    for f in ctx.faturas:
        chave = ("fatura", f.cartao_id, f.competencia)
        if chave in usados or abs(abs(item.valor) - f.valor) > TOLERANCIA_FATURA:
            continue
        nome = sem_acento(f.nome_cartao).lower()
        if not (any(k in texto for k in _FATURA) or nome in texto):
            continue
        pontuacao = 0.95 - abs((item.data - f.vencimento).days) * 0.01
        if melhor is None or pontuacao > melhor.pontuacao:
            melhor = Conciliacao("fatura", f.cartao_id, f"Pagamento da fatura {f.nome_cartao} de {f.competencia:%m/%Y} ({_brl(f.valor)})", pontuacao, f.competencia)
    return melhor


def _conta_fixa(item: ItemExtrato, contas: list[ContaAberta], usados: set) -> Conciliacao | None:
    if item.valor >= 0:
        return None
    melhor = None
    for c in contas:
        if ("transacao", c.transacao_id) in usados:
            continue
        dias = abs((item.data - c.vencimento).days)
        diferenca = abs(abs(item.valor) - c.valor)
        tolerancia = c.valor * TOLERANCIA_ESTIMADA if c.estimada else Decimal("0.01")
        if dias > JANELA_DIAS_CONTA or diferenca > tolerancia:
            continue
        pontuacao = 1.0 - dias * 0.04 - float(diferenca / c.valor) + 0.1 * similaridade(item.normalizada, sem_acento(c.descricao).lower())
        if melhor is None or pontuacao > melhor.pontuacao:
            ajuste = f" (estimada em {_brl(c.valor)})" if diferenca else ""
            melhor = Conciliacao(
                "conta_fixa", c.transacao_id,
                f"Débito de {_brl(item.valor)} em {_dm(item.data)} = conta fixa {c.descricao} (vence {_dm(c.vencimento)}){ajuste}",
                pontuacao,
            )
    return melhor


def _renda(item: ItemExtrato, rendas: list[RendaEsperada], usados: set) -> Conciliacao | None:
    if item.valor <= 0:
        return None
    for r in rendas:
        if ("transacao", r.transacao_id) in usados:
            continue
        if abs(item.valor - r.valor) <= r.valor * Decimal("0.01") and abs((item.data - r.data).days) <= JANELA_DIAS_CONTA:
            return Conciliacao("renda", r.transacao_id, f"Crédito de {_brl(item.valor)} = {r.descricao} esperado em {_dm(r.data)}", 0.95)
    return None


def _parcela_ou_duplicado(item: ItemExtrato, ctx: Contexto, usados: set) -> Conciliacao | None:
    existentes = ctx.existentes_por_valor.get(centavos(abs(item.valor)), [])
    for e in existentes:
        if ("transacao", e.transacao_id) in usados:
            continue
        if item.parcela and e.parcela == item.parcela and e.estabelecimento == item.estabelecimento:
            return Conciliacao("parcela", e.transacao_id, f"Parcela {item.parcela[0]}/{item.parcela[1]} já lançada", 0.95)
    melhor = None
    for e in existentes:
        if ("transacao", e.transacao_id) in usados:
            continue
        dias = abs((item.data - e.data).days)
        parecido = e.estabelecimento == item.estabelecimento or similaridade(item.normalizada, e.descricao) >= 0.5
        if dias <= JANELA_DIAS_DUPLICADO and parecido:
            pontuacao = 0.9 - dias * 0.1
            if melhor is None or pontuacao > melhor.pontuacao:
                melhor = Conciliacao("duplicado", e.transacao_id, f"Já existe um lançamento igual em {_dm(e.data)}", pontuacao)
    return melhor


def conciliar(item: ItemExtrato, ctx: Contexto, usados: set) -> Conciliacao | None:
    """Melhor explicação para a linha, ou None se for um lançamento novo. `usados` evita casar dois itens com o mesmo alvo."""
    for regra in (
        lambda: _transferencia_interna(item, ctx),
        lambda: _acerto(item, ctx),
        lambda: _fatura(item, ctx, usados),
        lambda: _conta_fixa(item, ctx.contas, usados),
        lambda: _renda(item, ctx.rendas, usados),
        lambda: _parcela_ou_duplicado(item, ctx, usados),
    ):
        achou = regra()
        if achou:
            return achou
    return None
