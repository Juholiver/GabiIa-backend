"""Dependências injetáveis da API.

Fornece dependências como sessão de banco de dados e nome da aplicação.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import AsyncSessionLocal


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Fornece uma sessão assíncrona do banco de dados para injeção nas rotas."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def get_app_name() -> str:
    """Retorna o nome da aplicação (placeholder para dependências futuras)."""
    return "gabizinha-ai-backend"


AppNameDep = Annotated[str, Depends(get_app_name)]
DBSessionDep = Annotated[AsyncSession, Depends(get_db)]
