"""Testes do banco de dados (Fase 7).

Usa SQLite em memória para testar repositórios, serviços e isolamento por
usuário sem depender do PostgreSQL real.
"""

from __future__ import annotations

from datetime import datetime, UTC
from collections.abc import AsyncGenerator

import asyncio
import uuid
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.models import Base
from app.database.repositories.conversation import ConversationRepository
from app.database.repositories.memory import MemoryRepository
from app.database.repositories.task import TaskRepository
from app.services.conversation import ConversationService
from app.services.memory import MemoryService
from app.services.task import TaskService

# ---------------------------------------------------------------------------
# Fixture de banco SQLite em memória para testes
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Cria uma sessão SQLite em memória para testes."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()


# ---------------------------------------------------------------------------
# Testes de ConversationRepository
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_conversation_repository_create_and_get(
    db_session: AsyncSession,
) -> None:
    repo = ConversationRepository(db_session)

    # Cria usuário e conversa
    conv = await repo.create_conversation("user-1", "Minha conversa")
    assert conv.id is not None
    assert conv.user_id == "user-1"
    assert conv.title == "Minha conversa"

    # Recupera a conversa
    found = await repo.get_conversation(conv.id, "user-1")
    assert found is not None
    assert found.id == conv.id
    assert found.title == "Minha conversa"

    # Isolamento: outro usuário não vê a conversa
    found_by_other = await repo.get_conversation(conv.id, "user-2")
    assert found_by_other is None


@pytest.mark.asyncio
async def test_conversation_repository_list_isolation(
    db_session: AsyncSession,
) -> None:
    repo = ConversationRepository(db_session)

    await repo.create_conversation("user-1", "Conv 1")
    await repo.create_conversation("user-1", "Conv 2")
    await repo.create_conversation("user-2", "Conv 3")

    convs_user1 = await repo.list_conversations("user-1")
    assert len(convs_user1) == 2

    convs_user2 = await repo.list_conversations("user-2")
    assert len(convs_user2) == 1


@pytest.mark.asyncio
async def test_conversation_repository_delete(
    db_session: AsyncSession,
) -> None:
    repo = ConversationRepository(db_session)

    conv = await repo.create_conversation("user-1", "Para deletar")
    deleted = await repo.delete_conversation(conv.id, "user-1")
    assert deleted is True

    # Já não existe
    found = await repo.get_conversation(conv.id, "user-1")
    assert found is None

    # Tentar deletar novamente retorna False
    deleted_again = await repo.delete_conversation(conv.id, "user-1")
    assert deleted_again is False


# ---------------------------------------------------------------------------
# Testes de MessageRepository (via ConversationRepository)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_message_add_and_get(
    db_session: AsyncSession,
) -> None:
    repo = ConversationRepository(db_session)

    conv = await repo.create_conversation("user-1")

    # Adiciona mensagens
    await repo.add_message(conv.id, "user-1", "user", "Oi!")
    await asyncio.sleep(0.01)
    await repo.add_message(conv.id, "user-1", "assistant", "Olá!")

    # Recupera mensagens
    messages = await repo.get_messages(conv.id, "user-1", limit=10)
    assert len(messages) == 2
    roles = [m.role for m in messages]
    contents = [m.content for m in messages]
    assert "user" in roles
    assert "assistant" in roles
    assert "Oi!" in contents
    assert "Olá!" in contents

    # Limite de contexto
    messages_limited = await repo.get_messages(conv.id, "user-1", limit=1)
    assert len(messages_limited) == 1


@pytest.mark.asyncio
async def test_message_isolation(
    db_session: AsyncSession,
) -> None:
    repo = ConversationRepository(db_session)

    conv1 = await repo.create_conversation("user-1")
    conv2 = await repo.create_conversation("user-2")

    await repo.add_message(conv1.id, "user-1", "user", "Mensagem do user 1")
    await repo.add_message(conv2.id, "user-2", "user", "Mensagem do user 2")

    # user-1 só vê suas mensagens
    msgs = await repo.get_messages(conv1.id, "user-1")
    assert len(msgs) == 1
    assert msgs[0].content == "Mensagem do user 1"

    # user-1 não consegue acessar conversa do user-2
    msgs_cross = await repo.get_messages(conv2.id, "user-1")
    assert len(msgs_cross) == 0


# ---------------------------------------------------------------------------
# Testes de MemoryRepository
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_memory_repository_crud(
    db_session: AsyncSession,
) -> None:
    repo = MemoryRepository(db_session)

    # Cria memória
    mem = await repo.create_or_update_memory("user-1", "comida_favorita", "pizza")
    assert mem.id is not None
    assert mem.key == "comida_favorita"
    assert mem.value == "pizza"

    # Recupera por chave
    found = await repo.get_memory_by_key("user-1", "comida_favorita")
    assert found is not None
    assert found.value == "pizza"

    # Atualiza (upsert)
    updated = await repo.create_or_update_memory("user-1", "comida_favorita", "sushi")
    assert updated.id == mem.id
    assert updated.value == "sushi"

    # Lista memórias
    memories = await repo.list_memories("user-1")
    assert len(memories) == 1

    # Isolamento: outro usuário não vê
    other_memories = await repo.list_memories("user-2")
    assert len(other_memories) == 0

    # Deleta
    deleted = await repo.delete_memory(mem.id, "user-1")
    assert deleted is True

    found_after_delete = await repo.get_memory_by_key("user-1", "comida_favorita")
    assert found_after_delete is None


