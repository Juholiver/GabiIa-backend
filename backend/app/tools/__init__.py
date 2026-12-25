"""Configuração e setup do ToolRegistry (Fase 6).

Registra as ferramentas built-in e expõe ``setup_tool_registry`` para uso
na aplicação principal.
"""

from __future__ import annotations

from app.tools.news_search import SearchNewsTool
from app.tools.registry import ToolRegistry
from app.tools.task_reminder import TaskReminderTool
from app.tools.weather import SearchWeatherTool
from app.tools.web_search import SearchWebTool


def setup_tool_registry() -> ToolRegistry:
    """Cria e configura o ToolRegistry com as ferramentas built-in.

    As ferramentas atuais são implementações reais ou placeholders (dados
    simulados) para demonstrar o fluxo de tool calling. search_web e
    search_news fazem chamadas HTTP reais quando as chaves de API estão
    configuradas; search_weather e task_reminder são placeholders.
    """
    registry = ToolRegistry()

    # Registra ferramentas built-in (apenas as que estão na allowlist)
    registry.register(SearchWebTool())
    registry.register(SearchNewsTool())
    registry.register(SearchWeatherTool())
    registry.register(TaskReminderTool())

    return registry
