"""Ferramenta de gerenciamento de lembretes/tarefas (Fase 5).

Placeholder: não persiste dados. Retorna confirmação simulada para
demonstrar o fluxo de tool calling. A persistência real será implementada
na Fase 8 (PostgreSQL).
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from app.tools.base import Tool, ToolArguments, ToolResult


class TaskReminderArguments(ToolArguments):
    title: str = Field(..., description="Título da tarefa/lembrete.")
    due_date: str | None = Field(
        default=None,
        description="Data de vencimento (ISO 8601).",
    )


class TaskReminderTool(Tool):
    """Ferramenta simulada de criação de lembrete/tarefa."""

    @property
    def name(self) -> str:
        return "task_reminder"

    @property
    def description(self) -> str:
        return (
            "Cria um lembrete ou tarefa (dados simulados, sem persistência nesta fase)."
        )

    @property
    def required_permissions(self) -> list[str]:
        return []

    def _build_arguments_model(self) -> type[ToolArguments] | None:
        return TaskReminderArguments

    async def execute(self, arguments: dict[str, Any]) -> ToolResult:
        validated = self.validate_arguments(arguments)
        title = validated.title  # type: ignore[attr-defined]
        due_date = validated.due_date  # type: ignore[attr-defined]

        # Confirmação simulada (placeholder)
        return ToolResult(
            success=True,
            data={
                "title": title,
                "due_date": due_date,
                "status": "criado",
                "source": "simulado",
            },
        )
