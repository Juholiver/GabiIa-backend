"""Serviço de tarefas/lembretes (Fase 7).

Coordena repositórios e expõe operações de negócio para tarefas.
Notificações Android serão preparadas na Fase 8.
"""

from __future__ import annotations

from datetime import datetime

from app.database.repositories.task import TaskRepository


class TaskService:
    """Serviço de tarefas."""

    def __init__(self, repo: TaskRepository) -> None:
        self._repo = repo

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
        """Cria uma nova tarefa."""
        task = await self._repo.create_task(user_id, title, description, due_date, is_recurring)
        return {
            "id": task.id,
            "title": task.title,
            "description": task.description,
            "due_date": task.due_date.isoformat() if task.due_date else None,
            "is_recurring": task.is_recurring,
            "is_completed": task.is_completed,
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
            "created_at": task.created_at.isoformat() if task.created_at else None,
            "updated_at": task.updated_at.isoformat() if task.updated_at else None,
        }

    async def delete_user_task(self, task_id: str, user_id: str) -> bool:
        """Remove uma tarefa do usuário."""
        return await self._repo.delete_task(task_id, user_id)
