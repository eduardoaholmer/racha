"""Gerador mínimo de iCalendar (RFC 5545) para assinatura em Google Agenda, Apple Calendar e Outlook.

Escrito à mão (~50 linhas) em vez de uma biblioteca: o formato que precisamos é pequeno e as
regras que quebram integrações estão todas aqui e testadas — escape de texto, dobra de linhas
em 75 octetos (não caracteres!), CRLF e UID estável para a agenda atualizar em vez de duplicar.
"""
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta

DOMINIO_UID = "racha.app"


@dataclass(frozen=True)
class Evento:
    uid: str
    dia: date
    titulo: str
    descricao: str = ""
    url: str | None = None


def escapar(texto: str) -> str:
    """TEXT do RFC 5545 §3.3.11: barra invertida, ponto e vírgula, vírgula e quebra de linha."""
    return texto.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")


def dobrar(linha: str) -> str:
    """Linhas de no máximo 75 octetos; continuação começa com espaço. Nunca corta um caractere UTF-8 ao meio."""
    partes: list[str] = []
    atual, tamanho = "", 0
    for ch in linha:
        n = len(ch.encode("utf-8"))
        limite = 75 if not partes else 74  # a continuação já gasta 1 octeto com o espaço
        if tamanho + n > limite:
            partes.append(atual)
            atual, tamanho = ch, n
        else:
            atual += ch
            tamanho += n
    partes.append(atual)
    return "\r\n ".join(partes)


def gerar(nome_calendario: str, eventos: list[Evento], agora: datetime | None = None) -> str:
    carimbo = (agora or datetime.now(UTC)).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    linhas = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Racha//Financas a dois//PT-BR",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        f"X-WR-CALNAME:{escapar(nome_calendario)}",
        "X-WR-TIMEZONE:America/Sao_Paulo",
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H",
        "X-PUBLISHED-TTL:PT6H",
    ]
    for e in eventos:
        linhas += [
            "BEGIN:VEVENT",
            f"UID:{e.uid}@{DOMINIO_UID}",
            f"DTSTAMP:{carimbo}",
            f"DTSTART;VALUE=DATE:{e.dia:%Y%m%d}",
            f"DTEND;VALUE=DATE:{e.dia + timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{escapar(e.titulo)}",
            "TRANSP:TRANSPARENT",  # não marca a pessoa como ocupada
        ]
        if e.descricao:
            linhas.append(f"DESCRIPTION:{escapar(e.descricao)}")
        if e.url:
            linhas.append(f"URL:{e.url}")
        linhas.append("END:VEVENT")
    linhas.append("END:VCALENDAR")
    return "\r\n".join(dobrar(linha) for linha in linhas) + "\r\n"
