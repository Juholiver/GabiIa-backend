# Dockerfile do backend Gabizinha AI (Fase 7)
# Imagem base segura, versão fixada, usuário não-root.

FROM python:3.12-slim

WORKDIR /app

# Instala dependências do sistema (necessário para asyncpg/psycopg)
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copia e instala dependências Python
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copia o código da aplicação
COPY . .

# Cria usuário não-root
RUN useradd --create-home --shell /bin/bash gabizinha && \
    chown -R gabizinha:gabizinha /app
USER gabizinha

# Roda migrações e inicia a API
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
