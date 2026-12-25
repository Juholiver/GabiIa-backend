"""Modelos SQLAlchemy (Fase 7).

Define as tabelas do banco de dados: usuários, conversas, mensagens,
memórias e tarefas. Usa SQLAlchemy 2.x com estilo declarativo.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Annotated

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Classe base para todos os modelos SQLAlchemy."""


# Tipos auxiliares reutilizáveis
UUIDStr = Annotated[str, mapped_column(String(36), default=lambda: str(uuid.uuid4()), primary_key=True)]
CreatedAt = Annotated[datetime, mapped_column(DateTime(timezone=True), server_default=func.now())]
UpdatedAt = Annotated[
    datetime,
    mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now()),
]


class User(Base):
    """Usuário do sistema (Fase 9 - autenticação com JWT).

    Armazena credenciais para autenticação e serve para isolamento
    de dados por usuário.
    """

    __tablename__ = "users"

    id: Mapped[UUIDStr]
    username: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    timezone: Mapped[str] = mapped_column(String(50), default="America/Sao_Paulo")
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]

    conversations: Mapped[list[Conversation]] = relationship(back_populates="user", cascade="all, delete-orphan")
    messages: Mapped[list[Message]] = relationship(back_populates="user", cascade="all, delete-orphan")
    memories: Mapped[list[Memory]] = relationship(back_populates="user", cascade="all, delete-orphan")
    tasks: Mapped[list[Task]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Conversation(Base):
    """Conversa entre o usuário e o Gabizinha."""

    __tablename__ = "conversations"

    id: Mapped[UUIDStr]
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]

    user: Mapped[User] = relationship(back_populates="conversations")
    messages: Mapped[list[Message]] = relationship(
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    """Mensagem de uma conversa (usuário ou assistente)."""

    __tablename__ = "messages"

    id: Mapped[UUIDStr]
    conversation_id: Mapped[str] = mapped_column(String(36), ForeignKey("conversations.id"), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # "user" | "assistant" | "tool"
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[CreatedAt]

    conversation: Mapped[Conversation] = relationship(back_populates="messages")
    user: Mapped[User] = relationship(back_populates="messages")


class Memory(Base):
    """Memória explícita e editável do usuário.

    Não salva automaticamente informações sensíveis. O usuário pode
    consultar e apagar suas memórias.
    """

    __tablename__ = "memories"

    id: Mapped[UUIDStr]
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    key: Mapped[str] = mapped_column(String(200), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]

    user: Mapped[User] = relationship(back_populates="memories")


class Task(Base):
    """Tarefa ou lembrete do usuário (Fase 8 - notificações preparadas).

    O backend apenas gerencia lembretes; não afirma que notificações
    Android foram enviadas. O campo notification_sent marca se a
    notificação já foi processada para disparo (preparação para Fase futura).
    """

    __tablename__ = "tasks"

    id: Mapped[UUIDStr]
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    is_recurring: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_completed: Mapped[bool] = mapped_column(default=False, nullable=False)
    notification_sent: Mapped[bool] = mapped_column(default=False, nullable=False)
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]

    user: Mapped[User] = relationship(back_populates="tasks")
