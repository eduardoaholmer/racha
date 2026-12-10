"""O que avisar e quando. Função pura: recebe o estado e devolve lembretes com chave estável.

A chave (`conta:123:D-3`) é o que torna o planejamento idempotente: o worker roda a cada
minuto e o banco ignora (`ON CONFLICT DO NOTHING`) o que já foi planejado.
"""
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from zoneinfo import ZoneInfo

FUSO = ZoneInfo("America/Sao_Paulo")
TOLERANCIA_ATRASO = timedelta(hours=12)  # não cria lembrete cujo horário passou há mais que isso


@dataclass(frozen=True)
class ContaParaAvisar:
    transacao_id: int
    descricao: str
    valor: Decimal
    vencimento: date


@dataclass(frozen=True)
class FaturaParaAvisar:
    cartao_id: int
    nome: str
    competencia: date
    valor: Decimal
    fechamento: date
    vencimento: date


@dataclass(frozen=True)
class AcertoParaAvisar:
    lar_id: int
    competencia: date
    valor: Decimal
    eu_devo: bool
    outra_pessoa: str


@dataclass(frozen=True)
class Preferencias:
    contas: bool = True
    dias_antes: int = 3
    faturas: bool = True
    acerto: bool = True
    hora: int = 9


@dataclass(frozen=True)
class LembretePlanejado:
    chave: str
    titulo: str
    corpo: str
    url: str
    agendado_para: datetime
    ref_tipo: str
    ref_id: int | None
    ref_data: date | None


def _brl(valor: Decimal) -> str:
    inteiro, dec = f"{abs(valor):,.2f}".split(".")
    return f"R$ {inteiro.replace(',', '.')},{dec}"


def _quando(dia: date, hora: int) -> datetime:
    return datetime.combine(dia, time(hour=hora), tzinfo=FUSO)


def _quanto_falta(dias: int) -> str:
    return "hoje" if dias == 0 else "amanhã" if dias == 1 else f"em {dias} dias"


def planejar(
    contas: list[ContaParaAvisar],
    faturas: list[FaturaParaAvisar],
    acertos: list[AcertoParaAvisar],
    prefs: Preferencias,
    agora: datetime,
) -> list[LembretePlanejado]:
    planejados: list[LembretePlanejado] = []

    def adicionar(lembrete: LembretePlanejado) -> None:
        if lembrete.agendado_para >= agora - TOLERANCIA_ATRASO:
            planejados.append(lembrete)

    if prefs.contas:
        for c in contas:
            for dias in sorted({prefs.dias_antes, 0}, reverse=True):
                adicionar(LembretePlanejado(
                    chave=f"conta:{c.transacao_id}:D-{dias}",
                    titulo=f"{c.descricao} vence {_quanto_falta(dias)}",
                    corpo=f"{_brl(c.valor)} · vencimento {c.vencimento:%d/%m}. Toque para marcar como paga.",
                    url=f"/contas-do-mes?mes={c.vencimento:%Y-%m}",
                    agendado_para=_quando(c.vencimento - timedelta(days=dias), prefs.hora),
                    ref_tipo="conta", ref_id=c.transacao_id, ref_data=c.vencimento,
                ))

    if prefs.faturas:
        for f in faturas:
            mes = f"{f.competencia:%Y-%m}"
            adicionar(LembretePlanejado(
                chave=f"fatura:{f.cartao_id}:{mes}:fecha",
                titulo=f"Fatura {f.nome} fecha amanhã",
                corpo=f"Até agora: {_brl(f.valor)}. Compras depois do fechamento vão para o mês seguinte.",
                url=f"/cartoes?mes={mes}",
                agendado_para=_quando(f.fechamento - timedelta(days=1), prefs.hora),
                ref_tipo="fatura", ref_id=f.cartao_id, ref_data=f.competencia,
            ))
            dias = prefs.dias_antes
            adicionar(LembretePlanejado(
                chave=f"fatura:{f.cartao_id}:{mes}:vence:D-{dias}",
                titulo=f"Fatura {f.nome} vence {_quanto_falta(dias)}",
                corpo=f"{_brl(f.valor)} · vencimento {f.vencimento:%d/%m}.",
                url=f"/cartoes?mes={mes}",
                agendado_para=_quando(f.vencimento - timedelta(days=dias), prefs.hora),
                ref_tipo="fatura", ref_id=f.cartao_id, ref_data=f.competencia,
            ))

    if prefs.acerto:
        for a in acertos:
            seguinte = (a.competencia.replace(day=28) + timedelta(days=4)).replace(day=1)
            texto = f"Você devolve {_brl(a.valor)} para {a.outra_pessoa}" if a.eu_devo else f"{a.outra_pessoa} te devolve {_brl(a.valor)}"
            adicionar(LembretePlanejado(
                chave=f"acerto:{a.lar_id}:{a.competencia:%Y-%m}",
                titulo=f"Acerto da casa de {a.competencia:%m/%Y}",
                corpo=f"{texto}. Marque como feito depois do Pix.",
                url=f"/?mes={a.competencia:%Y-%m}",
                agendado_para=_quando(seguinte, prefs.hora),
                ref_tipo="acerto", ref_id=a.lar_id, ref_data=a.competencia,
            ))
    return planejados
