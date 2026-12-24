"""Configuração e setup do ToolRegistry (Fase 5).

Registra as ferramentas built-in (exemplos/placeholder) e expõe
``setup_tool_registry`` para uso na aplicação principal.
"""

from __future__ import annotations

from app.tools.registry import ToolRegistry
from app.tools.task_reminder import TaskReminderTool
from app.tools.weather import SearchWeatherTool


def setup_tool_registry() -> ToolRegistry:
    """Cria e configura o ToolRegistry com as ferramentas built-in.

    As ferramentas atuais são placeholders (dados simulados) para
    demonstrar o fluxo de tool calling. Em fases futuras, podem ser
    integradas a provedores reais (clima, banco de dados, etc.).
    """
    registry = ToolRegistry()

    # Registra ferramentas built-in (apenas as que estão na allowlist)
    registry.register(SearchWeatherTool())
    registry.register(TaskReminderTool())

    return registry
