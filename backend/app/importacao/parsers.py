"""Leitura de extratos: OFX (1.x SGML e 2.x XML) e CSV por perfil de banco.

Todo parser devolve `ResultadoLeitura` com linhas brutas já com sinal padronizado:
valor negativo = saiu dinheiro, positivo = entrou. Linhas que não dá para ler viram
`LinhaBruta` com `erro` preenchido; o arquivo nunca é rejeitado por uma linha ruim.
"""
import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.importacao.normalizacao import sem_acento

LIMITE_BYTES = 2 * 1024 * 1024
LIMITE_LINHAS = 5000

BANCOS_OFX = {"0260": "nubank", "260": "nubank", "0077": "inter", "77": "inter", "0341": "itau", "341": "itau", "0001": "bb", "001": "bb"}


class ArquivoInvalido(ValueError):
    """O arquivo inteiro não pode ser lido (formato, tamanho, codificação)."""


@dataclass
class LinhaBruta:
    numero: int
    data: date | None = None
    valor: Decimal | None = None
    descricao: str = ""
    fitid: str | None = None
    erro: str | None = None
    bruto: str = ""


@dataclass
class ResultadoLeitura:
    formato: str  # "ofx" | "csv"
    perfil: str  # ex.: "ofx:nubank", "csv:nubank_conta"
    cartao: bool  # extrato de cartão de crédito?
    linhas: list[LinhaBruta] = field(default_factory=list)


# ---------- utilidades ----------

def decodificar(conteudo: bytes) -> str:
    if len(conteudo) > LIMITE_BYTES:
        raise ArquivoInvalido("Arquivo maior que 2 MB")
    if b"\x00" in conteudo:
        raise ArquivoInvalido("Arquivo binário não é extrato (OFX ou CSV)")
    for codificacao in ("utf-8-sig", "cp1252"):
        try:
            return conteudo.decode(codificacao)
        except UnicodeDecodeError:
            continue
    raise ArquivoInvalido("Codificação de texto desconhecida")


def ler_valor(texto: str) -> Decimal:
    """Aceita 1.234,56 · 1234.56 · -45,90 · R$ 10,00 · (10,00)."""
    t = texto.strip().replace("R$", "").replace(" ", "").replace(" ", "")
    negativo = t.startswith("(") and t.endswith(")")
    t = t.strip("()")
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
    elif "," in t:
        t = t.replace(",", ".")
    try:
        valor = Decimal(t)
    except InvalidOperation:
        raise ValueError(f"valor ilegível: {texto!r}") from None
    if not valor.is_finite():
        raise ValueError(f"valor ilegível: {texto!r}")
    return -valor if negativo else valor


def ler_data(texto: str, formatos: tuple[str, ...]) -> date:
    t = texto.strip()
    for fmt in formatos:
        try:
            return datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"data ilegível: {texto!r}")


# ---------- OFX ----------

_TAG_RE = re.compile(r"<(\w+)>([^<\r\n]*)")


def _campos_ofx(bloco: str) -> dict[str, str]:
    return {nome.upper(): valor.strip() for nome, valor in _TAG_RE.findall(bloco) if valor.strip()}


def ler_ofx(texto: str) -> ResultadoLeitura:
    if "<OFX>" not in texto.upper():
        raise ArquivoInvalido("OFX sem a marcação <OFX>")
    corpo = texto[texto.upper().index("<OFX>") :]
    cartao = "CREDITCARDMSGSRSV1" in corpo.upper()
    cabecalho = _campos_ofx(corpo[: corpo.upper().find("<STMTTRN>") if "<STMTTRN>" in corpo.upper() else len(corpo)])
    banco = BANCOS_OFX.get(cabecalho.get("BANKID", ""), (cabecalho.get("ORG") or "generico").lower())
    blocos = re.split(r"<STMTTRN>", corpo, flags=re.IGNORECASE)[1:]
    if len(blocos) > LIMITE_LINHAS:
        raise ArquivoInvalido(f"Mais de {LIMITE_LINHAS} lançamentos")
    linhas = []
    for i, bloco in enumerate(blocos, start=1):
        bloco = re.split(r"</STMTTRN>", bloco, flags=re.IGNORECASE)[0]
        campos = _campos_ofx(bloco)
        linha = LinhaBruta(numero=i, bruto=bloco.strip()[:500], fitid=campos.get("FITID"))
        try:
            linha.data = ler_data(campos.get("DTPOSTED", "")[:8], ("%Y%m%d",))
            linha.valor = ler_valor(campos.get("TRNAMT", ""))
            linha.descricao = (campos.get("MEMO") or campos.get("NAME") or "").strip()
            if not linha.descricao:
                raise ValueError("lançamento sem descrição")
        except ValueError as erro:
            linha.erro = str(erro)
        linhas.append(linha)
    return ResultadoLeitura(formato="ofx", perfil=f"ofx:{banco}", cartao=cartao, linhas=linhas)