# ---------------------------------------------------------------------------
# Testes de TaskRepository
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_repository_crud(
    db_session: AsyncSession,
) -> None:
    repo = TaskRepository(db_session)

    due = datetime(2026, 12, 31, 10, 0, 0, tzinfo=UTC)

    # Cria tarefa
    task = await repo.create_task("user-1", "Comprar leite", "Leite integral", due, is_recurring=False)
    assert task.id is not None
    assert task.title == "Comprar leite"
    assert task.is_completed is False

    # Recupera
    found = await repo.get_task(task.id, "user-1")
    assert found is not None
    assert found.title == "Comprar leite"

    # Atualiza
    updated = await repo.update_task(task.id, "user-1", is_completed=True)
    assert updated is not None
    assert updated.is_completed is True

    # Lista (não completadas)
    tasks = await repo.list_tasks("user-1", include_completed=False)
    assert len(tasks) == 0

    # Lista (completadas)
    tasks_completed = await repo.list_tasks("user-1", include_completed=True)
    assert len(tasks_completed) == 1

    # Isolamento
    other_tasks = await repo.list_tasks("user-2", include_completed=True)
    assert len(other_tasks) == 0

    # Deleta
    deleted = await repo.delete_task(task.id, "user-1")
    assert deleted is True

    found_after = await repo.get_task(task.id, "user-1")
    assert found_after is None


# ---------------------------------------------------------------------------
# Testes de ConversationService
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_conversation_service_dict_output(
    db_session: AsyncSession,
) -> None:
    repo = ConversationRepository(db_session)
    service = ConversationService(repo)

    conv_id, conv = await service.get_or_create_conversation("user-1")
    assert conv_id == conv.id

    conv_id2, _ = await service.get_or_create_conversation("user-1", conv_id)
    assert conv_id2 == conv_id  # reutiliza o existente

    # Lista como dict
    convs = await service.list_user_conversations("user-1")
    assert len(convs) == 1
    assert convs[0]["id"] == conv.id
    assert convs[0]["title"] is None

    # Deleta
    deleted = await service.delete_user_conversation(conv.id, "user-1")
    assert deleted is True


@pytest.mark.asyncio
async def test_conversation_service_messages_missing_or_foreign_returns_none(
    db_session: AsyncSession,
) -> None:
    """Contrato de GET /conversations/{id}: None -> 404 para ausente/alheia."""
    repo = ConversationRepository(db_session)
    service = ConversationService(repo)

    conv_id, _ = await service.get_or_create_conversation("user-1")

    # Conversa existente do próprio usuário, ainda sem mensagens -> lista vazia
    assert await service.get_conversation_messages(conv_id, "user-1") == []

    # Conversa de outro usuário -> None (mesmo resultado da inexistente)
    assert await service.get_conversation_messages(conv_id, "user-2") is None

    # Conversa inexistente -> None
    inexistente = str(uuid.uuid4())
    assert await service.get_conversation_messages(inexistente, "user-1") is None

    # Após excluir, deixa de existir -> None
    await service.delete_user_conversation(conv_id, "user-1")
    assert await service.get_conversation_messages(conv_id, "user-1") is None


# ---------------------------------------------------------------------------
# Testes de MemoryService
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_memory_service_dict_output(
    db_session: AsyncSession,
) -> None:
    repo = MemoryRepository(db_session)
    service = MemoryService(repo)

    mem = await service.upsert_user_memory("user-1", "chave", "valor")
    assert mem["key"] == "chave"
    assert mem["value"] == "valor"

    found = await service.get_user_memory(mem["id"], "user-1")
    assert found is not None
    assert found["key"] == "chave"

    memories = await service.list_user_memories("user-1")
    assert len(memories) == 1

    deleted = await service.delete_user_memory(mem["id"], "user-1")
    assert deleted is True


# ---------------------------------------------------------------------------
# Testes de TaskService
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_service_dict_output(
    db_session: AsyncSession,
) -> None:
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    task = await service.create_user_task("user-1", "Estudar Python", due_date=None)
    assert task["title"] == "Estudar Python"
    assert task["is_completed"] is False

    found = await service.get_user_task(task["id"], "user-1")
    assert found is not None
    assert found["title"] == "Estudar Python"

    updated = await service.update_user_task(task["id"], "user-1", is_completed=True)
    assert updated is not None
    assert updated["is_completed"] is True

    deleted = await service.delete_user_task(task["id"], "user-1")
    assert deleted is True
