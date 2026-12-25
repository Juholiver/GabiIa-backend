"""Repositório de memórias (Fase 7).

Encapsula consultas SQL relacionadas a memórias explícitas do usuário.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Memory


class MemoryRepository:
    """Repositório de memórias."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_memories(self, user_id: str, limit: int = 100) -> list[Memory]:
        """Lista memórias do usuário."""
        result = await self._session.execute(
            select(Memory).where(Memory.user_id == user_id).order_by(Memory.updated_at.desc()).limit(limit)
        )
        return list(result.scalars().all())

    async def get_memory(self, memory_id: str, user_id: str) -> Memory | None:
        """Retorna uma memória específica do usuário."""
        result = await self._session.execute(select(Memory).where(Memory.id == memory_id, Memory.user_id == user_id))
        return result.scalar_one_or_none()

    async def get_memory_by_key(self, user_id: str, key: str) -> Memory | None:
        """Retorna uma memória pelo chave (única por usuário)."""
        result = await self._session.execute(select(Memory).where(Memory.user_id == user_id, Memory.key == key))
        return result.scalar_one_or_none()

    async def create_or_update_memory(
        self,
        user_id: str,
        key: str,
        value: str,
    ) -> Memory:
        """Cria ou atualiza uma memória (upsert por chave única)."""
        existing = await self.get_memory_by_key(user_id, key)
        if existing is not None:
            existing.value = value
            await self._session.commit()
            await self._session.refresh(existing)
            return existing

        memory = Memory(user_id=user_id, key=key, value=value)
        self._session.add(memory)
        await self._session.commit()
        await self._session.refresh(memory)
        return memory

    async def delete_memory(self, memory_id: str, user_id: str) -> bool:
        """Remove uma memória do usuário. Retorna True se removeu algo."""
        memory = await self.get_memory(memory_id, user_id)
        if memory is None:
            return False
        await self._session.delete(memory)
        await self._session.commit()
        return True
