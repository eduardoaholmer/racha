"""Gera o par de chaves VAPID (P-256) para Web Push e imprime as linhas para o .env.

Uso: docker compose exec backend python -m scripts.gerar_vapid >> .env   (revise antes!)

A chave privada assina o JWT que prova ao serviço de push (FCM, Mozilla, Apple) que o envio
vem deste servidor. Nunca commite a privada; a pública vai para o navegador.
"""
import base64

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec


def b64url(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode()


def main() -> None:
    chave = ec.generate_private_key(ec.SECP256R1())
    privada = chave.private_bytes(serialization.Encoding.DER, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    publica = chave.public_key().public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)
    print(f"VAPID_PUBLIC_KEY={b64url(publica)}")
    print(f"VAPID_PRIVATE_KEY={b64url(privada)}")
    print("VAPID_SUBJECT=mailto:contato@exemplo.invalid")


if __name__ == "__main__":
    main()
