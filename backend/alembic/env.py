from __future__ import annotations

import sys
from logging.config import fileConfig
from pathlib import Path
from typing import Any

# Adiciona o diretório pai (backend/) ao PYTHONPATH para que o Alembic
# consiga importar o pacote 'app'.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import pool
from sqlalchemy.ext.asyncio import create_async_engine

from alembic import context
from app.core.config import settings

# Importa os modelos para que o Alembic detecte as tabelas
from app.database.models import Base

# Obtém o objeto de configuração do Alembic
config = context.config

# Interpreta o arquivo de configuração para logging do Python
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Define a URL do banco de dados a partir das settings da aplicação
config.set_main_option("sqlalchemy.url", settings.DATABASE_URL)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Executa migrations no modo 'offline' (sem conexão ativa).

    Gera apenas os comandos SQL sem executá-los. Útil para gerar scripts
    de deploy sem precisar de um banco de dados rodando.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Any) -> None:
    """Executa migrations com uma conexão ativa."""
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Executa migrations no modo 'online' (com conexão ao banco).

    Cria um engine assíncrono e executa as migrations contra o banco
    de dados configurado.
    """
    connectable = create_async_engine(
        settings.DATABASE_URL,
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    import asyncio

    asyncio.run(run_migrations_online())
