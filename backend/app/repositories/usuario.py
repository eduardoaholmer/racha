from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.usuario import Usuario
from app.schemas.usuario import UsuarioCreate


def get_usuario_by_email(db: Session, email: str) -> Usuario | None:
    return (
        db.query(Usuario)
        .filter(func.lower(Usuario.email) == email.strip().lower())
        .order_by(Usuario.id)
        .first()
    )


def get_usuario_by_id(db: Session, usuario_id: int) -> Usuario | None:
    return db.get(Usuario, usuario_id)


def criar_usuario(db: Session, dados: UsuarioCreate, senha_hash: str) -> Usuario:
    usuario = Usuario(nome=dados.nome, email=dados.email, senha_hash=senha_hash)
    db.add(usuario)
    return usuario
