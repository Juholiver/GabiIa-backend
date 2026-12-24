"""Camada base de ferramentas (Fase 5).

Define o contrato central de ferramentas: nome, descrição, schema de
argumentos (Pydantic), handler e permissões. As ferramentas são executadas
somente se estiverem registradas na allowlist do backend.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field, ValidationError


class ToolResult(BaseModel):
    """Resultado padronizado de execução de uma ferramenta."""

    success: bool = Field(
        ...,
        description="Indica se a execução foi bem-sucedida.",
    )
    data: Any = Field(
        default=None,
        description="Dados retornados pela ferramenta (sucesso) ou mensagem de erro (falha).",
    )
    error: str | None = Field(
        default=None,
        description="Mensagem de erro em caso de falha.",
    )
    execution_time_ms: float | None = Field(
        default=None,
        description="Tempo de execução em milissegundos.",
    )


class ToolError(Exception):
    """Erro de execução de ferramenta."""

    def __init__(self, message: str, *, tool_name: str | None = None) -> None:
        super().__init__(message)
        self.tool_name = tool_name


class ToolArguments(BaseModel):
    """Classe base para argumentos de ferramentas. Será estendida por cada ferramenta."""


class Tool(ABC):
    """Contrato abstrato para uma ferramenta registrada."""

    def __init__(self) -> None:
        self._arguments_model: type[ToolArguments] | None = (
            self._build_arguments_model()
        )

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome único da ferramenta."""

    @property
    @abstractmethod
    def description(self) -> str:
        """Descrição curta do que a ferramenta faz."""

    @property
    def arguments_schema(self) -> dict[str, Any] | None:
        """Schema JSON de argumentos (para exposição ao modelo de IA)."""
        if self._arguments_model is None:
            return None
        return self._arguments_model.model_json_schema()

    @property
    @abstractmethod
    def required_permissions(self) -> list[str]:
        """Lista de permissões necessárias para executar esta ferramenta."""

    @abstractmethod
    def _build_arguments_model(self) -> type[ToolArguments] | None:
        """Constrói o modelo Pydantic de argumentos para esta ferramenta."""

    @abstractmethod
    async def execute(self, arguments: dict[str, Any]) -> ToolResult:
        """Executa a ferramenta com os argumentos fornecidos.

        Os argumentos já devem ter sido validados pelo schema Pydantic.
        """

    def validate_arguments(self, arguments: dict[str, Any]) -> ToolArguments:
        """Valida os argumentos usando o modelo Pydantic da ferramenta.

        Raises:
            ToolError: se os argumentos forem inválidos.
        """
        if self._arguments_model is None:
            if arguments:
                raise ToolError(
                    f"Ferramenta '{self.name}' não aceita argumentos.",
                    tool_name=self.name,
                )
            return ToolArguments()  # type: ignore[call-arg]

        try:
            return self._arguments_model(**arguments)
        except ValidationError as exc:
            raise ToolError(
                f"Argumentos inválidos para '{self.name}': {exc}",
                tool_name=self.name,
            ) from exc

    def is_allowed(self, allowed_tools: list[str]) -> bool:
        """Verifica se esta ferramenta está na allowlist de ferramentas."""
        return self.name in allowed_tools

    @property
    def info(self) -> dict[str, Any]:
        """Retorna informações públicas da ferramenta (sem expor handler interno)."""
        return {
            "name": self.name,
            "description": self.description,
            "arguments_schema": self.arguments_schema,
            "required_permissions": self.required_permissions,
        }
