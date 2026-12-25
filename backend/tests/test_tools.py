"""Testes do ToolRegistry e tool calling (Fase 5).

Cobre: ferramenta autorizada, ferramenta desconhecida, argumentos inválidos,
timeout, ferramenta não autorizada e execução bem-sucedida.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.agent.orchestrator import AgentOrchestrator
from app.core.config import Settings, settings
from app.tools.base import Tool, ToolArguments, ToolError, ToolResult
from app.tools.news_search import SearchNewsTool
from app.tools.registry import ToolRegistry
from app.tools.task_reminder import TaskReminderTool
from app.tools.weather import SearchWeatherTool
from app.tools.web_search import SearchWebTool

# ---------------------------------------------------------------------------
# Ferramentas fake para teste
# ---------------------------------------------------------------------------


class FakeArgs(ToolArguments):
    value: str


class FakeTool(Tool):
    """Ferramenta fake para testes de sucesso."""

    @property
    def name(self) -> str:
        return "fake_tool"

    @property
    def description(self) -> str:
        return "Ferramenta fake para testes."

    @property
    def required_permissions(self) -> list[str]:
        return []

    def _build_arguments_model(self) -> type[ToolArguments] | None:
        return FakeArgs

    async def execute(self, arguments: dict[str, Any]) -> ToolResult:
        validated = self.validate_arguments(arguments)
        return ToolResult(
            success=True,
            data={"echo": validated.value},
        )


class FakeFailingTool(Tool):
    """Ferramenta fake que lança exceção inesperada."""

    @property
    def name(self) -> str:
        return "failing_tool"

    @property
    def description(self) -> str:
        return "Ferramenta que falha."

    @property
    def required_permissions(self) -> list[str]:
        return []

    def _build_arguments_model(self) -> type[ToolArguments] | None:
        return None

    async def execute(self, arguments: dict[str, Any]) -> ToolResult:
        raise RuntimeError("bug interno")


# ---------------------------------------------------------------------------
# ToolRegistry
# ---------------------------------------------------------------------------


def test_tool_registry_register_and_get() -> None:
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    registry.register(FakeTool())

    tool = registry.get("fake_tool")
    assert tool is not None
    assert tool.name == "fake_tool"


def test_tool_registry_duplicate_raises() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool())
    with pytest.raises(ValueError) as exc:
        registry.register(FakeTool())
    assert "já registrada" in str(exc.value)


def test_tool_registry_list_tools() -> None:
    registry = ToolRegistry()
    registry.register(FakeTool())
    tools = registry.list_tools()
    assert len(tools) == 1
    assert tools[0]["name"] == "fake_tool"


def test_tool_registry_list_allowed_tools() -> None:
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    registry.register(FakeTool())
    allowed = registry.list_allowed_tools()
    assert "fake_tool" in allowed


def test_tool_registry_is_allowed_false_when_not_in_allowlist() -> None:
    registry = ToolRegistry(allowed_tools=[])
    registry.register(FakeTool())
    assert registry.is_allowed("fake_tool") is False


def test_tool_registry_is_allowed_false_when_unknown() -> None:
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    assert registry.is_allowed("desconhecida") is False


@pytest.mark.asyncio
async def test_tool_registry_execute_success() -> None:
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    registry.register(FakeTool())

    result = await registry.execute("fake_tool", {"value": "ola"})
    assert result.success is True
    assert result.data == {"echo": "ola"}
    assert result.execution_time_ms is not None


@pytest.mark.asyncio
async def test_tool_registry_execute_unknown_tool_raises() -> None:
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    registry.register(FakeTool())

    with pytest.raises(ToolError) as exc:
        await registry.execute("desconhecida", {})
    assert exc.value.tool_name == "desconhecida"


@pytest.mark.asyncio
async def test_tool_registry_execute_not_allowed_raises() -> None:
    registry = ToolRegistry(allowed_tools=[])
    registry.register(FakeTool())

    with pytest.raises(ToolError) as exc:
        await registry.execute("fake_tool", {})
    assert exc.value.tool_name == "fake_tool"


@pytest.mark.asyncio
async def test_tool_registry_execute_invalid_arguments_raises() -> None:
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    registry.register(FakeTool())

    with pytest.raises(ToolError) as exc:
        await registry.execute("fake_tool", {"value": 123})  # valor não é string
    assert exc.value.tool_name == "fake_tool"


@pytest.mark.asyncio
async def test_tool_registry_execute_internal_error() -> None:
    registry = ToolRegistry(allowed_tools=["failing_tool"])
    registry.register(FakeFailingTool())

    result = await registry.execute("failing_tool", {})
    assert result.success is False
    assert "bug interno" in result.error


# ---------------------------------------------------------------------------
# Ferramentas built-in (weather, task_reminder)
# ---------------------------------------------------------------------------


def test_search_weather_tool_info() -> None:
    tool = SearchWeatherTool()
    assert tool.name == "search_weather"
    assert tool.description
    assert tool.is_allowed(["search_weather"]) is True
    assert tool.is_allowed([]) is False


@pytest.mark.asyncio
async def test_search_weather_tool_execute() -> None:
    tool = SearchWeatherTool()
    result = await tool.execute({"city": "São Paulo", "units": "celsius"})
    assert result.success is True
    assert result.data["city"] == "São Paulo"


def test_task_reminder_tool_info() -> None:
    tool = TaskReminderTool()
    assert tool.name == "task_reminder"
    assert tool.description
    assert tool.is_allowed(["task_reminder"]) is True


@pytest.mark.asyncio
async def test_task_reminder_tool_execute() -> None:
    tool = TaskReminderTool()
    result = await tool.execute({"title": "Comprar leite"})
    assert result.success is True
    assert result.data["title"] == "Comprar leite"


# ---------------------------------------------------------------------------
# Tool arguments validation
# ---------------------------------------------------------------------------


def test_tool_validate_arguments_valid() -> None:
    tool = FakeTool()
    args = tool.validate_arguments({"value": "teste"})
    assert args.value == "teste"


def test_tool_validate_arguments_invalid_type() -> None:
    tool = FakeTool()
    with pytest.raises(ToolError):
        tool.validate_arguments({"value": 123})


def test_tool_validate_arguments_missing_required() -> None:
    tool = FakeTool()
    with pytest.raises(ToolError):
        tool.validate_arguments({})


# ---------------------------------------------------------------------------
# Orchestrator com tool calling
# ---------------------------------------------------------------------------


def _make_mock_response(content: str) -> dict[str, Any]:
    """Cria um dict simulando a resposta do provedor."""
    return {
        "content": content,
        "role": "assistant",
        "model": "mock-model",
        "provider": "mock",
    }


@pytest.mark.asyncio
async def test_orchestrator_chat_with_tool_call() -> None:
    """Orquestrador detecta TOOL_CALL na resposta, executa e continua."""
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    registry.register(FakeTool())

    mock_provider = MagicMock()
    mock_provider.name = "mock"
    mock_provider.model = "mock-model"
    mock_provider.is_configured = True

    first_response = _make_mock_response(
        'Vou buscar a informação.\nTOOL_CALL: fake_tool\nARGUMENTS: {"value": "dados"}'
    )
    second_response = _make_mock_response("Aqui estão os dados que você pediu.")

    mock_provider.chat_completion = AsyncMock(
        side_effect=[first_response, second_response]
    )

    orchestrator = AgentOrchestrator(provider=mock_provider, tool_registry=registry)
    result = await orchestrator.chat("Me diga algo.")

    assert "dados" in result["message"]
    assert "fake_tool" in result["tools_used"]


@pytest.mark.asyncio
async def test_orchestrator_chat_no_tools() -> None:
    """Orquestrador sem tool registry responde normalmente."""
    mock_provider = MagicMock()
    mock_provider.name = "mock"
    mock_provider.model = "mock-model"
    mock_provider.is_configured = True

    response = _make_mock_response("Olá! Como posso ajudar?")
    mock_provider.chat_completion = AsyncMock(return_value=response)

    orchestrator = AgentOrchestrator(provider=mock_provider, tool_registry=None)
    result = await orchestrator.chat("Oi!")

    assert result["message"] == "Olá! Como posso ajudar?"
    assert result["tools_used"] == []


@pytest.mark.asyncio
async def test_orchestrator_max_tool_cycles() -> None:
    """Limite de ciclos de tool calling é respeitado (padrão: 5)."""
    mock_provider = MagicMock()
    mock_provider.name = "mock"
    mock_provider.model = "mock-model"
    mock_provider.is_configured = True

    response = _make_mock_response(
        'Preciso de mais dados.\nTOOL_CALL: fake_tool\nARGUMENTS: {"value": "x"}'
    )
    mock_provider.chat_completion = AsyncMock(return_value=response)

    fake_tool = FakeTool()
    registry = ToolRegistry(allowed_tools=["fake_tool"])
    registry.register(fake_tool)

    orchestrator = AgentOrchestrator(provider=mock_provider, tool_registry=registry)
    result = await orchestrator.chat("Continue buscando.")

    assert "limite máximo" in result["message"]
    assert len(result["tools_used"]) == settings.CHAT_MAX_TOOL_CYCLES


# ---------------------------------------------------------------------------
# SearchWebTool (Fase 6)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_web_tool_not_configured() -> None:
    """Sem chave de API configurada, retorna erro claro."""

    cfg = Settings(WEB_SEARCH_PROVIDER="brave", WEB_SEARCH_API_KEY="")
    tool = SearchWebTool()

    with patch("app.tools.web_search.settings", cfg):
        result = await tool.execute({"query": "notícias hoje", "max_results": 5})

    assert result.success is False
    assert "não configurado" in result.error


@pytest.mark.asyncio
async def test_search_web_tool_brave_success() -> None:
    """Busca web com Brave retorna resultados normalizados."""

    cfg = Settings(
        WEB_SEARCH_PROVIDER="brave",
        WEB_SEARCH_API_KEY="fake-key",
        WEB_SEARCH_BASE_URL="https://api.search.brave.com/res/v1/web/search",
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(
        return_value={
            "web": {
                "results": [
                    {
                        "title": "Notícia sobre tecnologia",
                        "description": "Resumo da notícia",
                        "url": "https://exemplo.com/noticia",
                        "source": "Exemplo",
                        "age": "1 dia",
                    },
                    {
                        "title": "Outra notícia",
                        "description": "Outro resumo",
                        "url": "https://exemplo.com/noticia2",
                        "source": "Exemplo",
                        "age": "2 dias",
                    },
                ]
            }
        }
    )
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_response)

    tool = SearchWebTool()

    with (
        patch("app.tools.web_search.settings", cfg),
        patch("app.tools.web_search.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await tool.execute({"query": "tecnologia", "max_results": 5})

    assert result.success is True
    results = result.data["results"]
    assert len(results) == 2
    assert results[0]["title"] == "Notícia sobre tecnologia"
    assert results[0]["snippet"] == "Resumo da notícia"
    assert results[0]["url"] == "https://exemplo.com/noticia"
    assert results[0]["source"] == "Exemplo"
    assert results[0]["date"] == "1 dia"
    assert result.data["provider"] == "brave"


@pytest.mark.asyncio
async def test_search_web_tool_tavily_success() -> None:
    """Busca web com Tavily retorna resultados normalizados."""

    cfg = Settings(
        WEB_SEARCH_PROVIDER="tavily",
        WEB_SEARCH_API_KEY="fake-key",
        WEB_SEARCH_BASE_URL="https://api.tavily.com/search",
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(
        return_value={
            "results": [
                {
                    "title": "Tavily result",
                    "content": "Tavily snippet",
                    "url": "https://tavily.example.com",
                    "source": "Tavily",
                    "published_date": "2026-12-24",
                }
            ]
        }
    )
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.post = AsyncMock(return_value=mock_response)

    tool = SearchWebTool()

    with (
        patch("app.tools.web_search.settings", cfg),
        patch("app.tools.web_search.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await tool.execute({"query": "tavily", "max_results": 5})

    assert result.success is True
    results = result.data["results"]
    assert len(results) == 1
    assert results[0]["title"] == "Tavily result"
    assert results[0]["snippet"] == "Tavily snippet"
    assert results[0]["source"] == "Tavily"
    assert result.data["provider"] == "tavily"


@pytest.mark.asyncio
async def test_search_web_tool_timeout() -> None:
    """Timeout na busca web retorna erro controlado."""

    cfg = Settings(
        WEB_SEARCH_PROVIDER="brave",
        WEB_SEARCH_API_KEY="fake-key",
    )

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("timeout"))

    tool = SearchWebTool()

    with (
        patch("app.tools.web_search.settings", cfg),
        patch("app.tools.web_search.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await tool.execute({"query": "teste", "max_results": 5})

    assert result.success is False
    assert "Tempo limite" in result.error


@pytest.mark.asyncio
async def test_search_web_tool_invalid_provider() -> None:
    """Provedor inválido retorna erro claro."""

    cfg = Settings(
        WEB_SEARCH_PROVIDER="invalido",
        WEB_SEARCH_API_KEY="fake-key",
    )

    tool = SearchWebTool()

    with patch("app.tools.web_search.settings", cfg):
        result = await tool.execute({"query": "teste", "max_results": 5})

    assert result.success is False
    assert "não suportado" in result.error


# ---------------------------------------------------------------------------
# SearchNewsTool (Fase 6)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_search_news_tool_not_configured() -> None:
    """Sem chave de API configurada, retorna erro claro."""

    cfg = Settings(NEWS_PROVIDER="gnews", NEWS_API_KEY="")
    tool = SearchNewsTool()

    with patch("app.tools.news_search.settings", cfg):
        result = await tool.execute({"query": "notícias", "max_results": 5})

    assert result.success is False
    assert "não configurado" in result.error


@pytest.mark.asyncio
async def test_search_news_tool_gnews_success() -> None:
    """Busca de notícias com GNews retorna resultados normalizados."""

    cfg = Settings(
        NEWS_PROVIDER="gnews",
        NEWS_API_KEY="fake-key",
        NEWS_BASE_URL="https://gnews.io/api/v4/search",
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(
        return_value={
            "articles": [
                {
                    "title": "Notícia do GNews",
                    "description": "Resumo do GNews",
                    "url": "https://gnews.example.com/noticia",
                    "source": {"name": "Fonte GNews"},
                    "publishedAt": "2026-12-24T10:00:00Z",
                }
            ]
        }
    )
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_response)

    tool = SearchNewsTool()

    with (
        patch("app.tools.news_search.settings", cfg),
        patch("app.tools.news_search.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await tool.execute(
            {"query": "tecnologia", "max_results": 5, "language": "pt"}
        )

    assert result.success is True
    results = result.data["results"]
    assert len(results) == 1
    assert results[0]["title"] == "Notícia do GNews"
    assert results[0]["snippet"] == "Resumo do GNews"
    assert results[0]["url"] == "https://gnews.example.com/noticia"
    assert results[0]["source"] == "Fonte GNews"
    assert results[0]["date"] == "2026-12-24T10:00:00Z"
    assert result.data["provider"] == "gnews"


@pytest.mark.asyncio
async def test_search_news_tool_newsapi_success() -> None:
    """Busca de notícias com NewsAPI retorna resultados normalizados."""

    cfg = Settings(
        NEWS_PROVIDER="newsapi",
        NEWS_API_KEY="fake-key",
        NEWS_BASE_URL="https://newsapi.org/v2/everything",
    )

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(
        return_value={
            "articles": [
                {
                    "title": "Notícia do NewsAPI",
                    "description": "Resumo do NewsAPI",
                    "url": "https://newsapi.example.com/noticia",
                    "source": {"name": "Fonte NewsAPI"},
                    "publishedAt": "2026-12-24T10:00:00Z",
                }
            ]
        }
    )
    mock_response.raise_for_status = MagicMock()

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(return_value=mock_response)

    tool = SearchNewsTool()

    with (
        patch("app.tools.news_search.settings", cfg),
        patch("app.tools.news_search.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await tool.execute(
            {"query": "tecnologia", "max_results": 5, "language": "pt"}
        )

    assert result.success is True
    results = result.data["results"]
    assert len(results) == 1
    assert results[0]["title"] == "Notícia do NewsAPI"
    assert results[0]["source"] == "Fonte NewsAPI"
    assert result.data["provider"] == "newsapi"


@pytest.mark.asyncio
async def test_search_news_tool_timeout() -> None:
    """Timeout na busca de notícias retorna erro controlado."""

    cfg = Settings(
        NEWS_PROVIDER="gnews",
        NEWS_API_KEY="fake-key",
    )

    mock_client = MagicMock()
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=False)
    mock_client.get = AsyncMock(side_effect=httpx.TimeoutException("timeout"))

    tool = SearchNewsTool()

    with (
        patch("app.tools.news_search.settings", cfg),
        patch("app.tools.news_search.httpx.AsyncClient", return_value=mock_client),
    ):
        result = await tool.execute({"query": "teste", "max_results": 5})

    assert result.success is False
    assert "Tempo limite" in result.error


@pytest.mark.asyncio
async def test_search_news_tool_invalid_provider() -> None:
    """Provedor inválido de notícias retorna erro claro."""

    cfg = Settings(
        NEWS_PROVIDER="invalido",
        NEWS_API_KEY="fake-key",
    )

    tool = SearchNewsTool()

    with patch("app.tools.news_search.settings", cfg):
        result = await tool.execute({"query": "teste", "max_results": 5})

    assert result.success is False
    assert "não suportado" in result.error
