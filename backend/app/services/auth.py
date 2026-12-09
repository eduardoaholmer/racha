from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import criar_access_token, hash_senha, verificar_senha
from app.models.usuario import Usuario
from app.repositories import usuario as usuarios
from app.schemas.token import Token
from app.schemas.usuario import UsuarioCreate
from app.services.erros import Conflito, CredenciaisInvalidas


def registrar(db: Session, dados: UsuarioCreate) -> Usuario:
    usuario = usuarios.criar_usuario(db, dados, hash_senha(dados.senha))
    try:
        db.commit()
    except IntegrityError as erro:
        db.rollback()
        if getattr(erro.orig, "pgcode", None) == "23505":
            raise Conflito("E-mail já cadastrado") from erro
        raise
    db.refresh(usuario)
    return usuario


def autenticar(db: Session, email: str, senha: str) -> Token:
    usuario = usuarios.get_usuario_by_email(db, email)
    if usuario is None or not verificar_senha(senha, usuario.senha_hash):
        raise CredenciaisInvalidas("E-mail ou senha incorretos")
    return Token(access_token=criar_access_token(usuario.id))
