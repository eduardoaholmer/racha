"""Detecção de assinaturas e cobranças recorrentes no histórico."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from statistics import mean

MIN_MESES = 3
INTERVALO_MIN, INTERVALO_MAX = 25, 35
VARIACAO_MAX = 0.15
DIAS_PARA_INATIVA = 45


@dataclass(frozen=True)
class Ocorrencia:
    estabelecimento: str
    descricao: str
    data: date
    valor: Decimal  # positivo


@dataclass(frozen=True)
class Assinatura:
    estabelecimento: str
    nome: str
    valor_mensal: Decimal
    meses: int
    ultima_cobranca: date
    proxima_estimada: date
    ativa: bool


def detectar_assinaturas(ocorrencias: list[Ocorrencia], hoje: date) -> list[Assinatura]:
    """Mesmo estabelecimento, ≥ 3 meses distintos, intervalo médio de 25 a 35 dias e valor estável (±15%)."""
    por_estab: dict[str, list[Ocorrencia]] = defaultdict(list)
    for o in ocorrencias:
        por_estab[o.estabelecimento].append(o)
    encontradas = []
    for estab, lista in por_estab.items():
        # Uma cobrança por mês (a mais recente), para compras avulsas no mesmo lugar não confundirem.
        por_mes: dict[tuple[int, int], Ocorrencia] = {}
        for o in sorted(lista, key=lambda x: x.data):
            por_mes[(o.data.year, o.data.month)] = o
        serie = sorted(por_mes.values(), key=lambda x: x.data)
        if len(serie) < MIN_MESES:
            continue
        intervalos = [(b.data - a.data).days for a, b in zip(serie, serie[1:], strict=False)]
        valores = [float(o.valor) for o in serie]
        media = mean(valores)
        if not INTERVALO_MIN <= mean(intervalos) <= INTERVALO_MAX or media == 0:
            continue
        if (max(valores) - min(valores)) / media > VARIACAO_MAX:
            continue
        ultima = serie[-1]
        encontradas.append(Assinatura(
            estabelecimento=estab,
            nome=ultima.descricao,
            valor_mensal=ultima.valor,
            meses=len(serie),
            ultima_cobranca=ultima.data,
            proxima_estimada=ultima.data + timedelta(days=round(mean(intervalos))),
            ativa=(hoje - ultima.data).days <= DIAS_PARA_INATIVA,
        ))
    return sorted(encontradas, key=lambda a: (not a.ativa, -a.valor_mensal))
