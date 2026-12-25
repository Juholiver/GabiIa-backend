"""Provedor Ollama (IA local via HTTP).

Comunica-se com o Ollama através da API ``/api/chat``. Não exige SDK oficial;
usa httpx para chamadas assíncronas.
"""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings
from app.providers.base import AIProvider, AIProviderError


class OllamaProvider(AIProvider):
    """Provedor de IA local baseado no Ollama."""

    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._base_url = (base_url or settings.OLLAMA_BASE_URL).rstrip("/")
        self._model = model if model is not None else settings.OLLAMA_MODEL
        self._client = client or httpx.AsyncClient(base_url=self._base_url)

    @property
    def name(self) -> str:
        return "ollama"

    @property
    def model(self) -> str:
        return self._model

    @property
    def is_configured(self) -> bool:
        return bool(self._base_url and self._model)

    async def chat_completion(  # noqa: C901 - complexidade existente da Fase 2
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        if not self.is_configured:
            raise AIProviderError(
                "Provedor Ollama não configurado: defina OLLAMA_BASE_URL e OLLAMA_MODEL.",
                provider="ollama",
            )

        payload: dict[str, Any] = {
            "model": model or self._model,
            "messages": messages,
            "stream": False,
        }
        if temperature is not None:
            payload["temperature"] = temperature
        if max_tokens is not None:
            payload["num_predict"] = max_tokens

        try:
            response = await self._client.post(
                "/api/chat",
                json=payload,
                timeout=timeout,
            )
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code if exc.response is not None else None
            if status == 429:
                raise AIProviderError(
                    "Limite de requisições do Ollama excedido. Tente novamente em instantes.",
                    provider="ollama",
                    status_code=429,
                ) from exc
            raise AIProviderError(
                f"Ollama retornou erro HTTP {status}.",
                provider="ollama",
                status_code=status,
            ) from exc
        except httpx.TimeoutException as exc:
            raise AIProviderError(
                "Timeout na requisição ao Ollama.",
                provider="ollama",
                status_code=504,
            ) from exc
        except httpx.ConnectError as exc:
            raise AIProviderError(
                "Não foi possível conectar ao Ollama. Verifique se o serviço está rodando.",
                provider="ollama",
                status_code=502,
            ) from exc
        except httpx.RequestError as exc:
            raise AIProviderError(
                f"Erro de requisição ao Ollama: {exc}",
                provider="ollama",
                status_code=502,
            ) from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise AIProviderError(
                "Resposta inválida do Ollama (não é JSON).",
                provider="ollama",
                status_code=502,
            ) from exc

        message = data.get("message", {})
        content = message.get("content", "")
        if not content:
            raise AIProviderError(
                "Resposta do Ollama não contém conteúdo.",
                provider="ollama",
                status_code=502,
            )

        return {
            "content": content,
            "role": message.get("role", "assistant"),
            "model": data.get("model", self._model),
            "provider": "ollama",
        }
