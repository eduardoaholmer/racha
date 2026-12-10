"""Uma função por intenção. Entidades viram PARÂMETROS de consultas fixas; nada do texto vira SQL."""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.assistente.entidades import Entidades, _mes
from app.automacoes.servico import progresso_orcamentos
from app.crud.assinaturas import assinaturas_do_escopo
from app.crud.carregar import renda_do_mes
from app.crud.escopo import Escopo, filtro_visivel
from app.crud.fatura import fatura_do_mes
from app.crud.painel import divisao_do_mes, itens_a_pagar, saldo_previsto_do_mes
from app.models.cartao import Cartao
from app.models.categoria import Categoria
from app.models.enums import PapelCategoria, TipoTransacao
from app.models.transacao import Transacao
from app.models.usuario import Usuario
from app.services.dinheiro import ZERO, centavos, percentual
from app.services.recorrencias import gerar_meses


@dataclass
class Resposta:
    texto: str
    dados: list[dict] = field(default_factory=list)  # linhas {rotulo, valor, detalhe}
    sugestoes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Quem:
    usuario: Usuario
    escopo: Escopo
    nome_parceiro: str | None


def brl(v) -> str:
    inteiro, dec = f"{abs(Decimal(v)):,.2f}".split(".")
    return f"{'−' if Decimal(v) < 0 else ''}R$ {inteiro.replace(',', '.')},{dec}"


def _sujeito(ents: Entidades, quem: Quem, verbo_eu: str, verbo_nos: str) -> str:
    if ents.pessoa == "eu":
        return f"Você {verbo_eu}"
    if ents.pessoa == "parceiro":
        return f"{quem.nome_parceiro or 'A outra pessoa'} {verbo_eu} (só contas da casa)"
    if ents.pessoa == "casa":
        return f"A casa {verbo_eu}"
    return f"Vocês {verbo_nos}" if quem.escopo.lar_id else f"Você {verbo_eu}"


def _base(db: Session, quem: Quem, ents: Entidades, tipo: TipoTransacao):
    """Lançamentos visíveis do período, já filtrados por alvo, pessoa e valores."""
    p = ents.periodo
    gerar_meses(db, quem.escopo, p.competencias)
    q = db.query(Transacao).filter(filtro_visivel(Transacao, quem.escopo), Transacao.pulada.is_(False), Transacao.tipo == tipo)
    # Mês inteiro → competência (compra no cartão conta no mês da fatura); recorte menor → data do lançamento.
    usar_competencia = p.mes_inteiro or (len(p.competencias) > 1 and p.inicio.day == 1)
    q = q.filter(Transacao.competencia.in_(p.competencias)) if usar_competencia else q.filter(Transacao.data.between(p.inicio, p.fim))
    if ents.alvo and ents.alvo.tipo == "categoria":
        q = q.filter(Transacao.categoria_id == ents.alvo.id)
    elif ents.alvo and ents.alvo.tipo == "papel":
        q = q.join(Categoria, Categoria.id == Transacao.categoria_id).filter(Categoria.papel == PapelCategoria.MORADIA)
    elif ents.alvo:
        q = q.filter(Transacao.estabelecimento == ents.alvo.nome)
    if ents.pessoa == "eu":
        q = q.filter(Transacao.pago_por == quem.usuario.id)
    elif ents.pessoa == "parceiro":
        q = q.filter(Transacao.lar_id.isnot(None), Transacao.pago_por == quem.escopo.parceiro_id)
    elif ents.pessoa == "casa":
        q = q.filter(Transacao.lar_id.isnot(None))
    if ents.valor_min is not None:
        q = q.filter(Transacao.valor > ents.valor_min)
    if ents.valor_max is not None:
        q = q.filter(Transacao.valor < ents.valor_max)
    return q


def _alvo_txt(ents: Entidades) -> str:
    return f" com {ents.alvo.nome}" if ents.alvo else ""


