from pydantic import model_validator
from pydantic_settings import BaseSettings

CHAVES_DE_EXEMPLO = {"troque-por-uma-chave-aleatoria-de-verdade", "changeme", "secret"}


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
    ambiente: str = "desenvolvimento"  # desenvolvimento | producao
    demo: bool = False  # demo pública: protege as contas @demo.dev de exclusão
    worker_embutido: bool = False  # hospedagem com um só serviço: roda o ciclo de lembretes dentro do app

    @model_validator(mode="after")
    def exigir_segredo_forte(self):
        # Em produção, falhar no boot é melhor que assinar tokens com uma chave adivinhável.
        if self.ambiente == "producao" and (len(self.secret_key) < 32 or self.secret_key in CHAVES_DE_EXEMPLO):
            raise ValueError("SECRET_KEY fraca: use pelo menos 32 caracteres aleatórios em produção")
        return self

    @property
    def push_ativo(self) -> bool:
        return bool(self.vapid_public_key and self.vapid_private_key)

    @property
    def lista_cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()  # DATABASE_URL e SECRET_KEY vêm do ambiente
