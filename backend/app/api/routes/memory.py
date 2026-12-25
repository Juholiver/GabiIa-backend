"""Rotas de memórias (Fase 7).

Endpoints para consultar e apagar memórias do usuário.
Memórias são explícitas e editáveis.
Exige autenticação JWT.
"""

from __future__ import annotations


from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.auth.dependencies import get_current_user
from app.database.repositories.memory import MemoryRepository
from app.services.memory import MemoryService

router = APIRouter(tags=["memory"])


def _get_memory_service(session: AsyncSession = Depends(get_db)) -> MemoryService:
    repo = MemoryRepository(session)
    return MemoryService(repo)


@router.get(
    "/memory",
    summary="Listar memórias do usuário",
    description="Retorna as memórias explícitas e editáveis do usuário.",
)
async def list_memories(
    service: MemoryService = Depends(_get_memory_service),
    user_id: str = Depends(get_current_user),
    limit: int = 100,
) -> list[dict]:
    """Lista memórias do usuário."""
    return await service.list_user_memories(user_id, limit)


@router.get(
    "/memory/{memory_id}",
    summary="Obter uma memória",
    description="Retorna uma memória específica do usuário.",
)
async def get_memory(
    memory_id: str,
    service: MemoryService = Depends(_get_memory_service),
    user_id: str = Depends(get_current_user),
) -> dict:
    """Obtém uma memória específica."""
    memory = await service.get_user_memory(memory_id, user_id)
    if memory is None:
        raise HTTPException(status_code=404, detail="Memória não encontrada")
    return memory


@router.post(
    "/memory",
    summary="Criar ou atualizar uma memória",
    description="Cria ou atualiza uma memória explícita do usuário (upsert por chave).",
    status_code=status.HTTP_201_CREATED,
)
async def upsert_memory(
    key: str,
    value: str,
    service: MemoryService = Depends(_get_memory_service),
    user_id: str = Depends(get_current_user),
) -> dict:
    """Cria ou atualiza uma memória."""
    return await service.upsert_user_memory(user_id, key, value)


@router.delete(
    "/memory/{memory_id}",
    summary="Deletar uma memória",
    description="Remove uma memória do usuário.",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_memory(
    memory_id: str,
    service: MemoryService = Depends(_get_memory_service),
    user_id: str = Depends(get_current_user),
) -> None:
    """Deleta uma memória do usuário."""
    deleted = await service.delete_user_memory(memory_id, user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Memória não encontrada")
