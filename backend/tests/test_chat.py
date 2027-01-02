"""Testes do endpoint de chat e do AgentOrchestrator (Fase 3 e 7).

Todos os testes usam mocks; nenhuma chave de API real nem serviço local é
exigido. A dependência do banco de dados é mockada nos testes de endpoint.
A autenticação JWT é simulada com um token de teste.
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from jose import jwt

from app.agent.orchestrator import AgentOrchestrator, OrchestratorError
from app.api.deps import get_db
from app.auth.dependencies import get_current_user
from app.core.config import Settings
from app.main import app
from app.providers.base import AIProvider, AIProviderError

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_settings(**overrides) -> Settings:
    """Cria uma instância de Settings isolada (não lê .env/global)."""
    return Settings(**overrides)


def _make_test_token(user_id: str = "test-user-1") -> str:
    """Gera um token JWT de teste para autenticação nos endpoints."""
    return jwt.encode(
        {"sub": user_id, "username": "testuser"},
        "test-secret-key",
        algorithm="HS256",
    )


def _auth_headers() -> dict[str, str]:
    """Retorna headers com token JWT de autenticação."""
    return {"Authorization": f"Bearer {_make_test_token()}"}


def _override_get_db(mock_session: MockAsyncSession) -> None:
    """Faz override da dependência get_db para não conectar ao banco real."""

    async def _mock_get_db():
        yield mock_session

    app.dependency_overrides[get_db] = _mock_get_db


class MockAsyncSession:
    """Mock de AsyncSession para testes sem banco real."""

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def execute(self, *args, **kwargs):
        result = MagicMock()
        # Por padrão, nenhuma linha encontrada (scalar_one_or_none retorna None)
        result.scalar_one_or_none = MagicMock(return_value=None)
        # scalars().all() retorna lista vazia
        scalars_mock = MagicMock()
        scalars_mock.all = MagicMock(return_value=[])
        result.scalars = MagicMock(return_value=scalars_mock)
        return result

    def add(self, obj):
        pass

    async def close(self):
        pass

    async def commit(self):
        pass

    async def refresh(self, obj):
        pass


def _get_mock_session() -> MockAsyncSession:
    return MockAsyncSession()


def _clear_overrides() -> None:
    app.dependency_overrides.clear()


def _override_get_current_user(user_id: str = "test-user-1") -> None:
    """Faz override da dependência get_current_user para testes."""

    async def _mock_get_current_user():
        return user_id

    app.dependency_overrides[get_current_user] = _mock_get_current_user


# ---------------------------------------------------------------------------
# FakeProvider
# ---------------------------------------------------------------------------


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
    provider = FakeProvider(error=AIProviderError("falha", provider="fake", status_code=502))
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
# Mood (Fase 0 - campo mood no /chat)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_orchestrator_extracts_mood_feliz() -> None:
    """Marcador MOOD: feliz é removido da mensagem e devolvido à parte."""
    provider = FakeProvider(response_content="Que bacana! Adorei sua ideia! 😍\n\nMOOD: feliz")
    orchestrator = AgentOrchestrator(provider=provider)

    result = await orchestrator.chat("Você é incrível!")

    assert result["mood"] == "feliz"
    assert "MOOD" not in result["message"]
    assert "Que bacana!" in result["message"]


@pytest.mark.asyncio
async def test_orchestrator_extracts_mood_brava() -> None:
    provider = FakeProvider(response_content="Olha... 😤 Vou ajudar do mesmo jeito.\nMOOD: brava")
    orchestrator = AgentOrchestrator(provider=provider)

    result = await orchestrator.chat("Faz logo, você é burra")

    assert result["mood"] == "brava"
    assert "MOOD" not in result["message"]


@pytest.mark.asyncio
async def test_orchestrator_defaults_mood_when_marker_missing() -> None:
    """Sem marcador, o mood padrão é 'normal' (compatível com respostas antigas)."""
    provider = FakeProvider(response_content="A resposta é 42.")
    orchestrator = AgentOrchestrator(provider=provider)

    result = await orchestrator.chat("Quanto é 6 x 7?")

    assert result["mood"] == "normal"
    assert result["message"] == "A resposta é 42."


@pytest.mark.asyncio
async def test_orchestrator_invalid_mood_value_falls_back_to_normal() -> None:
    """Valor inválido é normalizado para 'normal', mas a linha sai da mensagem."""
    provider = FakeProvider(response_content="Entendi.\nMOOD: euforico")
    orchestrator = AgentOrchestrator(provider=provider)

    result = await orchestrator.chat("Oi")

    assert result["mood"] == "normal"
    assert "MOOD" not in result["message"]


@pytest.mark.asyncio
async def test_orchestrator_mood_is_case_insensitive() -> None:
    provider = FakeProvider(response_content="Tudo certo!\nMOOD: FELIZ")
    orchestrator = AgentOrchestrator(provider=provider)

    result = await orchestrator.chat("Oi")

    assert result["mood"] == "feliz"


@pytest.mark.asyncio
async def test_orchestrator_mood_marker_with_crlf_is_removed() -> None:
    """Marcador em linha com fim de linha CRLF (\\r\\n) também é extraído."""
    provider = FakeProvider(
        response_content="Aaaah, obrigada! 😍\r\n\r\nMOOD: feliz\r\n"
    )
    orchestrator = AgentOrchestrator(provider=provider)

    result = await orchestrator.chat("Você é muito atenciosa")

    assert result["mood"] == "feliz"
    assert "MOOD" not in result["message"]
    assert "Aaaah" in result["message"]


@pytest.mark.asyncio
async def test_orchestrator_mood_only_response_raises_502() -> None:
    """Resposta contendo apenas o marcador não conta como conteúdo."""
    provider = FakeProvider(response_content="MOOD: normal")
    orchestrator = AgentOrchestrator(provider=provider)

    with pytest.raises(OrchestratorError) as exc:
        await orchestrator.chat("Oi")
    assert exc.value.status_code == 502


def test_chat_endpoint_returns_mood_field() -> None:
    """O /chat devolve 'mood' (padrão 'normal' quando o modelo não envia)."""
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    _override_get_current_user()
    try:
        provider = FakeProvider(response_content="Olá! Em que posso ajudar?\nMOOD: feliz")
        with patch("app.agent.orchestrator.get_provider", return_value=provider):
            client = TestClient(app)
            response = client.post(
                "/api/v1/chat",
                json={"message": "Oi, Gabizinha!"},
                headers=_auth_headers(),
            )
    finally:
        _clear_overrides()
    assert response.status_code == 200
    data = response.json()
    assert data["mood"] == "feliz"
    assert "MOOD" not in data["message"]


# ---------------------------------------------------------------------------
# Endpoint via TestClient (mockando get_provider e get_db)
# ---------------------------------------------------------------------------


def test_chat_endpoint_success() -> None:
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    _override_get_current_user()
    try:
        with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
            client = TestClient(app)
            response = client.post(
                "/api/v1/chat",
                json={"message": "Oi, Gabizinha!"},
                headers=_auth_headers(),
            )
    finally:
        _clear_overrides()
    assert response.status_code == 200
    data = response.json()
    assert "conversation_id" in data
    assert data["provider"] == "fake"
    assert data["tools_used"] == []
    assert data["sources"] == []


def test_chat_endpoint_no_auth_401() -> None:
    """Requisição sem token JWT deve retornar 401."""
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    try:
        with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
            client = TestClient(app)
            response = client.post(
                "/api/v1/chat",
                json={"message": "Oi, Gabizinha!"},
            )
    finally:
        _clear_overrides()
    assert response.status_code == 401


def test_chat_endpoint_empty_message_422() -> None:
    """String vazia falha na validação do schema Pydantic (min_length=1)."""
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    _override_get_current_user()
    try:
        with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
            client = TestClient(app)
            response = client.post(
                "/api/v1/chat",
                json={"message": ""},
                headers=_auth_headers(),
            )
    finally:
        _clear_overrides()
    assert response.status_code == 422


def test_chat_endpoint_missing_message_422() -> None:
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    _override_get_current_user()
    try:
        with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
            client = TestClient(app)
            response = client.post(
                "/api/v1/chat",
                json={},
                headers=_auth_headers(),
            )
    finally:
        _clear_overrides()
    assert response.status_code == 422


def test_chat_endpoint_with_conversation_id() -> None:
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    _override_get_current_user()
    try:
        with patch("app.agent.orchestrator.get_provider", return_value=FakeProvider()):
            client = TestClient(app)
            conv_id = "550e8400-e29b-41d4-a716-446655440000"
            response = client.post(
                "/api/v1/chat",
                json={"message": "Oi", "conversation_id": conv_id},
                headers=_auth_headers(),
            )
    finally:
        _clear_overrides()
    assert response.status_code == 200
    data = response.json()
    assert data["conversation_id"] is not None  # ID gerado ou reutilizado


def test_chat_endpoint_provider_error_502() -> None:
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    _override_get_current_user()
    try:
        error_provider = FakeProvider(error=AIProviderError("falha", provider="fake", status_code=502))
        with patch("app.agent.orchestrator.get_provider", return_value=error_provider):
            client = TestClient(app)
            response = client.post(
                "/api/v1/chat",
                json={"message": "Oi"},
                headers=_auth_headers(),
            )
    finally:
        _clear_overrides()
    assert response.status_code == 502


def test_chat_endpoint_unknown_error_500() -> None:
    """Erro inesperado não vaza detalhes internos ao cliente."""
    mock_session = _get_mock_session()
    _override_get_db(mock_session)
    _override_get_current_user()
    try:
        broken_provider = FakeProvider(error=RuntimeError("bug inesperado"))
        with patch("app.agent.orchestrator.get_provider", return_value=broken_provider):
            client = TestClient(app)
            response = client.post(
                "/api/v1/chat",
                json={"message": "Oi"},
                headers=_auth_headers(),
            )
    finally:
        _clear_overrides()
    assert response.status_code == 500
    data = response.json()
    assert "bug inesperado" not in str(data)
    assert "Erro interno" in str(data)
