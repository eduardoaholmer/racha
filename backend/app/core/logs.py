"""Logs estruturados em JSON (uma linha por evento), prontos para qualquer agregador.

Regra de privacidade: só entram no log os campos da lista `CAMPOS_PERMITIDOS`. Descrição,
valor, e-mail ou conteúdo de extrato nunca são logados, mesmo que alguém passe em `extra`.
"""
import json
import logging
import sys
from datetime import UTC, datetime

CAMPOS_PERMITIDOS = {
    "lote", "perfil", "linhas", "status", "duracao_ms", "resultado", "planejados", "despachados",
    "intervalo_s", "metodo", "rota", "codigo", "usuario_id", "requisicao_id", "erro_tipo",
}


class FormatoJson(logging.Formatter):
    def format(self, registro: logging.LogRecord) -> str:
        dados: dict[str, object] = {
            "ts": datetime.fromtimestamp(registro.created, UTC).isoformat(timespec="milliseconds"),
            "nivel": registro.levelname,
            "logger": registro.name,
            "msg": registro.getMessage(),
        }
        for campo in CAMPOS_PERMITIDOS:
            if hasattr(registro, campo):
                dados[campo] = getattr(registro, campo)
        if registro.exc_info:
            dados["erro_tipo"] = registro.exc_info[0].__name__ if registro.exc_info[0] else None
            dados["stack"] = self.formatException(registro.exc_info)
        return json.dumps(dados, ensure_ascii=False, default=str)


def configurar_logs(nivel: int = logging.INFO) -> None:
    saida = logging.StreamHandler(sys.stdout)
    saida.setFormatter(FormatoJson())
    raiz = logging.getLogger()
    raiz.handlers[:] = [saida]
    raiz.setLevel(nivel)
    logging.getLogger("httpx").setLevel(logging.WARNING)  # loga URL completa, com query string
    logging.getLogger("uvicorn.access").disabled = True  # o middleware de requisições já registra, sem query string
