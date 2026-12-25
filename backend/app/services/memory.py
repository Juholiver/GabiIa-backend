"""Serviço de memórias (Fase 7).

Coordena repositórios e expõe operações de negócio para memórias.
Memórias são explícitas e editáveis — não salvam automaticamente
informações sensíveis.
"""

from __future__ import annotations

from app.database.repositories.memory import MemoryRepository


class MemoryService:
    """Serviço de memórias."""

    def __init__(self, repo: MemoryRepository) -> None:
        self._repo = repo

    async def list_user_memories(self, user_id: str, limit: int = 100) -> list[dict]:
        """Lista memórias do usuário como dicionários."""
        memories = await self._repo.list_memories(user_id, limit)
        return [
            {
                "id": m.id,
                "key": m.key,
                "value": m.value,
                "created_at": m.created_at.isoformat() if m.created_at else None,
                "updated_at": m.updated_at.isoformat() if m.updated_at else None,
            }
            for m in memories
        ]

    async def get_user_memory(self, memory_id: str, user_id: str) -> dict | None:
        """Retorna uma memória específica do usuário."""
        memory = await self._repo.get_memory(memory_id, user_id)
        if memory is None:
            return None
        return {
            "id": memory.id,
            "key": memory.key,
            "value": memory.value,
            "created_at": memory.created_at.isoformat() if memory.created_at else None,
            "updated_at": memory.updated_at.isoformat() if memory.updated_at else None,
        }

    async def upsert_user_memory(
        self,
        user_id: str,
        key: str,
        value: str,
    ) -> dict:
        """Cria ou atualiza uma memória (upsert por chave)."""
        memory = await self._repo.create_or_update_memory(user_id, key, value)
        return {
            "id": memory.id,
            "key": memory.key,
            "value": memory.value,
            "created_at": memory.created_at.isoformat() if memory.created_at else None,
            "updated_at": memory.updated_at.isoformat() if memory.updated_at else None,
        }

    async def delete_user_memory(self, memory_id: str, user_id: str) -> bool:
        """Remove uma memória do usuário."""
        return await self._repo.delete_memory(memory_id, user_id)
