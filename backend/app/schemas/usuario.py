from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator

from app.core.security import LIMITE_SENHA_BYTES


class UsuarioCreate(BaseModel):
    nome: str = Field(min_length=2, max_length=120)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)

    @field_validator("email")
    @classmethod
    def normalizar_email(cls, email: str) -> str:
        return email.lower()

    @field_validator("senha")
    @classmethod
    def validar_tamanho_em_bytes(cls, senha: str) -> str:
        if len(senha.encode("utf-8")) > LIMITE_SENHA_BYTES:
            raise ValueError("A senha deve ter no máximo 72 bytes em UTF-8.")
        return senha


class UsuarioResponse(BaseModel):
    id: int
    nome: str
    email: EmailStr
    created_at: datetime

    model_config = {"from_attributes": True}
