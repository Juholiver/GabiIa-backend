"""Ferramenta de busca de clima (Fase 5).

Placeholder: não faz chamada HTTP real. Retorna dados simulados para
demonstrar o fluxo de tool calling. Em uma fase futura, pode ser integrada
a um provedor de clima real.
"""

from __future__ import annotations

from typing import Any

from pydantic import Field

from app.tools.base import Tool, ToolArguments, ToolResult


class WeatherArguments(ToolArguments):
    city: str = Field(..., description="Nome da cidade.")
    units: str = Field(default="celsius", description="Unidade: celsius ou fahrenheit.")


class SearchWeatherTool(Tool):
    """Ferramenta simulada de busca de clima."""

    @property
    def name(self) -> str:
        return "search_weather"

    @property
    def description(self) -> str:
        return "Busca informações de clima para uma cidade (dados simulados)."

    @property
    def required_permissions(self) -> list[str]:
        return []

    def _build_arguments_model(self) -> type[ToolArguments] | None:
        return WeatherArguments

    async def execute(self, arguments: dict[str, Any]) -> ToolResult:
        validated = self.validate_arguments(arguments)
        city = validated.city  # type: ignore[attr-defined]
        units = validated.units  # type: ignore[attr-defined]

        # Dados simulados (placeholder)
        return ToolResult(
            success=True,
            data={
                "city": city,
                "temperature": 22,
                "units": units,
                "condition": "ensolarado",
                "source": "simulado",
            },
        )
