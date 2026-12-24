"""Provedor NVIDIA API (compatível com OpenAI).

Usa o SDK OpenAI com ``base_url`` e ``modelo`` configuráveis por variável de
ambiente. Não hardcodeia nomes de modelo nem chaves de API.
"""

from __future__ import annotations

from typing import Any

from openai import (
    APIConnectionError,
    APIError,
    APITimeoutError,
    AsyncOpenAI,
    RateLimitError,
)

from app.core.config import settings
from app.providers.base import AIProvider, AIProviderError


class NVIDIAProvider(AIProvider):
    """Provedor de IA baseado na NVIDIA API (endpoint compatível com OpenAI)."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        client: AsyncOpenAI | None = None,
    ) -> None:
        self._api_key = api_key if api_key is not None else settings.NVIDIA_API_KEY
        self._base_url = base_url if base_url is not None else settings.NVIDIA_BASE_URL
        self._model = model if model is not None else settings.NVIDIA_MODEL
        self._client = client or AsyncOpenAI(
            api_key=self._api_key, base_url=self._base_url
        )

    @property
    def name(self) -> str:
        return "nvidia"

    @property
    def model(self) -> str:
        return self._model

    @property
    def is_configured(self) -> bool:
        return bool(self._api_key and self._base_url and self._model)

    async def chat_completion(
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
                "Provedor NVIDIA não configurado: defina NVIDIA_API_KEY, NVIDIA_BASE_URL e NVIDIA_MODEL.",
                provider="nvidia",
            )

        try:
            response = await self._client.chat.completions.create(
                model=model or self._model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
            )
        except RateLimitError as exc:
            raise AIProviderError(
                "Limite de requisições da NVIDIA excedido. Tente novamente em instantes.",
                provider="nvidia",
                status_code=429,
            ) from exc
        except APITimeoutError as exc:
            raise AIProviderError(
                "Timeout na requisição à NVIDIA API.",
                provider="nvidia",
                status_code=504,
            ) from exc
        except APIConnectionError as exc:
            raise AIProviderError(
                "Não foi possível conectar à NVIDIA API. Verifique a URL e a rede.",
                provider="nvidia",
                status_code=502,
            ) from exc
        except APIError as exc:
            raise AIProviderError(
                f"Erro na NVIDIA API: {exc!s}",
                provider="nvidia",
                status_code=getattr(exc, "status_code", None) or 500,
            ) from exc

        choice = response.choices[0]
        message = choice.message
        return {
            "content": message.content or "",
            "role": getattr(message, "role", "assistant"),
            "model": getattr(response, "model", self._model),
            "provider": "nvidia",
        }
