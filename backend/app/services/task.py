"""Serviço de tarefas/lembretes (Fase 8).

Coordena repositórios e expõe operações de negócio para tarefas.
Inclui validações de datas no passado, recorrência e timezone do usuário.

Notificações Android serão disparadas em uma fase futura — o backend
apenas gerencia lembretes e não afirma que notificações foram enviadas.
"""

from __future__ import annotations

from datetime import datetime, UTC

from app.database.repositories.task import TaskRepository


class TaskServiceError(Exception):
    """Erro de regra de negócio de tarefas."""

    def __init__(self, message: str, *, status_code: int = 400) -> None:
        super().__init__(message)
        self.status_code = status_code


class TaskService:
    """Serviço de tarefas."""

    def __init__(self, repo: TaskRepository) -> None:
        self._repo = repo

    @staticmethod
    def _validate_due_date(due_date: datetime | None) -> None:
        """Valida que a data de vencimento não esteja no passado."""
        if due_date is not None:
            now = datetime.now(UTC)
            if due_date.tzinfo is None:
                # Assume UTC se não tiver fuso horário
                due_date = due_date.replace(tzinfo=UTC)
            if due_date < now:
                raise TaskServiceError(
                    "A data de vencimento não pode estar no passado.",
                    status_code=400,
                )

    async def list_user_tasks(
        self,
        user_id: str,
        include_completed: bool = False,
        limit: int = 100,
    ) -> list[dict]:
        """Lista tarefas do usuário como dicionários."""
        tasks = await self._repo.list_tasks(user_id, include_completed, limit)
        return [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "is_recurring": t.is_recurring,
                "is_completed": t.is_completed,
                "notification_sent": t.notification_sent,
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "updated_at": t.updated_at.isoformat() if t.updated_at else None,
            }
            for t in tasks
        ]

    async def get_user_task(self, task_id: str, user_id: str) -> dict | None:
        """Retorna uma tarefa específica do usuário."""
        task = await self._repo.get_task(task_id, user_id)
        if task is None:
            return None
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "is_recurring": task.is_recurring,
            "is_completed": task.is_completed,
            "notification_sent": task.notification_sent,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        }

    async def create_user_task(
        self,
        user_id: str,
        title: str,
        description: str | None = None,
        due_date: datetime | None = None,
        is_recurring: bool = False,
    ) -> dict:
        """Cria uma nova tarefa.

        Valida que a data de vencimento não esteja no passado.
        """
        self._validate_due_date(due_date)
        task = await self._repo.create_task(user_id, title, description, due_date, is_recurring)
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "is_recurring": task.is_recurring,
            "is_completed": task.is_completed,
            "notification_sent": task.notification_sent,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        }

    async def update_user_task(
        self,
        task_id: str,
        user_id: str,
        *,
        title: str | None = None,
        description: str | None = None,
        due_date: datetime | None = None,
        is_recurring: bool | None = None,
        is_completed: bool | None = None,
    ) -> dict | None:
        """Atualiza campos de uma tarefa."""
        self._validate_due_date(due_date)
        task = await self._repo.update_task(
            task_id,
            user_id,
            title=title,
            description=description,
            due_date=due_date,
            is_recurring=is_recurring,
            is_completed=is_completed,
        )
        if task is None:
            return None
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "is_recurring": task.is_recurring,
            "is_completed": task.is_completed,
            "notification_sent": task.notification_sent,
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        }

    async def delete_user_task(self, task_id: str, user_id: str) -> bool:
        """Remove uma tarefa do usuário."""
        return await self._repo.delete_task(task_id, user_id)

    async def get_due_reminders(
        self,
        user_id: str,
        now: datetime | None = None,
    ) -> list[dict]:
        """Retorna lembretes vencidos para disparo de notificação.

        Usado para preparar o contrato de notificações Android (Fase futura).
        Não afirma que notificações foram enviadas.
        """
        if now is None:
            now = datetime.now(UTC)
        tasks = await self._repo.get_due_tasks(user_id, now)
        return [
            {
                "id": t.id,
                "title": t.title,
                "description": t.description,
                "due_date": t.due_date.isoformat() if t.due_date else None,
                "is_recurring": t.is_recurring,
            }
            for t in tasks
        ]

    async def mark_notification_sent(self, task_id: str, user_id: str) -> bool:
        """Marca uma tarefa como notificação já processada."""
        return await self._repo.mark_notification_sent(task_id, user_id)
