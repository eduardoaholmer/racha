from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings
from sqlalchemy import URL


class Settings(BaseSettings):
    database_url: str | None = Field(default=None, repr=False)
    postgres_user: str = ""
    postgres_password: str = Field(default="", repr=False)
    postgres_db: str = ""
    postgres_host: str = "db"
    secret_key: str = Field(repr=False)
    algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0)
    cors_origins: str = "http://localhost:5173"
    demo_enabled: bool = False

    @field_validator("secret_key")
    @classmethod
    def validar_chave(cls, chave: str) -> str:
        if len(chave.strip().encode("utf-8")) < 32 or chave == "troque-por-uma-chave-aleatoria-de-verdade":
            raise ValueError("Gere uma SECRET_KEY própria com pelo menos 32 bytes.")
        return chave

    @model_validator(mode="after")
    def validar_banco(self):
        if not self.database_url and not all(
            (self.postgres_user, self.postgres_password, self.postgres_db)
        ):
            raise ValueError("Defina DATABASE_URL ou os dados de conexão do PostgreSQL.")
        return self

    @property
    def conexao_banco(self) -> URL | str:
        if self.database_url:
            return self.database_url
        return URL.create(
            "postgresql",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=5432,
            database=self.postgres_db,
        )

    @property
    def origens_permitidas(self) -> list[str]:
        return [origem.strip() for origem in self.cors_origins.split(",") if origem.strip()]


settings = Settings()
