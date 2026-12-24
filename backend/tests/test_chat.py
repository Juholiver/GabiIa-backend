"""Testes do endpoint de chat e do AgentOrchestrator (Fase 3).

Todos os testes usam mocks; nenhuma chave de API real nem serviço local é
exigido.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.agent.orchestrator import AgentOrchestrator, OrchestratorError
from app.core.config import Settings
from app.main import app
from app.providers.base import AIProvider, AIProviderError

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_settings(**overrides) -> Settings:
    """Cria uma instância de Settings isolada (não lê .env/global)."""
    return Settings(**overrides)


class FakeProvider(AIProvider):
    """Provedor fake para testes de orquestrador."""

    def __init__(
        self,
        name: str = "fake",
        model: str = "fake-model",
        configured: bool = True,
        response_content: str = "Resposta fake!",
        error: Exception | None = None,
    ) -> None:
        self._name = name
        self._model = model
        self._configured = configured
        self._response_content = response_content
        self._error = error

    @property
    def name(self) -> str:
        return self._name

    @property
    def model(self) -> str:
        return self._model

    @property
    def is_configured(self) -> bool:
        return self._configured

    async def chat_completion(
        self,
        messages: list[dict],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: float | None = None,
    ) -> dict:
        if self._error is not None:
            raise self._error
        return {
            "content": self._response_content,
            "role": "assistant",
            "model": self._model,
            "provider": self._name,
        }


# ---------------------------------------------------------------------------
# AgentOrchestrator
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_orchestrator_chat_success() -> None:
    provider = FakeProvider(response_content="Olá! Como posso ajudar?")
    orchestrator = AgentOrchestrator(provider=provider)

    result = await orchestrator.chat("Oi, Gabizinha!")

    assert result["conversation_id"] is not None
    assert result["message"] == "Olá! Como posso ajudar?"
    assert result["provider"] == "fake"
    assert result["tools_used"] == []
    assert result["sources"] == []


@pytest.mark.asyncio
async def test_orchestrator_chat_reuses_conversation_id() -> None:
    provider = FakeProvider()
    orchestrator = AgentOrchestrator(provider=provider)

    conv_id = "550e8400-e29b-41d4-a716-446655440000"
    result = await orchestrator.chat("Oi", conversation_id=conv_id)

    assert result["conversation_id"] == conv_id


@pytest.mark.asyncio
async def test_orchestrator_chat_empty_message_raises() -> None:
    provider = FakeProvider()
    orchestrator = AgentOrchestrator(provider=provider)

    with pytest.raises(OrchestratorError) as exc:
        await orchestrator.chat("")
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_orchestrator_chat_whitespace_message_raises() -> None:
    provider = FakeProvider()
    orchestrator = AgentOrchestrator(provider=provider)

    with pytest.raises(OrchestratorError) as exc:
        await orchestrator.chat("   ")
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_orchestrator_chat_message_too_long_raises() -> None:
    provider = FakeProvider()
    orchestrator = AgentOrchestrator(provider=provider)

    with (
        patch("app.agent.orchestrator.settings.CHAT_MAX_INPUT_TOKENS", 10),
        pytest.raises(OrchestratorError) as exc,
    ):
        await orchestrator.chat("uma mensagem bem longa que excede dez caracteres")
    assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_orchestrator_chat_provider_not_configured_raises() -> None:
    provider = FakeProvider(configured=False)
    orchestrator = AgentOrchestrator(provider=provider)

    with pytest.raises(OrchestratorError):
        await orchestrator.chat("Oi")


@pytest.mark.asyncio
async def test_orchestrator_chat_provider_error_raises() -> None:
    provider = FakeProvider(
        error=AIProviderError("falha", provider="fake", status_code=502)
    )
    orchestrator = AgentOrchestrator(provider=provider)

    with pytest.raises(OrchestratorError) as exc:
        await orchestrator.chat("Oi")
    assert exc.value.status_code == 502


@pytest.mark.asyncio
async def test_orchestrator_chat_empty_content_raises() -> None:
    provider = FakeProvider(response_content="")
    orchestrator = AgentOrchestrator(provider=provider)

    with pytest.raises(OrchestratorError) as exc:
        await orchestrator.chat("Oi")
    assert exc.value.status_code == 502


# ---------------------------------------------------------------------------
# Endpoint via TestClient (mockando get_provider)
# ---------------------------------------------------------------------------


def _patch_provider(response_content: str = "Olá, tudo bem!") -> MagicMock:
    """Cria um mock de get_provider que retorna um FakeProvider."""
    mock_provider = FakeProvider(response_content=response_content)
    mock_get = MagicMock(return_value=mock_provider)
    return mock_get


def test_chat_endpoint_success() -> None:
    with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
        client = TestClient(app)
        response = client.post(
            "/api/v1/chat",
            json={"message": "Oi, Gabizinha!"},
        )
    assert response.status_code == 200
    data = response.json()
    assert "conversation_id" in data
    assert data["provider"] == "fake"
    assert data["tools_used"] == []
    assert data["sources"] == []


def test_chat_endpoint_empty_message_422() -> None:
    """String vazia falha na validação do schema Pydantic (min_length=1)."""
    with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
        client = TestClient(app)
        response = client.post(
            "/api/v1/chat",
            json={"message": ""},
        )
    assert response.status_code == 422


def test_chat_endpoint_missing_message_422() -> None:
    with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
        client = TestClient(app)
        response = client.post(
            "/api/v1/chat",
            json={},
        )
    assert response.status_code == 422


def test_chat_endpoint_with_conversation_id() -> None:
    with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
        client = TestClient(app)
        conv_id = "550e8400-e29b-41d4-a716-446655440000"
        response = client.post(
            "/api/v1/chat",
            json={"message": "Oi", "conversation_id": conv_id},
        )
    assert response.status_code == 200
    data = response.json()
    assert data["conversation_id"] == conv_id


def test_chat_endpoint_provider_error_502() -> None:
    error_provider = FakeProvider(
        error=AIProviderError("falha", provider="fake", status_code=502)
    )
    with patch("app.agent.orchestrator.get_provider", return_value=error_provider):
        client = TestClient(app)
        response = client.post(
            "/api/v1/chat",
            json={"message": "Oi"},
        )
    assert response.status_code == 502


def test_chat_endpoint_unknown_error_500() -> None:
    """Erro inesperado não vaza detalhes internos ao cliente."""
    broken_provider = FakeProvider(error=RuntimeError("bug inesperado"))
    with patch("app.agent.orchestrator.get_provider", return_value=broken_provider):
        client = TestClient(app)
        response = client.post(
            "/api/v1/chat",
            json={"message": "Oi"},
        )
    assert response.status_code == 500
    data = response.json()
    assert "bug inesperado" not in str(data)
    assert "Erro interno" in str(data)
