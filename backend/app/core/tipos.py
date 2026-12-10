"""Pequenos utilitários de tipo."""
from typing import TypeVar

T = TypeVar("T")


def obrigatorio(valor: T | None, o_que: str) -> T:
    """Para o que o modelo garante, mas o tipo não sabe (FK existente, linha de extrato já validada).

    Se a garantia quebrar, falha alto com o nome do dado, em vez de um AttributeError em `None` adiante.
    """
    if valor is None:
        raise LookupError(f"{o_que} ausente")
    return valor
