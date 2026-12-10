from decimal import ROUND_HALF_UP, Decimal

CENTAVO = Decimal("0.01")
ZERO = Decimal("0.00")


def centavos(valor) -> Decimal:
    return Decimal(str(valor)).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def dividir_em_parcelas(total: Decimal, n: int) -> list[Decimal]:
    """Divide em `n` parcelas iguais em centavos; o resto vai para a primeira."""
    total = centavos(total)
    base = (total / n).quantize(CENTAVO, rounding="ROUND_DOWN")
    parcelas = [base] * n
    parcelas[0] = total - base * (n - 1)
    return parcelas


def percentual(parte, total) -> Decimal:
    total = Decimal(str(total))
    if total == 0:
        return Decimal("0.0")
    return (Decimal(str(parte)) * 100 / total).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
