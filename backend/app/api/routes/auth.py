from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.deps import Sessao, UsuarioAtual
from app.models.usuario import Usuario
from app.schemas.token import Token
from app.schemas.usuario import UsuarioCreate, UsuarioResponse
from app.services import auth

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post("/register", response_model=UsuarioResponse, status_code=status.HTTP_201_CREATED)
def registrar(dados: UsuarioCreate, db: Sessao) -> Usuario:
    return auth.registrar(db, dados)


@router.post("/login", response_model=Token)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()], db: Sessao) -> Token:
    return auth.autenticar(db, form.username, form.password)


@router.get("/me", response_model=UsuarioResponse)
def me(usuario: UsuarioAtual) -> Usuario:
    return usuario
