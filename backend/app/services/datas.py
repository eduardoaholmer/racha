import re
from calendar import monthrange
from datetime import date

_MES = re.compile(r"^(\d{4})-(\d{2})$")


def parse_mes(texto: str) -> date:
    """Converte "AAAA-MM" no primeiro dia do mês."""
    m = _MES.match(texto or "")
    if not m or not 1 <= int(m.group(2)) <= 12:
        raise ValueError(f"Mês inválido: {texto!r} (use AAAA-MM)")
    return date(int(m.group(1)), int(m.group(2)), 1)


def formatar_mes(comp: date) -> str:
    return f"{comp.year:04d}-{comp.month:02d}"


def competencia_de(d: date) -> date:
    return d.replace(day=1)


def somar_meses(comp: date, n: int) -> date:
    total = comp.year * 12 + (comp.month - 1) + n
    return date(total // 12, total % 12 + 1, 1)


def ultimo_dia(comp: date) -> date:
    return comp.replace(day=monthrange(comp.year, comp.month)[1])


def dia_no_mes(comp: date, dia: int) -> date:
    """Data do `dia` no mês de `comp`, limitada ao último dia do mês."""
    return comp.replace(day=min(dia, monthrange(comp.year, comp.month)[1]))


def competencia_da_compra(d: date, dia_fechamento: int) -> date:
    """Compra até o fechamento cai na fatura do mês; depois, na do mês seguinte."""
    comp = competencia_de(d)
    if d <= dia_no_mes(comp, dia_fechamento):
        return comp
    return somar_meses(comp, 1)


def fechamento_da_fatura(comp: date, dia_fechamento: int) -> date:
    return dia_no_mes(comp, dia_fechamento)


def vencimento_da_fatura(comp: date, dia_fechamento: int, dia_vencimento: int) -> date:
    """A fatura vence no mês da competência, ou no seguinte se o vencimento não vier depois do fechamento."""
    mes = comp if dia_vencimento > dia_fechamento else somar_meses(comp, 1)
    return dia_no_mes(mes, dia_vencimento)
