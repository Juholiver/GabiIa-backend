"""Repositório de conversas (Fase 7).

Encapsula consultas SQL relacionadas a conversas. Evita que SQL
espalhe pelas rotas da API.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Conversation, Message, User


class ConversationRepository:
    """Repositório de conversas."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_or_create_user(self, user_id: str) -> User:
        """Retorna o usuário ou cria se não existir."""
        result = await self._session.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None:
            user = User(
                id=user_id,
                username=f"user_{user_id[:8]}",
                hashed_password="",
            )
            self._session.add(user)
            await self._session.commit()
        return user

    async def create_conversation(self, user_id: str, title: str | None = None) -> Conversation:
        """Cria uma nova conversa para o usuário."""
        await self.get_or_create_user(user_id)
        conversation = Conversation(user_id=user_id, title=title)
        self._session.add(conversation)
        await self._session.commit()
        await self._session.refresh(conversation)
        return conversation

    async def get_conversation(self, conversation_id: str, user_id: str) -> Conversation | None:
        """Retorna uma conversa específica do usuário (isola por usuário)."""
        result = await self._session.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def list_conversations(self, user_id: str, limit: int = 50) -> list[Conversation]:
        """Lista conversas do usuário, ordenadas por atualização."""
        result = await self._session.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        """Remove uma conversa do usuário. Retorna True se removeu algo."""
        conversation = await self.get_conversation(conversation_id, user_id)
        if conversation is None:
            return False
        await self._session.delete(conversation)
        await self._session.commit()
        return True

    async def add_message(
        self,
        conversation_id: str,
        user_id: str,
        role: str,
        content: str,
    ) -> Message:
        """Adiciona uma mensagem a uma conversa."""
        message = Message(
            conversation_id=conversation_id,
            user_id=user_id,
            role=role,
            content=content,
        )
        self._session.add(message)
        await self._session.commit()
        await self._session.refresh(message)
        return message

    async def get_messages(
        self,
        conversation_id: str,
        user_id: str,
        limit: int = 20,
    ) -> list[Message]:
        """Retorna as mensagens mais recentes de uma conversa (contexto limitado)."""
        # Verifica se a conversa pertence ao usuário (isola)
        result = await self._session.execute(
            select(Conversation.id).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        if result.scalar_one_or_none() is None:
            return []

        result = await self._session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = list(result.scalars().all())
        messages.reverse()  # retorna em ordem cronológica
        return messages
