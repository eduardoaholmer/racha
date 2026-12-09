import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.services.erros import (
    CategoriaInvalida,
    Conflito,
    CredenciaisInvalidas,
    NaoEncontrado,
    ValidacaoInvalida,
)

logger = logging.getLogger(__name__)

ERROS_APLICACAO = {
    CategoriaInvalida: (400, "invalid_category"),
    Conflito: (409, "conflict"),
    CredenciaisInvalidas: (401, "unauthorized"),
    NaoEncontrado: (404, "not_found"),
    ValidacaoInvalida: (422, "validation_error"),
}


def resposta_erro(
    status: int,
    codigo: str,
    mensagem: str,
    *,
    campos: list[dict] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    erro = {"code": codigo, "message": mensagem}
    if campos is not None:
        erro["fields"] = campos
    return JSONResponse(
        status_code=status,
        headers=headers,
        content={"detail": campos if campos is not None else mensagem, "error": erro},
    )


async def erro_aplicacao(_request: Request, erro: Exception) -> JSONResponse:
    status, codigo = ERROS_APLICACAO[type(erro)]
    headers = {"WWW-Authenticate": "Bearer"} if status == 401 else None
    return resposta_erro(status, codigo, str(erro), headers=headers)


async def erro_http(_request: Request, erro: HTTPException) -> JSONResponse:
    codigos = {401: "unauthorized", 404: "not_found", 503: "unavailable"}
    codigo = codigos.get(erro.status_code, "http_error")
    return resposta_erro(erro.status_code, codigo, str(erro.detail), headers=erro.headers)


async def erro_validacao(_request: Request, erro: RequestValidationError) -> JSONResponse:
    campos = [
        {"loc": item["loc"], "msg": item["msg"], "type": item["type"]}
        for item in erro.errors()
    ]
    return resposta_erro(422, "validation_error", "Revise os dados informados.", campos=campos)


async def erro_inesperado(request: Request, erro: Exception) -> JSONResponse:
    logger.error(
        "Falha em %s %s (%s)",
        request.method,
        request.url.path,
        type(erro).__name__,
    )
    return resposta_erro(500, "internal_error", "Erro interno do servidor.")


def registrar_handlers(app: FastAPI) -> None:
    for tipo in ERROS_APLICACAO:
        app.add_exception_handler(tipo, erro_aplicacao)
    app.add_exception_handler(HTTPException, erro_http)
    app.add_exception_handler(RequestValidationError, erro_validacao)
    app.add_exception_handler(Exception, erro_inesperado)
