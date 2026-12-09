from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel


class CategoriaSugerida(BaseModel):
    id: int
    nome: str
    icone: str | None

    model_config = {"from_attributes": True}


class ImportacaoItemResponse(BaseModel):
    id: int
    importacao_id: int
    linha: int
    data: date | None
    valor: Decimal | None
    descricao_original: str
    estabelecimento: str
    parcela_num: int | None
    parcela_total: int | None
    status: str
    motivo: str | None
    categoria_sugerida: CategoriaSugerida | None
    confianca: Decimal | None
    origem_sugestao: str | None
    conciliacao_tipo: str | None
    transacao_id: int | None

    model_config = {"from_attributes": True}


class ImportacaoResumo(BaseModel):
    id: int
    arquivo_nome: str
    formato: str
    perfil: str
    cartao_id: int | None
    status: str
    linhas_lidas: int
    lancadas: int
    conciliadas: int
    duplicadas: int
    invalidas: int
    ignoradas: int
    para_revisar: int
    duracao_ms: int
    created_at: datetime
    ja_existia: bool = False

    model_config = {"from_attributes": True}


class ImportacaoDetalhe(ImportacaoResumo):
    itens: list[ImportacaoItemResponse]


class ConfirmarItem(BaseModel):
    categoria_id: int
    da_casa: bool = False


class AssinaturaResponse(BaseModel):
    estabelecimento: str
    nome: str
    valor_mensal: Decimal
    meses: int
    ultima_cobranca: date
    proxima_estimada: date
    ativa: bool


class Assinaturas(BaseModel):
    total_mensal: Decimal
    ativas: int
    itens: list[AssinaturaResponse]
