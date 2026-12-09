"""Normalização de descrições bancárias: texto limpo, chave do estabelecimento e parcela."""
import hashlib
import re
import unicodedata
from datetime import date
from decimal import Decimal

# Ruído comum no começo das descrições de extrato brasileiro.
_PREFIXOS = [
    r"compra (com )?cartao( de debito| de credito)?",
    r"compra no (debito|credito)",
    r"pagamento (de )?boleto",
    r"pagto( de)? (titulo|boleto)",
    r"pix (enviado|recebido|transf\w*)",
    r"transferencia (enviada|recebida)( pelo pix)?",
    r"ted (enviada|recebida)?",
    r"debito automatico",
    r"deb\.? autom\.?",
    r"compra",
    r"pag",  # "PAG*LOJA" (o * já virou espaço)
    r"pg",
]
_PREFIXO_RE = re.compile(r"^(?:" + "|".join(_PREFIXOS) + r")\b[\s\-:*]*")
_PARCELA_RE = re.compile(
    r"\b(?:parc(?:ela)?\.?\s*)?(\d{1,2})\s*(?:/|de)\s*(\d{1,2})\b(?!\s*/)",
)
_DATA_RE = re.compile(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b")
_NUMEROS_LONGOS_RE = re.compile(r"\b\d{4,}\b")
_NAO_ALFANUM_RE = re.compile(r"[^a-z0-9 ]+")
_ESPACOS_RE = re.compile(r"\s+")

# Palavras que não identificam o estabelecimento.
_VAZIAS = {
    "de", "da", "do", "das", "dos", "e", "em", "para", "com", "sa", "s", "a", "ltda", "me", "eireli",
    "br", "bra", "brasil", "sao", "paulo", "rio", "rj", "sp", "mg", "bh", "poa", "comercio", "servicos",
    "lj", "loja", "filial", "com", "www", "online",
}


# Palavras de ramo: sozinhas não identificam o lugar ("clinica" pode ser médica ou veterinária).
_RAMOS = {
    "posto", "auto", "farmacia", "drogaria", "padaria", "restaurante", "lanchonete", "supermercado", "mercado",
    "atacadao", "hortifruti", "clinica", "consultorio", "laboratorio", "hospital", "academia", "escola", "livraria",
    "papelaria", "pet", "petshop", "estacionamento", "cafeteria", "churrascaria", "emporio", "loja", "casa",
}


def sem_acento(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")


def detectar_parcela(descricao: str) -> tuple[int, int] | None:
    """`PARC 03/10`, `03/10`, `PARCELA 3 DE 10` → (3, 10). Datas como 05/12/2026 não contam."""
    texto = sem_acento(descricao).lower()
    texto = re.sub(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", " ", texto)
    for m in _PARCELA_RE.finditer(texto):
        n, total = int(m.group(1)), int(m.group(2))
        tem_marcador = "parc" in texto[max(0, m.start() - 9) : m.start() + 6]
        if 1 <= n <= total <= 48 and total >= 2 and (tem_marcador or n <= 12):
            return n, total
    return None


def normalizar_descricao(descricao: str) -> str:
    texto = sem_acento(descricao).lower().strip()
    texto = _PARCELA_RE.sub(" ", texto)
    texto = re.sub(r"\bparc(ela)?\b\.?", " ", texto)
    texto = _DATA_RE.sub(" ", texto)
    texto = texto.replace("*", " ")
    texto = _NAO_ALFANUM_RE.sub(" ", texto)
    texto = _ESPACOS_RE.sub(" ", texto).strip()
    anterior = None
    while anterior != texto:  # remove prefixos encadeados ("compra cartao pag* ...")
        anterior = texto
        texto = _PREFIXO_RE.sub("", texto).strip()
    texto = _NUMEROS_LONGOS_RE.sub(" ", texto)
    return _ESPACOS_RE.sub(" ", texto).strip()


def tokens(descricao_normalizada: str) -> list[str]:
    return [t for t in descricao_normalizada.split() if t not in _VAZIAS and not t.isdigit() and len(t) > 1]


def chave_estabelecimento(descricao_normalizada: str) -> str:
    """Primeiro termo significativo; o segundo entra se o primeiro for curto ou genérico."""
    ts = tokens(descricao_normalizada)
    if not ts:
        return descricao_normalizada[:40] or "desconhecido"
    if len(ts) > 1 and (len(ts[0]) <= 3 or ts[0] in _RAMOS):
        return f"{ts[0]} {ts[1]}"
    return ts[0]


def similaridade(a: str, b: str) -> float:
    """Coeficiente de sobreposição: |A∩B| / min(|A|, |B|) entre tokens significativos.

    Melhor que Jaccard quando uma descrição é a versão curta da outra ("condominio" vs
    "condominio edificio exemplo" → 1,0; Jaccard daria 0,33 e perderia a duplicata).
    """
    ta, tb = set(tokens(a)), set(tokens(b))
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / min(len(ta), len(tb))


def hash_dedup(usuario_id: int, conta: str, data: date, valor: Decimal, descricao_normalizada: str, ocorrencia: int, fitid: str | None) -> str:
    """Identidade estável de uma linha de extrato.

    Com FITID (OFX), usa o identificador do próprio banco. Sem ele, combina os campos com o número
    da ocorrência: duas compras idênticas no mesmo dia continuam sendo duas.
    """
    if fitid:
        base = f"{usuario_id}|{conta}|fitid|{fitid}"
    else:
        base = f"{usuario_id}|{conta}|{data.isoformat()}|{valor:.2f}|{descricao_normalizada}|{ocorrencia}"
    return hashlib.sha256(base.encode()).hexdigest()