def gasto_total(db, quem: Quem, ents: Entidades) -> Resposta:
    itens = _base(db, quem, ents, TipoTransacao.DESPESA).order_by(Transacao.valor.desc()).all()
    total = sum((t.valor for t in itens), ZERO)
    if not itens:
        return Resposta(f"Não encontrei gastos{_alvo_txt(ents)} em {ents.periodo.rotulo}.", sugestoes=["E no mês passado?"])
    texto = f"{_sujeito(ents, quem, 'gastou', 'gastaram')} {brl(total)}{_alvo_txt(ents)} em {ents.periodo.rotulo} ({len(itens)} lançamentos)."
    dados = [{"rotulo": t.descricao, "valor": str(t.valor), "detalhe": f"{t.data:%d/%m}"} for t in itens[:5]]
    return Resposta(texto, dados, ["E no mês passado?", "Onde gastamos mais?"])


def gastos_por_categoria(db, quem: Quem, ents: Entidades) -> Resposta:
    ids = [t.id for t in _base(db, quem, ents.com(alvo=None), TipoTransacao.DESPESA).with_entities(Transacao.id)]
    if not ids:
        return Resposta(f"Sem gastos em {ents.periodo.rotulo}.")
    linhas = (
        db.query(Categoria.nome, func.sum(Transacao.valor)).join(Transacao, Transacao.categoria_id == Categoria.id)
        .filter(Transacao.id.in_(ids)).group_by(Categoria.nome).order_by(func.sum(Transacao.valor).desc()).all()
    )
    total = sum((v for _, v in linhas), ZERO)
    nome, maior = linhas[0]
    texto = f"Em {ents.periodo.rotulo}, a maior fatia foi {nome}: {brl(maior)} ({percentual(maior, total):.0f}% de {brl(total)})."
    dados = [{"rotulo": n, "valor": str(centavos(v)), "detalhe": f"{percentual(v, total):.0f}%"} for n, v in linhas[:8]]
    return Resposta(texto, dados, [f"Quanto gastamos com {nome.lower()}?", "Quais foram os maiores gastos?"])


def maiores_gastos(db, quem: Quem, ents: Entidades) -> Resposta:
    n = ents.limite or 5
    itens = _base(db, quem, ents, TipoTransacao.DESPESA).order_by(Transacao.valor.desc()).limit(n).all()
    if not itens:
        return Resposta(f"Nenhum gasto{_alvo_txt(ents)} em {ents.periodo.rotulo}.")
    texto = f"Os {len(itens)} maiores gastos{_alvo_txt(ents)} em {ents.periodo.rotulo}; o maior foi {itens[0].descricao} ({brl(itens[0].valor)})."
    dados = [{"rotulo": t.descricao, "valor": str(t.valor), "detalhe": f"{t.data:%d/%m}"} for t in itens]
    return Resposta(texto, dados, ["Onde gastamos mais?"])


def receita_total(db, quem: Quem, ents: Entidades) -> Resposta:
    comps = ents.periodo.competencias
    if ents.pessoa == "parceiro" and quem.escopo.parceiro_id:
        total = sum((renda_do_mes(db, quem.escopo.parceiro_id, c) for c in comps), ZERO)
        return Resposta(f"A renda de {quem.nome_parceiro} em {ents.periodo.rotulo} foi {brl(total)}. Só o total é compartilhado, para a divisão.")
    gerar_meses(db, quem.escopo, comps)
    total = sum((renda_do_mes(db, quem.usuario.id, c) for c in comps), ZERO)
    return Resposta(f"Entraram {brl(total)} para você em {ents.periodo.rotulo}.", sugestoes=["Quanto vai sobrar?"])


def saldo_previsto(db, quem: Quem, ents: Entidades) -> Resposta:
    comp = ents.periodo.competencias[0]
    gerar_meses(db, quem.escopo, [comp])
    s = saldo_previsto_do_mes(db, quem.escopo, quem.usuario.orcamento_dia_a_dia, comp)
    if s.salario == 0:
        return Resposta("Ainda não tem renda cadastrada nesse mês, então não dá para prever a sobra. Cadastre o salário em Nossa renda.")
    situacao = f"sobram {brl(s.sobra)} ({s.pct_sobra:.0f}% da renda)" if s.sobra >= 0 else f"faltam {brl(-s.sobra)}"
    texto = f"Em {ents.periodo.rotulo}, depois de pagar tudo, {situacao}."
    dados = [
        {"rotulo": "Renda", "valor": str(s.salario), "detalhe": ""},
        {"rotulo": "Sua parte da casa", "valor": str(-s.casa), "detalhe": f"{s.pct_casa:.0f}%"},
        {"rotulo": "Contas pessoais", "valor": str(-s.pessoais), "detalhe": f"{s.pct_pessoais:.0f}%"},
        {"rotulo": "Dia a dia", "valor": str(-s.dia_a_dia), "detalhe": f"{s.pct_dia_a_dia:.0f}%"},
    ]
    return Resposta(texto, dados, ["O que ainda falta pagar?"])


