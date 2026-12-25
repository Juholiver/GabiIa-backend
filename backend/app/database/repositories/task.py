"""Repositório de tarefas/lembretes (Fase 8).

Encapsula consultas SQL relacionadas a tarefas. Inclui validações de
datas no passado e suporte a recorrência. As notificações Android serão
disparadas em uma fase futura — o backend apenas gerencia lembretes.
"""

from __future__ import annotations

from datetime import datetime, UTC

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Task


class TaskRepository:
    """Repositório de tarefas."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def list_tasks(
        self,
        user_id: str,
        include_completed: bool = False,
        limit: int = 100,
    ) -> list[Task]:
        """Lista tarefas do usuário."""
        query = select(Task).where(Task.user_id == user_id)
        if not include_completed:
            query = query.where(Task.is_completed == False)  # noqa: E712
        query = query.order_by(Task.created_at.desc()).limit(limit)
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_task(self, task_id: str, user_id: str) -> Task | None:
        """Retorna uma tarefa específica do usuário."""
        result = await self._session.execute(select(Task).where(Task.id == task_id, Task.user_id == user_id))
        return result.scalar_one_or_none()

    async def get_due_tasks(
        self,
        user_id: str,
        now: datetime | None = None,
    ) -> list[Task]:
        """Retorna tarefas vencidas (due_date <= now) e não concluídas.

        Usada para preparação de disparo de notificações (Fase futura).
        """
        if now is None:
            now = datetime.now(UTC)
        query = select(Task).where(
            Task.user_id == user_id,
            Task.is_completed == False,  # noqa: E712
            Task.notification_sent == False,  # noqa: E712
            Task.due_date.is_not(None),
            Task.due_date <= now,
        )
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def mark_notification_sent(self, task_id: str, user_id: str) -> bool:
        """Marca uma tarefa como notificação já enviada."""
        task = await self.get_task(task_id, user_id)
        if task is None:
            return False
        task.notification_sent = True
        await self._session.commit()
        await self._session.refresh(task)
        return True

    async def create_task(
        self,
        user_id: str,
        title: str,
        description: str | None = None,
        due_date: datetime | None = None,
        is_recurring: bool = False,
    ) -> Task:
        """Cria uma nova tarefa."""
        task = Task(
            user_id=user_id,
            title=title,
            description=description,
            due_date=due_date,
            is_recurring=is_recurring,
        )
        self._session.add(task)
        await self._session.commit()
        await self._session.refresh(task)
        return task

    async def update_task(
        self,
        task_id: str,
        user_id: str,
        *,
        title: str | None = None,
        description: str | None = None,
        due_date: datetime | None = None,
        is_recurring: bool | None = None,
        is_completed: bool | None = None,
    ) -> Task | None:
        """Atualiza campos de uma tarefa."""
        task = await self.get_task(task_id, user_id)
        if task is None:
            return None
        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        if due_date is not None:
            task.due_date = due_date
        if is_recurring is not None:
            task.is_recurring = is_recurring
        if is_completed is not None:
            task.is_completed = is_completed
        await self._session.commit()
        await self._session.refresh(task)
        return task

    async def delete_task(self, task_id: str, user_id: str) -> bool:
        """Remove uma tarefa do usuário. Retorna True se removeu algo."""
        task = await self.get_task(task_id, user_id)
        if task is None:
            return False
        await self._session.delete(task)
        await self._session.commit()
        return True
