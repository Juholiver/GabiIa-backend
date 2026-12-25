"""Ferramenta de busca web (Fase 6).

Implementa busca na web real via HTTP usando um provedor configurável
(Brave Search API ou Tavily). Inclui proteção contra SSRF, timeout,
tratamento de erro, deduplicação e validação de argumentos.

Conteúdo recuperado da web é tratado como dado não confiável.
"""

from __future__ import annotations

import ipaddress
from typing import Any
from urllib.parse import urlencode, urlparse

import httpx
from pydantic import Field

from app.core.config import settings
from app.tools.base import Tool, ToolArguments, ToolResult

# Domínios e IPs bloqueados para prevenir SSRF.
_BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
_BLOCKED_SCHEMES = {"http", "https"}


def _is_private_or_blocked(url: str) -> bool:
    """Verifica se a URL aponta para endereço privado/bloqueado (SSRF)."""
    try:
        parsed = urlparse(url)
    except ValueError:
        return True

    scheme = parsed.scheme.lower()
    if scheme not in _BLOCKED_SCHEMES:
        return True

    host = parsed.hostname or ""
    if host.lower() in _BLOCKED_HOSTS:
        return True

    # Verifica IPs privados, link-local e loopback.
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return True
    except ValueError:
        # Não é IP; permite nomes de domínio públicos.
        pass

    return False


class SearchWebArguments(ToolArguments):
    query: str = Field(..., min_length=1, max_length=500, description="Termo de busca.")
    max_results: int = Field(
        default=5, ge=1, le=10, description="Número máximo de resultados."
    )


class SearchWebTool(Tool):
    """Ferramenta de busca web real via HTTP."""

    @property
    def name(self) -> str:
        return "search_web"

    @property
    def description(self) -> str:
        return "Busca informações na web e retorna resultados com título, resumo, URL, fonte e data."

    @property
    def required_permissions(self) -> list[str]:
        return []

    def _build_arguments_model(self) -> type[ToolArguments] | None:
        return SearchWebArguments

    async def execute(self, arguments: dict[str, Any]) -> ToolResult:
        validated = self.validate_arguments(arguments)
        query = validated.query  # type: ignore[attr-defined]
        max_results = validated.max_results  # type: ignore[attr-defined]

        provider = settings.WEB_SEARCH_PROVIDER.strip().lower()
        api_key = settings.WEB_SEARCH_API_KEY.strip()
        base_url = settings.WEB_SEARCH_BASE_URL.strip()

        if provider == "none" or not api_key:
            return ToolResult(
                success=False,
                error=(
                    "Provedor de busca web não configurado. Defina WEB_SEARCH_PROVIDER "
                    "(brave|tavily) e WEB_SEARCH_API_KEY no ambiente."
                ),
            )

        try:
            if provider == "brave":
                return await self._brave_search(query, max_results, api_key, base_url)
            if provider == "tavily":
                return await self._tavily_search(query, max_results, api_key, base_url)
            return ToolResult(
                success=False,
                error=f"Provedor de busca web não suportado: '{provider}'. Use 'brave' ou 'tavily'.",
            )
        except httpx.TimeoutException:
            return ToolResult(
                success=False,
                error="Tempo limite excedido ao buscar na web.",
            )
        except httpx.ConnectError:
            return ToolResult(
                success=False,
                error="Não foi possível conectar ao provedor de busca web.",
            )
        except httpx.RequestError as exc:
            return ToolResult(
                success=False,
                error=f"Erro de requisição ao buscar na web: {exc}",
            )

    async def _brave_search(
        self,
        query: str,
        max_results: int,
        api_key: str,
        base_url: str,
    ) -> ToolResult:
        """Executa busca via Brave Search API."""
        params = {
            "q": query,
            "count": str(max_results),
            "search_lang": "pt-BR",
            "country": "BR",
        }
        url = f"{base_url.rstrip('/')}?{urlencode(params)}"

        if _is_private_or_blocked(url):
            return ToolResult(
                success=False,
                error="URL de busca bloqueada por política de segurança (SSRF).",
            )

        async with httpx.AsyncClient(
            timeout=settings.TOOL_MAX_EXECUTION_SECONDS
        ) as client:
            response = await client.get(
                url,
                headers={
                    "X-Subscription-Token": api_key,
                    "Accept": "application/json",
                },
            )
            response.raise_for_status()
            data = response.json()

        results = self._normalize_brave_results(data, max_results)
        return ToolResult(success=True, data={"results": results, "provider": "brave"})

    async def _tavily_search(
        self,
        query: str,
        max_results: int,
        api_key: str,
        base_url: str,
    ) -> ToolResult:
        """Executa busca via Tavily API."""
        payload = {
            "api_key": api_key,
            "query": query,
            "max_results": max_results,
            "search_depth": "basic",
            "include_answer": False,
        }

        if _is_private_or_blocked(base_url):
            return ToolResult(
                success=False,
                error="URL de busca bloqueada por política de segurança (SSRF).",
            )

        async with httpx.AsyncClient(
            timeout=settings.TOOL_MAX_EXECUTION_SECONDS
        ) as client:
            response = await client.post(base_url, json=payload)
            response.raise_for_status()
            data = response.json()

        results = self._normalize_tavily_results(data, max_results)
        return ToolResult(success=True, data={"results": results, "provider": "tavily"})

    @staticmethod
    def _normalize_brave_results(
        data: dict[str, Any], max_results: int
    ) -> list[dict[str, Any]]:
        """Normaliza resultados do Brave Search."""
        web_results = data.get("web", {}).get("results", [])
        normalized: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for item in web_results:
            url = item.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            normalized.append(
                {
                    "title": item.get("title", "") or "",
                    "snippet": item.get("description", "") or "",
                    "url": url,
                    "source": item.get("source", "") or "brave",
                    "date": item.get("age", "") or "",
                }
            )
            if len(normalized) >= max_results:
                break

        return normalized

    @staticmethod
    def _normalize_tavily_results(
        data: dict[str, Any], max_results: int
    ) -> list[dict[str, Any]]:
        """Normaliza resultados do Tavily."""
        results = data.get("results", [])
        normalized: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for item in results:
            url = item.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            normalized.append(
                {
                    "title": item.get("title", "") or "",
                    "snippet": item.get("content", "") or "",
                    "url": url,
                    "source": item.get("source", "") or "tavily",
                    "date": item.get("published_date", "") or "",
                }
            )
            if len(normalized) >= max_results:
                break

        return normalized
