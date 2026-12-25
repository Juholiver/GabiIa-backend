"""Testes de tarefas/lembretes (Fase 8).

Cobre: validação de datas no passado, recorrência, timezone,
lembretes vencidos, marcação de notificação enviada, CRUD e isolamento.
"""

from __future__ import annotations

from datetime import datetime, timedelta, UTC

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database.models import Base, Task
from app.database.repositories.task import TaskRepository
from app.services.task import TaskService, TaskServiceError

# ---------------------------------------------------------------------------
# Fixture de banco SQLite em memória para testes
# ---------------------------------------------------------------------------

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest.fixture
async def db_session() -> AsyncSession:
    """Cria uma sessão SQLite em memória para testes."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
    await engine.dispose()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _future_dt(days: int = 1) -> datetime:
    """Retorna uma data futura."""
    return datetime.now(UTC) + timedelta(days=days)


def _past_dt(days: int = 1) -> datetime:
    """Retorna uma data no passado."""
    return datetime.now(UTC) - timedelta(days=days)


# ---------------------------------------------------------------------------
# Testes de validação de data no passado
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_task_past_due_date_raises(db_session) -> None:
    """Não permite criar tarefa com data de vencimento no passado."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    with pytest.raises(TaskServiceError) as exc:
        await service.create_user_task("user-1", "Tarefa atrasada", due_date=_past_dt())
    assert exc.value.status_code == 400
    assert "passado" in str(exc.value)


@pytest.mark.asyncio
async def test_create_task_future_due_date_ok(db_session) -> None:
    """Permite criar tarefa com data de vencimento no futuro."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    task = await service.create_user_task("user-1", "Tarefa futura", due_date=_future_dt())
    assert task["title"] == "Tarefa futura"
    assert task["is_completed"] is False


@pytest.mark.asyncio
async def test_create_task_no_due_date_ok(db_session) -> None:
    """Permite criar tarefa sem data de vencimento."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    task = await service.create_user_task("user-1", "Sem data")
    assert task["title"] == "Sem data"
    assert task["due_date"] is None


@pytest.mark.asyncio
async def test_update_task_past_due_date_raises(db_session) -> None:
    """Não permite atualizar tarefa com data de vencimento no passado."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    task = await service.create_user_task("user-1", "Tarefa", due_date=_future_dt())

    with pytest.raises(TaskServiceError) as exc:
        await service.update_user_task(task["id"], "user-1", due_date=_past_dt())
    assert exc.value.status_code == 400


# ---------------------------------------------------------------------------
# Testes de recorrência
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_create_recurring_task(db_session) -> None:
    """Permite criar tarefa recorrente."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    task = await service.create_user_task("user-1", "Lembrete diário", is_recurring=True)
    assert task["is_recurring"] is True


@pytest.mark.asyncio
async def test_update_task_to_recurring(db_session) -> None:
    """Permite alterar tarefa para recorrente."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    task = await service.create_user_task("user-1", "Não recorrente")
    assert task["is_recurring"] is False

    updated = await service.update_user_task(task["id"], "user-1", is_recurring=True)
    assert updated is not None
    assert updated["is_recurring"] is True


# ---------------------------------------------------------------------------
# Testes de lembretes vencidos
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_get_due_reminders_returns_overdue(db_session) -> None:
    """Retorna tarefas vencidas e não concluídas."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    # Cria tarefa vencida diretamente no repositório (pula validação de data)
    overdue = Task(
        user_id="user-1",
        title="Vencida",
        description="Tarefa vencida",
        due_date=_past_dt(days=1),
        is_recurring=False,
        is_completed=False,
        notification_sent=False,
    )
    db_session.add(overdue)
    await db_session.commit()

    # Tarefa futura (não deve aparecer)
    await service.create_user_task("user-1", "Futura", due_date=_future_dt(days=1))
    # Tarefa concluída vencida (não deve aparecer) - cria diretamente no repositório
    completed = Task(
        user_id="user-1",
        title="Concluída",
        description="Tarefa concluída vencida",
        due_date=_past_dt(days=1),
        is_recurring=False,
        is_completed=True,
        notification_sent=False,
    )
    db_session.add(completed)
    await db_session.commit()

    reminders = await service.get_due_reminders("user-1")
    assert len(reminders) == 1
    assert reminders[0]["title"] == "Vencida"


