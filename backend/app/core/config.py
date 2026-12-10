from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    cors_origins: str = "http://localhost:5173"
    # Web Push (VAPID). Sem as chaves o recurso fica desligado. Gere com: python -m scripts.gerar_vapid
    vapid_public_key: str | None = None
    vapid_private_key: str | None = None
    vapid_subject: str = "mailto:contato@exemplo.invalid"
    url_publica: str = "http://localhost:5173"  # usada nos links das notificações e do calendário

    @property
    def push_ativo(self) -> bool:
        return bool(self.vapid_public_key and self.vapid_private_key)

    @property
    def lista_cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
