"""Serviço de conversas (Fase 7).

Coordena repositórios e expõe operações de negócio para conversas.
Não contém SQL diretamente.
"""

from __future__ import annotations

from typing import Any

from app.database.repositories.conversation import ConversationRepository


class ConversationService:
    """Serviço de conversas."""

    def __init__(self, repo: ConversationRepository) -> None:
        self._repo = repo

    async def get_or_create_conversation(
        self,
        user_id: str,
        conversation_id: str | None = None,
        title: str | None = None,
    ) -> tuple[str, Any]:
        """Retorna uma conversa existente ou cria uma nova.

        Returns:
            Tupla (conversation_id, conversation_object).
        """
        if conversation_id is not None:
            existing = await self._repo.get_conversation(conversation_id, user_id)
            if existing is not None:
                return conversation_id, existing

        conversation = await self._repo.create_conversation(user_id, title)
        return str(conversation.id), conversation

    async def list_user_conversations(self, user_id: str, limit: int = 50) -> list[dict]:
        """Lista conversas do usuário como dicionários."""
        conversations = await self._repo.list_conversations(user_id, limit)
        return [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in conversations
        ]

    async def delete_user_conversation(self, conversation_id: str, user_id: str) -> bool:
        """Remove uma conversa do usuário."""
        return await self._repo.delete_conversation(conversation_id, user_id)

    async def get_conversation_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int = 20,
    ) -> list[dict] | None:
        """Retorna mensagens de uma conversa como dicionários.

        Retorna ``None`` quando a conversa não existe ou pertence a outro
        usuário (a rota traduz em 404, conforme ``docs/api.md``).
        """
        conversation = await self._repo.get_conversation(conversation_id, user_id)
        if conversation is None:
            return None

        messages = await self._repo.get_messages(conversation_id, user_id, limit)
        return [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ]

    async def add_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str,
    ) -> dict:
        """Adiciona uma mensagem e retorna como dicionário."""
        message = await self._repo.add_message(conversation_id, user_id, role, content)
        return {
            "id": message.id,
            "role": message.role,
            "content": message.content,
            "created_at": message.created_at.isoformat() if message.created_at else None,
        }
