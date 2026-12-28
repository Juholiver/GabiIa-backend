# Dockerfile na raiz — para plataformas que constroem da raiz do repo (ex.: Render).
# Build context = raiz do repositório; a aplicação vive em backend/.
# O backend/Dockerfile continua para CI (GitHub Actions) e docker-compose.

FROM python:3.12-slim

WORKDIR /app

# Instala dependências de sistema necessárias para asyncpg
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copia e instala dependências Python
COPY backend/requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY backend/ .

# Cria usuário não-root
RUN useradd --create-home --shell /bin/bash gabizinha && \
    chown -R gabizinha:gabizinha /app
USER gabizinha

# Porta da aplicação (a Render injeta $PORT; fallback 8000)
EXPOSE 8000

# Roda migrations e inicia a API honrando $PORT da plataforma
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