@pytest.mark.asyncio
async def test_get_due_reminders_isolation(db_session) -> None:
    """Lembretes vencidos são isolados por usuário."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    # Cria diretamente no repositório para pular validação de passado
    overdue1 = Task(
        user_id="user-1", title="Vencida user 1", due_date=_past_dt(days=1), is_completed=False, notification_sent=False
    )
    overdue2 = Task(
        user_id="user-2", title="Vencida user 2", due_date=_past_dt(days=1), is_completed=False, notification_sent=False
    )
    db_session.add(overdue1)
    db_session.add(overdue2)
    await db_session.commit()

    reminders = await service.get_due_reminders("user-1")
    assert len(reminders) == 1
    assert reminders[0]["title"] == "Vencida user 1"


@pytest.mark.asyncio
async def test_mark_notification_sent(db_session) -> None:
    """Marca uma tarefa como notificação já enviada."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    task = await service.create_user_task("user-1", "Com notificação", due_date=_future_dt())
    assert task["notification_sent"] is False

    marked = await service.mark_notification_sent(task["id"], "user-1")
    assert marked is True

    # Verifica que foi marcado
    updated = await service.get_user_task(task["id"], "user-1")
    assert updated is not None
    assert updated["notification_sent"] is True


@pytest.mark.asyncio
async def test_mark_notification_sent_not_found(db_session) -> None:
    """Retorna False ao marcar notificação de tarefa inexistente."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    marked = await service.mark_notification_sent("id-inexistente", "user-1")
    assert marked is False


# ---------------------------------------------------------------------------
# Testes de CRUD e isolamento
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_task_crud_full(db_session) -> None:
    """Testa ciclo completo de CRUD de tarefa."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    # Criar
    task = await service.create_user_task(
        "user-1", "Estudar", "Estudar FastAPI", due_date=_future_dt(), is_recurring=False
    )
    assert task["title"] == "Estudar"
    assert task["description"] == "Estudar FastAPI"
    assert task["is_completed"] is False

    # Obter
    found = await service.get_user_task(task["id"], "user-1")
    assert found is not None
    assert found["title"] == "Estudar"

    # Atualizar
    updated = await service.update_user_task(task["id"], "user-1", is_completed=True)
    assert updated is not None
    assert updated["is_completed"] is True

    # Deletar
    deleted = await service.delete_user_task(task["id"], "user-1")
    assert deleted is True

    # Verificar deletado
    not_found = await service.get_user_task(task["id"], "user-1")
    assert not_found is None


@pytest.mark.asyncio
async def test_task_isolation(db_session) -> None:
    """Tarefas são isoladas por usuário."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    await service.create_user_task("user-1", "Tarefa user 1")
    await service.create_user_task("user-2", "Tarefa user 2")

    tasks_user1 = await service.list_user_tasks("user-1")
    assert len(tasks_user1) == 1
    assert tasks_user1[0]["title"] == "Tarefa user 1"

    tasks_user2 = await service.list_user_tasks("user-2")
    assert len(tasks_user2) == 1
    assert tasks_user2[0]["title"] == "Tarefa user 2"


@pytest.mark.asyncio
async def test_list_tasks_exclude_completed(db_session) -> None:
    """Lista exclui tarefas concluídas por padrão."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    await service.create_user_task("user-1", "Pendente")
    completed = await service.create_user_task("user-1", "Concluída")
    await service.update_user_task(completed["id"], "user-1", is_completed=True)

    tasks = await service.list_user_tasks("user-1", include_completed=False)
    assert len(tasks) == 1
    assert tasks[0]["title"] == "Pendente"

    tasks_all = await service.list_user_tasks("user-1", include_completed=True)
    assert len(tasks_all) == 2


@pytest.mark.asyncio
async def test_get_user_task_not_found(db_session) -> None:
    """Retorna None para tarefa inexistente."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    found = await service.get_user_task("id-inexistente", "user-1")
    assert found is None


@pytest.mark.asyncio
async def test_delete_user_task_not_found(db_session) -> None:
    """Retorna False ao deletar tarefa inexistente."""
    repo = TaskRepository(db_session)
    service = TaskService(repo)

    deleted = await service.delete_user_task("id-inexistente", "user-1")
    assert deleted is False