# ---------- CSV por perfil ----------

@dataclass(frozen=True)
class PerfilCsv:
    nome: str
    colunas_assinatura: tuple[str, ...]  # nomes normalizados que precisam existir no cabeçalho
    col_data: str
    col_valor: str
    col_descricao: tuple[str, ...]  # concatenadas se houver mais de uma
    formatos_data: tuple[str, ...]
    gasto_positivo: bool = False  # fatura de cartão: valor positivo é gasto
    cartao: bool = False
    col_id: str | None = None


PERFIS_CSV = [
    PerfilCsv("nubank_conta", ("data", "valor", "identificador", "descricao"), "data", "valor", ("descricao",), ("%d/%m/%Y",), col_id="identificador"),
    PerfilCsv("nubank_cartao", ("date", "title", "amount"), "date", "amount", ("title",), ("%Y-%m-%d",), gasto_positivo=True, cartao=True),
    PerfilCsv("inter_conta", ("data lancamento", "historico", "descricao", "valor"), "data lancamento", "valor", ("historico", "descricao"), ("%d/%m/%Y",)),
    PerfilCsv("generico", ("data", "descricao", "valor"), "data", "valor", ("descricao",), ("%d/%m/%Y", "%Y-%m-%d", "%d/%m/%y")),
]


def _normalizar_coluna(nome: str) -> str:
    return re.sub(r"\s+", " ", sem_acento(nome).strip().lower())


def _escolher_perfil(colunas: list[str]) -> PerfilCsv | None:
    """O perfil mais específico (mais colunas de assinatura) que casa com o cabeçalho."""
    presentes = set(colunas)
    candidatos = [p for p in PERFIS_CSV if set(p.colunas_assinatura) <= presentes]
    return max(candidatos, key=lambda p: len(p.colunas_assinatura), default=None)


def ler_csv(texto: str) -> ResultadoLeitura:
    linhas_texto = [l for l in texto.splitlines() if l.strip()]
    if not linhas_texto:
        raise ArquivoInvalido("CSV vazio")
    if len(linhas_texto) - 1 > LIMITE_LINHAS:
        raise ArquivoInvalido(f"Mais de {LIMITE_LINHAS} lançamentos")
    try:
        separador = csv.Sniffer().sniff(linhas_texto[0], delimiters=",;\t").delimiter
    except csv.Error:
        separador = ";" if linhas_texto[0].count(";") > linhas_texto[0].count(",") else ","
    leitor = csv.reader(io.StringIO("\n".join(linhas_texto)), delimiter=separador)
    cabecalho = [_normalizar_coluna(c) for c in next(leitor)]
    perfil = _escolher_perfil(cabecalho)
    if perfil is None:
        raise ArquivoInvalido("Cabeçalho de CSV não reconhecido (esperado data, descrição e valor)")
    idx = {nome: i for i, nome in enumerate(cabecalho)}
    linhas = []
    for numero, campos in enumerate(leitor, start=1):
        linha = LinhaBruta(numero=numero, bruto=separador.join(campos)[:500])
        try:
            if len(campos) < len(cabecalho):
                raise ValueError("linha com colunas faltando")
            linha.data = ler_data(campos[idx[perfil.col_data]], perfil.formatos_data)
            valor = ler_valor(campos[idx[perfil.col_valor]])
            linha.valor = -valor if perfil.gasto_positivo else valor
            linha.descricao = " ".join(campos[idx[c]].strip() for c in perfil.col_descricao if campos[idx[c]].strip())
            if not linha.descricao:
                raise ValueError("lançamento sem descrição")
            if perfil.col_id:
                linha.fitid = campos[idx[perfil.col_id]].strip() or None
        except ValueError as erro:
            linha.erro = str(erro)
        linhas.append(linha)
    return ResultadoLeitura(formato="csv", perfil=f"csv:{perfil.nome}", cartao=perfil.cartao, linhas=linhas)


def ler_extrato(nome_arquivo: str, conteudo: bytes) -> ResultadoLeitura:
    """Escolhe o parser pelo conteúdo (não só pela extensão, que o usuário pode trocar)."""
    texto = decodificar(conteudo)
    if "<OFX>" in texto.upper() or nome_arquivo.lower().endswith(".ofx"):
        return ler_ofx(texto)
    return ler_csv(texto)