def contas_a_pagar(db, quem: Quem, ents: Entidades) -> Resposta:
    p = ents.periodo
    gerar_meses(db, quem.escopo, p.competencias)
    hoje = date.today()
    itens = [i for c in p.competencias for i in itens_a_pagar(db, quem.escopo, c, hoje) if i.status != "pago"]
    if not p.mes_inteiro:
        itens = [i for i in itens if p.inicio <= i.vencimento <= p.fim]
    if not itens:
        return Resposta(f"Nada em aberto para {p.rotulo}. Tudo pago.")
    atrasadas = [i for i in itens if i.status == "atrasado"]
    total = sum((i.valor for i in itens), ZERO)
    aviso = f" {len(atrasadas)} já {'venceu' if len(atrasadas) == 1 else 'venceram'}." if atrasadas else ""
    texto = f"Falta pagar {brl(total)} em {len(itens)} {'conta' if len(itens) == 1 else 'contas'} ({p.rotulo}).{aviso}"
    dados = [{"rotulo": i.descricao, "valor": str(i.valor), "detalhe": f"{'atrasada · ' if i.status == 'atrasado' else ''}vence {i.vencimento:%d/%m}"} for i in itens[:8]]
    return Resposta(texto, dados, ["Quanto vai sobrar?"])


def divisao(db, quem: Quem, ents: Entidades) -> Resposta:
    if not quem.escopo.parceiro_id:
        return Resposta("Você ainda não divide a casa com ninguém no Racha. Convide em Nossa casa.")
    comp = ents.periodo.competencias[0]
    gerar_meses(db, quem.escopo, [comp])
    r, _, _ = divisao_do_mes(db, quem.escopo, comp)
    eu, outro = quem.escopo.usuario_id, quem.escopo.parceiro_id
    nome = quem.nome_parceiro or "a outra pessoa"
    base = f"Em {ents.periodo.rotulo}, as contas da casa somam {brl(r.total)}: você pagou {brl(r.pago[eu])} e {nome}, {brl(r.pago[outro])}."
    if not r.pendente:
        acerto = " Está tudo acertado."
    else:
        de, _, valor = r.pendente
        acerto = f" {nome.title()} te devolve {brl(valor)} no Pix." if de == outro else f" Você devolve {brl(valor)} para {nome}."
    return Resposta(base + acerto, sugestoes=["Quem pagou o quê?" if r.total else "Como funciona a divisão?"])


def fatura(db, quem: Quem, ents: Entidades) -> Resposta:
    comp = ents.periodo.competencias[0]
    gerar_meses(db, quem.escopo, [comp])
    cartoes = db.query(Cartao).filter(filtro_visivel(Cartao, quem.escopo)).all()
    if not cartoes:
        return Resposta("Nenhum cartão cadastrado. Cadastre em Cartões.")
    hoje = date.today()
    faturas = [(c, fatura_do_mes(db, c, comp, hoje)) for c in cartoes]
    total = sum((f.valor for _, f in faturas), ZERO)
    dados = [{"rotulo": c.nome, "valor": str(f.valor), "detalhe": f"{f.status} · vence {f.vencimento:%d/%m}"} for c, f in faturas]
    return Resposta(f"A fatura de {ents.periodo.rotulo} soma {brl(total)} em {len(cartoes)} {'cartão' if len(cartoes) == 1 else 'cartões'}.", dados)


