"""Rotas de conversas (Fase 7).

Endpoints para listar, obter e deletar conversas de um usuário.
Isolamento por usuário via header X-User-ID.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.database.repositories.conversation import ConversationRepository
from app.services.conversation import ConversationService

router = APIRouter(tags=["conversations"])


def _get_user_id(x_user_id: str | None = Header(default=None)) -> str:
    """Extrai o ID do usuário do header X-User-ID.

    Em desenvolvimento, usa 'dev-user' como padrão quando não há autenticação.
    A autenticação real será implementada na Fase 9.
    """
    return x_user_id or "dev-user"


def _get_conversation_service(
    session: AsyncSession = Depends(get_db),
) -> ConversationService:
    repo = ConversationRepository(session)
    return ConversationService(repo)


@router.get(
    "/conversations",
    summary="Listar conversas do usuário",
    description="Retorna as conversas do usuário, ordenadas por atualização.",
)
async def list_conversations(
    service: ConversationService = Depends(_get_conversation_service),
    user_id: str = Depends(_get_user_id),
    limit: int = 50,
) -> list[dict]:
    """Lista conversas do usuário autenticado."""
    return await service.list_user_conversations(user_id, limit)


@router.get(
    "/conversations/{conversation_id}",
    summary="Obter mensagens de uma conversa",
    description="Retorna as mensagens de uma conversa específica do usuário.",
)
async def get_conversation(
    conversation_id: str,
    service: ConversationService = Depends(_get_conversation_service),
    user_id: str = Depends(_get_user_id),
) -> dict:
    """Obtém mensagens de uma conversa."""
    messages = await service.get_conversation_messages(conversation_id, user_id)
    if messages is None:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
    return {"conversation_id": conversation_id, "messages": messages}


@router.delete(
    "/conversations/{conversation_id}",
    summary="Deletar uma conversa",
    description="Remove uma conversa e suas mensagens do usuário.",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_conversation(
    conversation_id: str,
    service: ConversationService = Depends(_get_conversation_service),
    user_id: str = Depends(_get_user_id),
) -> None:
    """Deleta uma conversa do usuário."""
    deleted = await service.delete_user_conversation(conversation_id, user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversa não encontrada")
