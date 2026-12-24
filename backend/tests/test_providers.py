"""Testes dos provedores de IA (Fase 2).

Todos os testes usam mocks; nenhuma chave de API real nem serviço local é
exigido.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest
from openai import APIConnectionError, APIError, APITimeoutError, RateLimitError

from app.core.config import Settings
from app.providers.base import AIProviderError
from app.providers.nvidia import NVIDIAProvider
from app.providers.ollama import OllamaProvider
from app.providers.registry import get_provider, list_available_providers

# ---------------------------------------------------------------------------
# Exceções fake para teste
#
# As exceções reais do openai v1 têm construtores rígidos (exigem response
# com .request, não aceitam body/response, etc.). Para os testes basta que a
# exceção seja instância da classe do openai, para que os blocos ``except``
# do provedor a capturem. Chamamos ``Exception.__init__`` diretamente para
# evitar a validação do construtor original.
# ---------------------------------------------------------------------------


class _FakeRateLimitError(RateLimitError):
    def __init__(self, message: str = "rate limited") -> None:
        Exception.__init__(self, message)
        self.status_code = 429
        self.response = None
        self.body = None


class _FakeAPITimeoutError(APITimeoutError):
    def __init__(self, message: str = "timeout") -> None:
        Exception.__init__(self, message)


class _FakeAPIConnectionError(APIConnectionError):
    def __init__(self, message: str = "conexão falhou") -> None:
        Exception.__init__(self, message)


class _FakeAPIError(APIError):
    def __init__(self, message: str = "erro genérico") -> None:
        Exception.__init__(self, message)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def make_settings(**overrides) -> Settings:
    """Cria uma instância de Settings isolada (não lê .env/global)."""
    return Settings(**overrides)


def make_nvidia_response(content: str = "Olá, mundo!") -> MagicMock:
    """Constrói uma resposta simulada do SDK OpenAI (NVIDIA)."""
    message = MagicMock()
    message.content = content
    message.role = "assistant"

    choice = MagicMock()
    choice.message = message

    response = MagicMock()
    response.choices = [choice]
    response.model = "nvidia/nemotron"
    return response


def make_ollama_response(content: str = "Olá!") -> MagicMock:
    """Constrói uma resposta simulada do Ollama."""
    response = MagicMock()
    response.json = lambda: {
        "model": "llama3",
        "message": {"role": "assistant", "content": content},
    }
    response.raise_for_status = lambda: None
    response.status_code = 200
    return response


# ---------------------------------------------------------------------------
# NVIDIAProvider
# ---------------------------------------------------------------------------


def test_nvidia_provider_name_and_model() -> None:
    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
    )
    assert provider.name == "nvidia"
    assert provider.model == "nvidia/nemotron"


def test_nvidia_provider_is_configured_true() -> None:
    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
    )
    assert provider.is_configured is True


def test_nvidia_provider_is_configured_false_when_missing_key() -> None:
    provider = NVIDIAProvider(
        api_key="",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
    )
    assert provider.is_configured is False


def test_nvidia_provider_is_configured_false_when_missing_model() -> None:
    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="",
    )
    assert provider.is_configured is False


def test_nvidia_chat_completion_raises_when_not_configured() -> None:
    provider = NVIDIAProvider(api_key="", base_url="", model="")
    with pytest.raises(AIProviderError) as exc:
        import asyncio

        asyncio.run(provider.chat_completion([{"role": "user", "content": "Oi"}]))
    assert exc.value.provider == "nvidia"


@pytest.mark.asyncio
async def test_nvidia_chat_completion_success() -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(return_value=make_nvidia_response())

    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
        client=mock_client,
    )

    result = await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert result["content"] == "Olá, mundo!"
    assert result["provider"] == "nvidia"
    mock_client.chat.completions.create.assert_awaited_once()


@pytest.mark.asyncio
async def test_nvidia_chat_completion_rate_limit() -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=_FakeRateLimitError())

    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc.value.provider == "nvidia"
    assert exc.value.status_code == 429


@pytest.mark.asyncio
async def test_nvidia_chat_completion_timeout() -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=_FakeAPITimeoutError())

    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc.value.provider == "nvidia"
    assert exc.value.status_code == 504


@pytest.mark.asyncio
async def test_nvidia_chat_completion_connection_error() -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(
        side_effect=_FakeAPIConnectionError()
    )

    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc.value.provider == "nvidia"
    assert exc.value.status_code == 502


@pytest.mark.asyncio
async def test_nvidia_chat_completion_generic_api_error() -> None:
    mock_client = MagicMock()
    mock_client.chat.completions.create = AsyncMock(side_effect=_FakeAPIError())

    provider = NVIDIAProvider(
        api_key="sk-test",
        base_url="https://integrate.api.nvidia.com/v1",
        model="nvidia/nemotron",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc.value.provider == "nvidia"


# ---------------------------------------------------------------------------
# OllamaProvider
# ---------------------------------------------------------------------------


def test_ollama_provider_name_and_model() -> None:
    provider = OllamaProvider(
        base_url="http://localhost:11434",
        model="llama3",
    )
    assert provider.name == "ollama"
    assert provider.model == "llama3"


def test_ollama_provider_is_configured_true() -> None:
    provider = OllamaProvider(base_url="http://localhost:11434", model="llama3")
    assert provider.is_configured is True


def test_ollama_provider_is_configured_false_when_missing_model() -> None:
    provider = OllamaProvider(base_url="http://localhost:11434", model="")
    assert provider.is_configured is False


def test_ollama_chat_completion_raises_when_not_configured() -> None:
    provider = OllamaProvider(base_url="", model="")
    with pytest.raises(AIProviderError) as exc:
        import asyncio

        asyncio.run(provider.chat_completion([{"role": "user", "content": "Oi"}]))
    assert exc.value.provider == "ollama"


@pytest.mark.asyncio
async def test_ollama_chat_completion_success() -> None:
    mock_client = MagicMock()
    mock_client.post = AsyncMock(return_value=make_ollama_response())

    provider = OllamaProvider(
        base_url="http://localhost:11434",
        model="llama3",
        client=mock_client,
    )

    result = await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert result["content"] == "Olá!"
    assert result["provider"] == "ollama"
    mock_client.post.assert_awaited_once()


@pytest.mark.asyncio
async def test_ollama_chat_completion_rate_limit() -> None:
    request = httpx.Request("POST", "http://localhost:11434/api/chat")
    response = httpx.Response(429, request=request)
    exc = httpx.HTTPStatusError("rate limited", request=request, response=response)

    mock_client = MagicMock()
    mock_client.post = AsyncMock(side_effect=exc)

    provider = OllamaProvider(
        base_url="http://localhost:11434",
        model="llama3",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc_info:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc_info.value.provider == "ollama"
    assert exc_info.value.status_code == 429


@pytest.mark.asyncio
async def test_ollama_chat_completion_timeout() -> None:
    mock_client = MagicMock()
    mock_client.post = AsyncMock(side_effect=httpx.TimeoutException("timeout"))

    provider = OllamaProvider(
        base_url="http://localhost:11434",
        model="llama3",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc_info:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc_info.value.provider == "ollama"
    assert exc_info.value.status_code == 504


@pytest.mark.asyncio
async def test_ollama_chat_completion_connection_error() -> None:
    mock_client = MagicMock()
    mock_client.post = AsyncMock(side_effect=httpx.ConnectError("conexão recusada"))

    provider = OllamaProvider(
        base_url="http://localhost:11434",
        model="llama3",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc_info:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc_info.value.provider == "ollama"
    assert exc_info.value.status_code == 502


@pytest.mark.asyncio
async def test_ollama_chat_completion_invalid_json() -> None:
    mock_response = MagicMock()
    mock_response.raise_for_status = lambda: None
    mock_response.json = MagicMock(side_effect=ValueError("not json"))
    mock_response.status_code = 200

    mock_client = MagicMock()
    mock_client.post = AsyncMock(return_value=mock_response)

    provider = OllamaProvider(
        base_url="http://localhost:11434",
        model="llama3",
        client=mock_client,
    )

    with pytest.raises(AIProviderError) as exc_info:
        await provider.chat_completion([{"role": "user", "content": "Oi"}])

    assert exc_info.value.provider == "ollama"
    assert exc_info.value.status_code == 502


# ---------------------------------------------------------------------------
# Registry / factory
# ---------------------------------------------------------------------------


def test_list_available_providers() -> None:
    providers = list_available_providers()
    assert "nvidia" in providers
    assert "ollama" in providers


def test_get_provider_nvidia_from_settings() -> None:
    cfg = make_settings(
        AI_PROVIDER="nvidia",
        NVIDIA_API_KEY="sk-test",
        NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1",
        NVIDIA_MODEL="nvidia/nemotron",
    )
    provider = get_provider(settings_obj=cfg)
    assert isinstance(provider, NVIDIAProvider)
    assert provider.name == "nvidia"


def test_get_provider_ollama_from_settings() -> None:
    cfg = make_settings(
        AI_PROVIDER="ollama",
        OLLAMA_BASE_URL="http://localhost:11434",
        OLLAMA_MODEL="llama3",
    )
    provider = get_provider(settings_obj=cfg)
    assert isinstance(provider, OllamaProvider)
    assert provider.name == "ollama"


def test_get_provider_unknown_raises() -> None:
    cfg = make_settings(AI_PROVIDER="inexistente")
    with pytest.raises(AIProviderError) as exc:
        get_provider(settings_obj=cfg)
    assert exc.value.provider == "inexistente"


def test_get_provider_not_configured_raises() -> None:
    cfg = make_settings(
        AI_PROVIDER="nvidia",
        NVIDIA_API_KEY="",
        NVIDIA_BASE_URL="",
        NVIDIA_MODEL="",
    )
    with pytest.raises(AIProviderError) as exc:
        get_provider(settings_obj=cfg)
    assert exc.value.provider == "nvidia"


def test_get_provider_explicit_name_overrides_settings() -> None:
    cfg = make_settings(
        AI_PROVIDER="ollama",
        OLLAMA_BASE_URL="http://localhost:11434",
        OLLAMA_MODEL="llama3",
        NVIDIA_API_KEY="sk-test",
        NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1",
        NVIDIA_MODEL="nvidia/nemotron",
    )
    provider = get_provider(name="nvidia", settings_obj=cfg)
    assert isinstance(provider, NVIDIAProvider)