def comparar_meses(db, quem: Quem, ents: Entidades) -> Resposta:
    atual = ents.periodo if ents.periodo.mes_inteiro else _mes(date.today().year, date.today().month)
    total_mes = (atual.inicio.year * 12 + atual.inicio.month - 2)
    anterior = _mes(total_mes // 12, total_mes % 12 + 1)
    valores = []
    for p in (atual, anterior):
        itens = _base(db, quem, ents.com(periodo=p), TipoTransacao.DESPESA).with_entities(func.coalesce(func.sum(Transacao.valor), 0)).scalar()
        valores.append(Decimal(itens))
    v_atual, v_ant = valores
    if v_ant == 0:
        return Resposta(f"{atual.rotulo.capitalize()}: {brl(v_atual)}{_alvo_txt(ents)}. Não há gastos em {anterior.rotulo} para comparar.")
    delta = percentual(v_atual - v_ant, v_ant)
    rumo = "a mais" if v_atual > v_ant else "a menos"
    texto = f"{atual.rotulo.capitalize()}: {brl(v_atual)}{_alvo_txt(ents)}, {abs(delta):.0f}% {rumo} que {anterior.rotulo} ({brl(v_ant)})."
    dados = [{"rotulo": atual.rotulo, "valor": str(v_atual), "detalhe": ""}, {"rotulo": anterior.rotulo, "valor": str(v_ant), "detalhe": ""}]
    return Resposta(texto, dados, ["Onde gastamos mais?"])


def assinaturas(db, quem: Quem, ents: Entidades) -> Resposta:
    ativas = [a for a in assinaturas_do_escopo(db, quem.escopo, date.today()) if a.ativa]
    if not ativas:
        return Resposta("Não encontrei cobranças recorrentes no histórico (precisa de pelo menos 3 meses de lançamentos).")
    total = sum((a.valor_mensal for a in ativas), ZERO)
    dados = [{"rotulo": a.nome, "valor": str(a.valor_mensal), "detalhe": f"{a.meses} meses · próxima ~{a.proxima_estimada:%d/%m}"} for a in ativas]
    return Resposta(f"Encontrei {len(ativas)} {'assinatura' if len(ativas) == 1 else 'assinaturas'} somando {brl(total)} por mês.", dados)


def orcamento(db, quem: Quem, ents: Entidades) -> Resposta:
    comp = ents.periodo.competencias[0]
    lista = progresso_orcamentos(db, quem.escopo, comp)
    if ents.alvo and ents.alvo.tipo == "categoria":
        lista = [p for p in lista if p.orcamento.categoria_id == ents.alvo.id]
    if not lista:
        return Resposta(f"Nenhum orçamento{_alvo_txt(ents)} definido. Crie em Automações → Orçamentos.")
    estourados = [p for p in lista if p.estado == "estourado"]
    texto = (
        f"{len(estourados)} {'orçamento estourado' if len(estourados) == 1 else 'orçamentos estourados'} em {ents.periodo.rotulo}."
        if estourados else f"Todos os orçamentos dentro do limite em {ents.periodo.rotulo}."
    )
    if len(lista) == 1:
        p = lista[0]
        resta = p.orcamento.valor_mensal - p.gasto
        texto = f"{p.categoria}: {brl(p.gasto)} de {brl(p.orcamento.valor_mensal)} ({p.pct:.0f}%). " + (f"Ainda cabem {brl(resta)}." if resta > 0 else f"Passou {brl(-resta)} do limite.")
    dados = [{"rotulo": p.categoria, "valor": str(p.gasto), "detalhe": f"{p.pct:.0f}% de {brl(p.orcamento.valor_mensal)}"} for p in lista]
    return Resposta(texto, dados)


def reserva(db, quem: Quem, ents: Entidades) -> Resposta:
    linhas = (
        db.query(Transacao.tipo, func.sum(Transacao.valor)).join(Categoria, Categoria.id == Transacao.categoria_id)
        .filter(filtro_visivel(Transacao, quem.escopo), Categoria.papel == PapelCategoria.RESERVA, Transacao.pago_em.isnot(None), Transacao.pulada.is_(False))
        .group_by(Transacao.tipo).all()
    )
    totais = dict(linhas)
    guardado = totais.get(TipoTransacao.DESPESA, ZERO) - totais.get(TipoTransacao.RECEITA, ZERO)
    return Resposta(f"Vocês têm {brl(guardado)} guardados na reserva (aportes pagos menos resgates).", sugestoes=["Como funciona a reserva?"])


CONSULTAS = {
    "gasto_total": gasto_total, "gastos_por_categoria": gastos_por_categoria, "maiores_gastos": maiores_gastos,
    "receita_total": receita_total, "saldo_previsto": saldo_previsto, "contas_a_pagar": contas_a_pagar, "divisao": divisao,
    "fatura": fatura, "comparar_meses": comparar_meses, "assinaturas": assinaturas, "orcamento": orcamento, "reserva": reserva,
}
