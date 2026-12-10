"""Automações ligadas ao banco: regras do escopo, sugestões, orçamentos, fechamento e assinaturas."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.automacoes.motor import Acao, Condicao, Fato, Regra, aplicar, casa
from app.core.tipos import obrigatorio
from app.crud.escopo import Escopo, escopo_de, filtro_visivel
from app.crud.painel import divisao_do_mes, itens_a_pagar, saldo_previsto_do_mes
from app.importacao.assinaturas import Ocorrencia, detectar_assinaturas
from app.models.automacao import ExecucaoAutomacao, Fechamento, Orcamento, RegraAutomacao, SugestaoDispensada
from app.models.categoria import Categoria
from app.models.enums import PapelCategoria, TipoTransacao
from app.models.importacao import Importacao, ImportacaoItem
from app.models.notificacao import Lembrete
from app.models.recorrencia import Recorrencia
from app.models.transacao import Transacao
from app.models.usuario import Usuario
from app.services.datas import competencia_de, somar_meses, ultimo_dia
from app.services.dinheiro import ZERO, centavos, percentual

MIN_OCORRENCIAS_SUGESTAO = 3


# ---------- regras ----------

def para_regra(r: RegraAutomacao) -> Regra:
    return Regra(
        id=r.id, nome=r.nome, prioridade=r.prioridade,
        condicoes=tuple(Condicao(c["campo"], c["operador"], c["valor"]) for c in r.condicoes),
        acoes=tuple(Acao(a["tipo"], a.get("valor")) for a in r.acoes),
    )


def regras_do_escopo(db: Session, escopo: Escopo) -> list[Regra]:
    linhas = db.query(RegraAutomacao).filter(filtro_visivel(RegraAutomacao, escopo), RegraAutomacao.ativa.is_(True)).all()
    return [para_regra(r) for r in linhas]


def contar_execucoes(db: Session, usos: Counter, agora: datetime) -> None:
    for regra_id, n in usos.items():
        db.query(RegraAutomacao).filter_by(id=regra_id).update(
            {RegraAutomacao.execucoes: RegraAutomacao.execucoes + n, RegraAutomacao.ultima_execucao: agora}
        )


def registrar(db: Session, usuario_id: int, tipo: str, descricao: str, chave: str | None = None) -> bool:
    """Grava no histórico. Com `chave`, é idempotente: devolve False se já tinha acontecido."""
    resultado = db.execute(
        insert(ExecucaoAutomacao)
        .values(usuario_id=usuario_id, tipo=tipo, chave=chave, descricao=descricao[:255])
        .on_conflict_do_nothing(constraint="uq_execucao_chave")
    )
    return bool(resultado.rowcount)


def aplicar_regra_existentes(db: Session, escopo: Escopo, regra: RegraAutomacao) -> int:
    """Aplica uma regra às transações já gravadas (visíveis, não geradas por conta fixa)."""
    motor = [para_regra(regra)]
    alteradas = 0
    for t in db.query(Transacao).filter(filtro_visivel(Transacao, escopo), Transacao.pulada.is_(False), Transacao.recorrencia_id.is_(None)):
        r = aplicar(motor, Fato(t.descricao, t.estabelecimento or "", t.valor, t.tipo.value))
        if not r.algo or r.ignorar:
            continue
        mudou = False
        if r.categoria_id and r.categoria_id != t.categoria_id:
            t.categoria_id, mudou = r.categoria_id, True
        if r.da_casa is not None and (t.lar_id is not None) != r.da_casa and escopo.lar_id:
            t.lar_id, mudou = (escopo.lar_id if r.da_casa else None), True
        if r.descricao and r.descricao != t.descricao:
            t.descricao, mudou = r.descricao, True
        alteradas += mudou
    agora = datetime.now(UTC)
    regra.execucoes += alteradas
    regra.ultima_execucao = agora
    registrar(db, escopo.usuario_id, "regra", f"Regra “{regra.nome}” aplicada em {alteradas} lançamentos existentes")
    db.commit()
    return alteradas


# ---------- sugestões ----------

@dataclass(frozen=True)
class SugestaoRegra:
    estabelecimento: str
    exemplo: str
    categoria_id: int
    categoria: str
    ocorrencias: int


def sugerir_regras(db: Session, escopo: Escopo) -> list[SugestaoRegra]:
    """Estabelecimento com ≥ 3 lançamentos, 100% numa categoria e sem regra que já o cubra."""
    linhas = (
        db.query(Transacao.estabelecimento, Transacao.descricao, Transacao.valor, Transacao.tipo, Transacao.categoria_id, Categoria.nome)
        .join(Categoria, Categoria.id == Transacao.categoria_id)
        .filter(
            filtro_visivel(Transacao, escopo), Transacao.pulada.is_(False), Transacao.recorrencia_id.is_(None),
            Transacao.estabelecimento.isnot(None),
            Transacao.parcela_num.is_(None),  # 6 parcelas de um notebook são uma compra, não um padrão
        )
        .all()
    )
    por_estab: dict[str, list] = defaultdict(list)
    for linha in linhas:
        por_estab[linha.estabelecimento].append(linha)
    dispensadas = {e for (e,) in db.query(SugestaoDispensada.estabelecimento).filter_by(usuario_id=escopo.usuario_id)}
    regras = regras_do_escopo(db, escopo)
    sugestoes = []
    for estab, grupo in por_estab.items():
        categorias = {g.categoria_id for g in grupo}
        if len(grupo) < MIN_OCORRENCIAS_SUGESTAO or len(categorias) != 1 or estab in dispensadas:
            continue
        exemplo = grupo[-1]
        fato = Fato(exemplo.descricao, estab, exemplo.valor, exemplo.tipo.value)
        if any(casa(r, fato) for r in regras):
            continue
        sugestoes.append(SugestaoRegra(estab, exemplo.descricao, exemplo.categoria_id, exemplo.nome, len(grupo)))
    return sorted(sugestoes, key=lambda s: -s.ocorrencias)[:10]


# ---------- orçamentos ----------

@dataclass(frozen=True)
class ProgressoOrcamento:
    orcamento: Orcamento
    categoria: str
    gasto: Decimal
    pct: Decimal
    estado: str  # ok | atencao | estourado


def progresso_orcamentos(db: Session, escopo: Escopo, comp: date) -> list[ProgressoOrcamento]:
    orcamentos = db.query(Orcamento, Categoria.nome).join(Categoria).filter(filtro_visivel(Orcamento, escopo)).all()
    resultado = []
    for orc, nome in orcamentos:
        gasto = db.query(func.coalesce(func.sum(Transacao.valor), 0)).filter(
            filtro_visivel(Transacao, escopo), Transacao.categoria_id == orc.categoria_id,
            Transacao.tipo == TipoTransacao.DESPESA, Transacao.competencia == comp, Transacao.pulada.is_(False),
        ).scalar()
        pct = percentual(gasto, orc.valor_mensal)
        estado = "estourado" if pct >= 100 else "atencao" if pct >= orc.alerta_pct else "ok"
        resultado.append(ProgressoOrcamento(orc, nome, centavos(gasto), pct, estado))
    return sorted(resultado, key=lambda p: -p.pct)


def verificar_orcamentos(db: Session, agora: datetime) -> int:
    """Para o worker: um aviso por limiar (alerta e 100%) por orçamento por mês, para cada membro que vê o orçamento."""
    comp = competencia_de(agora.date())
    novos = 0
    for orc in db.query(Orcamento).filter(Orcamento.ativo.is_(True)):
        escopo = escopo_de(db, orc.usuario_id)
        progresso = next((p for p in progresso_orcamentos(db, escopo, comp) if p.orcamento.id == orc.id), None)
        if progresso is None:
            continue
        destinatarios = list(escopo.membros) if orc.lar_id else [orc.usuario_id]
        for limiar in sorted({orc.alerta_pct, 100}):
            if progresso.pct < limiar:
                continue
            chave = f"orcamento:{orc.id}:{comp:%Y-%m}:{limiar}"
            titulo = f"{progresso.categoria}: orçamento {'estourado' if limiar == 100 else f'em {limiar}%'}"
            corpo = f"Gasto de R$ {progresso.gasto:,.2f} de R$ {orc.valor_mensal:,.2f} no mês.".replace(",", "X").replace(".", ",").replace("X", ".")
            for usuario_id in destinatarios:
                if registrar(db, usuario_id, "orcamento", titulo, chave):
                    novos += 1
                    db.execute(insert(Lembrete).values(
                        usuario_id=usuario_id, chave=chave, titulo=titulo, corpo=corpo, url=f"/automacoes?mes={comp:%Y-%m}",
                        ref_tipo="orcamento", ref_id=orc.id, agendado_para=agora,
                    ).on_conflict_do_nothing(constraint="uq_lembrete_usuario_chave"))
    db.commit()
    return novos


# ---------- fechamento do mês ----------

@dataclass(frozen=True)
class Checklist:
    competencia: date
    contas_em_aberto: int
    valor_em_aberto: Decimal
    para_revisar: int
    acerto_pendente: Decimal | None
    acerto_eu_devo: bool
    sobra: Decimal
    fechamento: Fechamento | None


def checklist(db: Session, escopo: Escopo, usuario: Usuario, comp: date) -> Checklist:
    abertos = [i for i in itens_a_pagar(db, escopo, comp, date.today()) if i.status != "pago"]
    revisar = (
        db.query(func.count(ImportacaoItem.id)).join(Importacao)
        .filter(Importacao.usuario_id == escopo.usuario_id, ImportacaoItem.status == "revisar").scalar()
    )
    acerto, eu_devo = None, False
    if escopo.lar_id and escopo.parceiro_id:
        resultado, _, _ = divisao_do_mes(db, escopo, comp)
        if resultado.pendente:
            de, _, acerto = resultado.pendente
            eu_devo = de == escopo.usuario_id
    sobra = saldo_previsto_do_mes(db, escopo, usuario.orcamento_dia_a_dia, comp).sobra
    feito = db.query(Fechamento).filter_by(usuario_id=escopo.usuario_id, competencia=comp).first()
    return Checklist(comp, len(abertos), sum((i.valor for i in abertos), ZERO), revisar, acerto, eu_devo, sobra, feito)


class ErroAutomacao(ValueError):
    pass


def fechar_mes(db: Session, escopo: Escopo, usuario: Usuario, comp: date, valor_reserva: Decimal, categoria_id: int | None) -> tuple[Fechamento, bool]:
    """Fecha o mês uma vez só. Devolve (fechamento, criado_agora). Mover para a reserva vira despesa paga em categoria RESERVA."""
    existente = db.query(Fechamento).filter_by(usuario_id=escopo.usuario_id, competencia=comp).first()
    if existente:
        return existente, False
    sobra = saldo_previsto_do_mes(db, escopo, usuario.orcamento_dia_a_dia, comp).sobra
    transacao = None
    if valor_reserva > 0:
        if valor_reserva > max(sobra, ZERO):
            raise ErroAutomacao("Não dá para guardar mais do que sobrou no mês")
        categoria = db.query(Categoria).filter(Categoria.id == categoria_id, filtro_visivel(Categoria, escopo)).first()
        if categoria is None or categoria.papel != PapelCategoria.RESERVA or categoria.tipo != TipoTransacao.DESPESA:
            raise ErroAutomacao("Escolha uma categoria de despesa marcada como Reserva")
        dia = min(date.today(), ultimo_dia(comp))
        transacao = Transacao(
            tipo=TipoTransacao.DESPESA, descricao=f"Reserva do fechamento de {comp:%m/%Y}", estabelecimento="reserva",
            valor=centavos(valor_reserva), data=dia, competencia=comp, pago_em=dia, categoria_id=categoria.id,
            usuario_id=escopo.usuario_id, lar_id=categoria.lar_id, pago_por=escopo.usuario_id,
        )
        db.add(transacao)
        db.flush()
    fechamento = Fechamento(usuario_id=escopo.usuario_id, competencia=comp, sobra=sobra, valor_reserva=centavos(valor_reserva),
                            transacao_id=transacao.id if transacao else None)
    db.add(fechamento)
    try:
        registrar(db, escopo.usuario_id, "fechamento", f"Mês {comp:%m/%Y} fechado; R$ {valor_reserva:.2f} para a reserva", f"fechamento:{comp:%Y-%m}")
        db.commit()
    except IntegrityError:  # duplo clique concorrente: o outro venceu, nada foi movido duas vezes
        db.rollback()
        return db.query(Fechamento).filter_by(usuario_id=escopo.usuario_id, competencia=comp).one(), False
    db.refresh(fechamento)
    return fechamento, True


# ---------- assinatura → conta fixa ----------

def assinatura_para_conta_fixa(db: Session, escopo: Escopo, estabelecimento: str) -> Recorrencia:
    hoje = date.today()
    transacoes = db.query(Transacao).filter(
        filtro_visivel(Transacao, escopo), Transacao.estabelecimento == estabelecimento, Transacao.tipo == TipoTransacao.DESPESA,
        Transacao.pulada.is_(False), Transacao.recorrencia_id.is_(None), Transacao.parcela_num.is_(None),
        Transacao.data >= hoje - timedelta(days=400),
    ).all()
    detectadas = detectar_assinaturas([Ocorrencia(t.estabelecimento or estabelecimento, t.descricao, t.data, t.valor) for t in transacoes], hoje)
    if not detectadas:
        raise ErroAutomacao("Não encontramos uma cobrança mensal recorrente para este estabelecimento")
    if not registrar(db, escopo.usuario_id, "assinatura", f"Assinatura {estabelecimento} virou conta fixa", f"assinatura:{estabelecimento}"):
        db.rollback()
        raise ErroAutomacao("Esta assinatura já virou conta fixa")
    assinatura = detectadas[0]
    categoria_id = Counter(t.categoria_id for t in transacoes).most_common(1)[0][0]
    cartao_id = Counter(t.cartao_id for t in transacoes).most_common(1)[0][0]
    categoria = obrigatorio(db.get(Categoria, categoria_id), "categoria")
    rec = Recorrencia(
        descricao=assinatura.nome[:255], valor_previsto=assinatura.valor_mensal, tipo=TipoTransacao.DESPESA,
        categoria_id=categoria_id, dia_vencimento=assinatura.ultima_cobranca.day,
        inicio=somar_meses(competencia_de(assinatura.ultima_cobranca), 1),  # o mês da última cobrança já está lançado
        usuario_id=escopo.usuario_id, lar_id=categoria.lar_id, cartao_id=cartao_id, estimado=False, destaque=False, ativa=True,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec
