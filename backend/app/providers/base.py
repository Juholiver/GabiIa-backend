"""Contrato comum para provedores de IA (Fase 2).

Define a interface abstrata que todo provedor (NVIDIA, Ollama, ...) deve
implementar, além do erro tipado de provedor.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class AIProviderError(Exception):
    """Erro genérico de provedor de IA.

    Nunca expõe stack traces nem chaves de API ao cliente.
    """

    def __init__(
        self,
        message: str,
        *,
        provider: str,
        status_code: int | None = None,
    ) -> None:
        super().__init__(message)
        self.provider = provider
        self.status_code = status_code


class AIProvider(ABC):
    """Interface abstrata para provedores de IA."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome curto do provedor (ex: ``nvidia``, ``ollama``)."""

    @property
    @abstractmethod
    def model(self) -> str:
        """Modelo configurado para este provedor."""

    @property
    @abstractmethod
    def is_configured(self) -> bool:
        """Indica se o provedor está configurado e pronto para uso."""

    @abstractmethod
    async def chat_completion(
        self,
        messages: list[dict[str, Any]],
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Executa uma conclusão de chat.

        Retorna um dicionário normalizado com, no mínimo, a chave ``content``
        contendo a resposta textual do modelo.
        """
