#!/bin/sh
# Produção: aplica migrações e sobe o servidor. Migração falhou → o container não sobe (e o healthcheck acusa).
set -e
alembic upgrade head
exec uvicorn app.producao:app --host 0.0.0.0 --port "${PORT:-8000}" --proxy-headers --forwarded-allow-ips="${FORWARDED_ALLOW_IPS:-127.0.0.1}" --no-server-header
