import enum


class TipoTransacao(str, enum.Enum):
    RECEITA = "RECEITA"
    DESPESA = "DESPESA"


class RegraDivisao(str, enum.Enum):
    METADE = "METADE"
    PROPORCIONAL_RENDA = "PROPORCIONAL_RENDA"


class PapelCategoria(str, enum.Enum):
    NENHUM = "NENHUM"
    MORADIA = "MORADIA"
    RESERVA = "RESERVA"
