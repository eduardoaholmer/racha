"""Motor de regras: condições → ações, extensível por registro.

Para criar um operador ou uma ação nova, registre uma função em `OPERADORES` ou `ACOES`.
Motor, pipeline e validação da API leem os mesmos registros, então nada mais muda.
"""
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from app.importacao.normalizacao import sem_acento


@dataclass(frozen=True)
class Fato:
    """O que uma regra enxerga de um lançamento (do extrato ou já gravado)."""

    descricao: str
    estabelecimento: str
    valor: Decimal  # positivo
    tipo: str  # DESPESA | RECEITA


@dataclass(frozen=True)
class Condicao:
    campo: str
    operador: str
    valor: str | list[str]


@dataclass(frozen=True)
class Acao:
    tipo: str
    valor: str | int | bool | None = None


@dataclass(frozen=True)
class Regra:
    id: int
    nome: str
    prioridade: int
    condicoes: tuple[Condicao, ...]
    acoes: tuple[Acao, ...]


@dataclass
class Resultado:
    categoria_id: int | None = None
    da_casa: bool | None = None
    pago_por: int | None = None
    descricao: str | None = None
    ignorar: bool = False
    regras: list[tuple[int, str]] = field(default_factory=list)  # (id, nome) das regras que contribuíram

    @property
    def algo(self) -> bool:
        return bool(self.regras)


def _texto(v: str) -> str:
    return sem_acento(str(v)).lower().strip()


def _numero(v) -> Decimal:
    try:
        return Decimal(str(v).replace(",", "."))
    except InvalidOperation as e:
        raise ValueError(f"número inválido: {v!r}") from e


# operador → (campos aceitos, função(valor_do_fato, valor_da_condição) → bool)
OPERADORES: dict[str, tuple[set[str], Callable]] = {
    "contem": ({"descricao", "estabelecimento"}, lambda f, c: _texto(c) in _texto(f)),
    "comeca_com": ({"descricao", "estabelecimento"}, lambda f, c: _texto(f).startswith(_texto(c))),
    "igual": ({"descricao", "estabelecimento", "tipo"}, lambda f, c: _texto(f) == _texto(c)),
    "maior_que": ({"valor"}, lambda f, c: f > _numero(c)),
    "menor_que": ({"valor"}, lambda f, c: f < _numero(c)),
    "entre": ({"valor"}, lambda f, c: _numero(c[0]) <= f <= _numero(c[1])),
}

# ação → (validador do valor, aplicador no Resultado)
ACOES: dict[str, tuple[Callable[[object], bool], Callable[[Resultado, object], None]]] = {
    "definir_categoria": (lambda v: isinstance(v, int), lambda r, v: setattr(r, "categoria_id", v)),
    "marcar_casa": (lambda v: isinstance(v, bool), lambda r, v: setattr(r, "da_casa", v)),
    "definir_pago_por": (lambda v: isinstance(v, int), lambda r, v: setattr(r, "pago_por", v)),
    "renomear": (lambda v: isinstance(v, str) and 2 <= len(v) <= 255, lambda r, v: setattr(r, "descricao", v)),
    "ignorar": (lambda v: v in (None, True), lambda r, v: setattr(r, "ignorar", True)),
}

_CAMPO_DA_ACAO = {"definir_categoria": "categoria_id", "marcar_casa": "da_casa", "definir_pago_por": "pago_por", "renomear": "descricao", "ignorar": "ignorar"}


def validar_condicao(c: Condicao) -> None:
    if c.operador not in OPERADORES:
        raise ValueError(f"operador desconhecido: {c.operador}")
    campos, _ = OPERADORES[c.operador]
    if c.campo not in campos:
        raise ValueError(f"o operador {c.operador} não se aplica ao campo {c.campo}")
    if c.operador == "entre":
        if not isinstance(c.valor, list) or len(c.valor) != 2:
            raise ValueError("'entre' precisa de dois valores")
        _numero(c.valor[0]), _numero(c.valor[1])
    elif c.campo == "valor":
        _numero(c.valor)
    elif not isinstance(c.valor, str) or not c.valor.strip():
        raise ValueError("condição sem valor")


def validar_acao(a: Acao) -> None:
    if a.tipo not in ACOES:
        raise ValueError(f"ação desconhecida: {a.tipo}")
    if not ACOES[a.tipo][0](a.valor):
        raise ValueError(f"valor inválido para {a.tipo}")


def casa(regra: Regra, fato: Fato) -> bool:
    for c in regra.condicoes:
        valor_fato = getattr(fato, c.campo)
        if not OPERADORES[c.operador][1](valor_fato, c.valor):
            return False
    return bool(regra.condicoes)


def aplicar(regras: list[Regra], fato: Fato) -> Resultado:
    """Primeira regra (por prioridade) que define cada tipo de ação vence; regras compatíveis se somam."""
    resultado = Resultado()
    definidos: set[str] = set()
    for regra in sorted(regras, key=lambda r: (-r.prioridade, r.id)):
        if not casa(regra, fato):
            continue
        contribuiu = False
        for acao in regra.acoes:
            campo = _CAMPO_DA_ACAO[acao.tipo]
            if campo in definidos:
                continue
            ACOES[acao.tipo][1](resultado, acao.valor)
            definidos.add(campo)
            contribuiu = True
        if contribuiu:
            resultado.regras.append((regra.id, regra.nome))
    return resultado
