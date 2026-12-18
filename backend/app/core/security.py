from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings


def hash_senha(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


LIMITE_SENHA_BYTES = 72  # o bcrypt só considera os 72 primeiros bytes


def verificar_senha(senha: str, senha_hash: str) -> bool:
    # O cadastro já limita a senha; o login (formulário OAuth2) não, então a checagem fica aqui também:
    # senha maior que o limite é sempre errada, em vez de ser truncada em silêncio ou estourar no bcrypt.
    senha_bytes = senha.encode("utf-8")
    if len(senha_bytes) > LIMITE_SENHA_BYTES:
        return False
    return bcrypt.checkpw(senha_bytes, senha_hash.encode("utf-8"))


def criar_access_token(usuario_id: int) -> str:
    expira_em = datetime.now(UTC) + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {"sub": str(usuario_id), "exp": expira_em}
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


MAIOR_ID = 2_147_483_647  # INTEGER do Postgres


def decodificar_access_token(token: str) -> int | None:
    """Token válido só com assinatura, `exp` e `sub` presentes, e `sub` sendo um id plausível.

    Sem isso, um token assinado sem `exp` nunca expiraria, e um `sub` como "1e9" ou "-1" chegaria
    à consulta como erro 500 em vez de 401.
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm], options={"require": ["sub", "exp"]})
    except jwt.InvalidTokenError:
        return None
    sub = payload["sub"]
    if not isinstance(sub, str) or not sub.isascii() or not sub.isdecimal() or len(sub) > 10:
        return None
    usuario_id = int(sub)
    return usuario_id if 0 < usuario_id <= MAIOR_ID else None
