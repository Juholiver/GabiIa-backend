"""Registro central de ferramentas (Fase 5).

Mantém o mapeamento entre nomes de ferramentas e suas instâncias, expõe
operações de registro, listagem, obtenção e execução validadas. Somente
ferramentas na allowlist do backend podem ser executadas.
"""

from __future__ import annotations

import asyncio
import time
from typing import Any

from app.core.config import settings
from app.tools.base import Tool, ToolError, ToolResult


class ToolRegistry:
    """Registro central de ferramentas disponíveis."""

    def __init__(self, allowed_tools: list[str] | None = None) -> None:
        self._allowed_tools = allowed_tools or settings.allowed_tools_list
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Registra uma ferramenta no registro.

        Raises:
            ValueError: se uma ferramenta com o mesmo nome já estiver registrada.
        """
        if tool.name in self._tools:
            raise ValueError(f"Ferramenta já registrada: {tool.name}")
        self._tools[tool.name] = tool

    def unregister(self, name: str) -> None:
        """Remove uma ferramenta do registro."""
        self._tools.pop(name, None)

    def get(self, name: str) -> Tool | None:
        """Retorna a ferramenta pelo nome, se existir."""
        return self._tools.get(name)

    def list_tools(self) -> list[dict[str, Any]]:
        """Retorna informações públicas de todas as ferramentas registradas."""
        return [tool.info for tool in self._tools.values()]

    def list_allowed_tools(self) -> list[str]:
        """Retorna os nomes das ferramentas registradas e na allowlist."""
        return [
            name
            for name, tool in self._tools.items()
            if tool.is_allowed(self._allowed_tools)
        ]

    def is_allowed(self, name: str) -> bool:
        """Verifica se uma ferramenta está registrada e na allowlist."""
        tool = self._tools.get(name)
        return tool is not None and tool.is_allowed(self._allowed_tools)

    async def execute(
        self,
        name: str,
        arguments: dict[str, Any],
        *,
        max_execution_seconds: float | None = None,
    ) -> ToolResult:
        """Executa uma ferramenta registrada e autorizada.

        Valida os argumentos com Pydantic, verifica a allowlist e aplica
        limites de execução antes de chamar o handler.

        Args:
            name: nome da ferramenta.
            arguments: argumentos para execução.
            max_execution_seconds: tempo máximo de execução (sobrescreve config).

        Returns:
            ToolResult padronizado.

        Raises:
            ToolError: se a ferramenta não for encontrada, não estiver autorizada,
                ou os argumentos forem inválidos.
        """
        tool = self._tools.get(name)
        if tool is None:
            raise ToolError(
                f"Ferramenta não registrada: {name}",
                tool_name=name,
            )

        if not tool.is_allowed(self._allowed_tools):
            raise ToolError(
                f"Ferramenta '{name}' não está autorizada.",
                tool_name=name,
            )

        # Valida argumentos com Pydantic
        tool.validate_arguments(arguments)

        timeout = (
            max_execution_seconds
            if max_execution_seconds is not None
            else settings.TOOL_MAX_EXECUTION_SECONDS
        )

        start = time.perf_counter()
        try:
            result = await asyncio.wait_for(
                tool.execute(arguments),
                timeout=timeout,
            )
        except TimeoutError:
            elapsed_ms = (time.perf_counter() - start) * 1000
            return ToolResult(
                success=False,
                error=f"Tempo limite excedido ao executar '{name}' ({timeout}s).",
                execution_time_ms=round(elapsed_ms, 2),
            )
        except ToolError:
            raise
        except Exception as exc:  # noqa: BLE001
            elapsed_ms = (time.perf_counter() - start) * 1000
            return ToolResult(
                success=False,
                error=f"Erro interno ao executar '{name}': {exc}",
                execution_time_ms=round(elapsed_ms, 2),
            )

        elapsed_ms = (time.perf_counter() - start) * 1000
        result.execution_time_ms = round(elapsed_ms, 2)

        # Limita o tamanho do retorno
        if result.data is not None:
            data_str = str(result.data)
            if len(data_str) > settings.TOOL_MAX_RETURN_CHARS:
                result.data = data_str[: settings.TOOL_MAX_RETURN_CHARS] + "..."

        return result
