# Imagem de produção: front compilado + API num só container, usuário sem privilégios.
# docker build -t racha .

FROM node:22-slim AS front
WORKDIR /front
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
ENV VITE_API_URL=/api
RUN npm run build

FROM python:3.12-slim AS app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app
COPY backend/requirements.txt .
RUN pip install -r requirements.txt && useradd --create-home --uid 10001 racha
COPY backend/ ./
COPY --from=front /front/dist /app/static
RUN chmod +x scripts/iniciar.sh && rm -rf tests
USER racha
ENV AMBIENTE=producao
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/pronto', timeout=4).status == 200 else 1)"
CMD ["./scripts/iniciar.sh"]
