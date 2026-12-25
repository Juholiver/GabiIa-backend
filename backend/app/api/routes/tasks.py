"""Rotas de tarefas/lembretes (Fase 8).

Endpoints CRUD para tarefas com validação de datas no passado,
recorrência e timezone do usuário. Preparação para notificações
Android (o backend apenas gerencia lembretes, não dispara notificações).
"""

from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.database.repositories.task import TaskRepository
from app.services.task import TaskService, TaskServiceError

router = APIRouter(tags=["tasks"])


def _get_user_id(x_user_id: str | None = Header(default=None)) -> str:
    """Extrai o ID do usuário do header X-User-ID."""
    return x_user_id or "dev-user"


def _get_task_service(session: AsyncSession = Depends(get_db)) -> TaskService:
    repo = TaskRepository(session)
    return TaskService(repo)


@router.get(
    "/tasks",
    summary="Listar tarefas do usuário",
    description="Retorna as tarefas/lembretes do usuário.",
)
async def list_tasks(
    service: TaskService = Depends(_get_task_service),
    user_id: str = Depends(_get_user_id),
    include_completed: bool = Query(default=False),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[dict]:
    """Lista tarefas do usuário."""
    return await service.list_user_tasks(user_id, include_completed, limit)


@router.get(
    "/tasks/{task_id}",
    summary="Obter uma tarefa",
    description="Retorna uma tarefa específica do usuário.",
)
async def get_task(
    task_id: str,
    service: TaskService = Depends(_get_task_service),
    user_id: str = Depends(_get_user_id),
) -> dict:
    """Obtém uma tarefa específica."""
    task = await service.get_user_task(task_id, user_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    return task


@router.post(
    "/tasks",
    summary="Criar uma tarefa",
    description="Cria uma nova tarefa/lembrete para o usuário.",
    status_code=status.HTTP_201_CREATED,
)
async def create_task(
    title: str,
    description: str | None = None,
    due_date: datetime | None = Query(default=None),
    is_recurring: bool = Query(default=False),
    service: TaskService = Depends(_get_task_service),
    user_id: str = Depends(_get_user_id),
) -> dict:
    """Cria uma nova tarefa."""
    try:
        return await service.create_user_task(user_id, title, description, due_date, is_recurring)
    except TaskServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


@router.put(
    "/tasks/{task_id}",
    summary="Atualizar uma tarefa",
    description="Atualiza campos de uma tarefa existente.",
)
async def update_task(
    task_id: str,
    title: str | None = None,
    description: str | None = None,
    due_date: datetime | None = Query(default=None),
    is_recurring: bool | None = Query(default=None),
    is_completed: bool | None = Query(default=None),
    service: TaskService = Depends(_get_task_service),
    user_id: str = Depends(_get_user_id),
) -> dict:
    """Atualiza uma tarefa."""
    try:
        task = await service.update_user_task(
            task_id,
            user_id,
            title=title,
            description=description,
            due_date=due_date,
            is_recurring=is_recurring,
            is_completed=is_completed,
        )
    except TaskServiceError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    if task is None:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
    return task


@router.delete(
    "/tasks/{task_id}",
    summary="Deletar uma tarefa",
    description="Remove uma tarefa do usuário.",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_task(
    task_id: str,
    service: TaskService = Depends(_get_task_service),
    user_id: str = Depends(_get_user_id),
) -> None:
    """Deleta uma tarefa do usuário."""
    deleted = await service.delete_user_task(task_id, user_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")


@router.get(
    "/tasks/due-reminders",
    summary="Obter lembretes vencidos",
    description="Retorna lembretes vencidos para disparo de notificação (preparação para Fase futura).",
)
async def get_due_reminders(
    service: TaskService = Depends(_get_task_service),
    user_id: str = Depends(_get_user_id),
    now: datetime | None = Query(default=None),
) -> list[dict]:
    """Retorna lembretes vencidos para notificação."""
    return await service.get_due_reminders(user_id, now)


@router.post(
    "/tasks/{task_id}/notification-sent",
    summary="Marcar notificação como enviada",
    description="Marca uma tarefa como notificação já processada (preparação para Fase futura).",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def mark_notification_sent(
    task_id: str,
    service: TaskService = Depends(_get_task_service),
    user_id: str = Depends(_get_user_id),
) -> None:
    """Marca a notificação de uma tarefa como enviada."""
    marked = await service.mark_notification_sent(task_id, user_id)
    if not marked:
        raise HTTPException(status_code=404, detail="Tarefa não encontrada")
