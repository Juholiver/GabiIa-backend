"""Ferramenta de busca de notícias (Fase 6).

Implementa busca de notícias real via HTTP usando um provedor configurável
(GNews ou NewsAPI). Inclui proteção contra SSRF, timeout, tratamento de erro,
deduplicação e validação de argumentos.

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

_BLOCKED_SCHEMES = {"http", "https"}
_BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}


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

    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            return True
    except ValueError:
        pass

    return False


class SearchNewsArguments(ToolArguments):
    query: str = Field(
        ..., min_length=1, max_length=500, description="Termo de busca de notícias."
    )
    max_results: int = Field(
        default=5, ge=1, le=10, description="Número máximo de resultados."
    )
    language: str = Field(default="pt", description="Idioma das notícias (ex: pt, en).")


class SearchNewsTool(Tool):
    """Ferramenta de busca de notícias real via HTTP."""

    @property
    def name(self) -> str:
        return "search_news"

    @property
    def description(self) -> str:
        return "Busca notícias recentes e retorna resultados com título, resumo, URL, fonte e data."

    @property
    def required_permissions(self) -> list[str]:
        return []

    def _build_arguments_model(self) -> type[ToolArguments] | None:
        return SearchNewsArguments

    async def execute(self, arguments: dict[str, Any]) -> ToolResult:
        validated = self.validate_arguments(arguments)
        query = validated.query  # type: ignore[attr-defined]
        max_results = validated.max_results  # type: ignore[attr-defined]
        language = validated.language  # type: ignore[attr-defined]

        provider = settings.NEWS_PROVIDER.strip().lower()
        api_key = settings.NEWS_API_KEY.strip()
        base_url = settings.NEWS_BASE_URL.strip()

        if provider == "none" or not api_key:
            return ToolResult(
                success=False,
                error=(
                    "Provedor de notícias não configurado. Defina NEWS_PROVIDER "
                    "(gnews|newsapi) e NEWS_API_KEY no ambiente."
                ),
            )

        try:
            if provider == "gnews":
                return await self._gnews_search(
                    query, max_results, language, api_key, base_url
                )
            if provider == "newsapi":
                return await self._newsapi_search(
                    query, max_results, language, api_key, base_url
                )
            return ToolResult(
                success=False,
                error=f"Provedor de notícias não suportado: '{provider}'. Use 'gnews' ou 'newsapi'.",
            )
        except httpx.TimeoutException:
            return ToolResult(
                success=False,
                error="Tempo limite excedido ao buscar notícias.",
            )
        except httpx.ConnectError:
            return ToolResult(
                success=False,
                error="Não foi possível conectar ao provedor de notícias.",
            )
        except httpx.RequestError as exc:
            return ToolResult(
                success=False,
                error=f"Erro de requisição ao buscar notícias: {exc}",
            )

    async def _gnews_search(
        self,
        query: str,
        max_results: int,
        language: str,
        api_key: str,
        base_url: str,
    ) -> ToolResult:
        """Executa busca via GNews API."""
        params = {
            "q": query,
            "max": str(max_results),
            "lang": language,
            "apikey": api_key,
        }
        url = f"{base_url.rstrip('/')}?{urlencode(params)}"

        if _is_private_or_blocked(url):
            return ToolResult(
                success=False,
                error="URL de notícias bloqueada por política de segurança (SSRF).",
            )

        async with httpx.AsyncClient(
            timeout=settings.TOOL_MAX_EXECUTION_SECONDS
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()

        results = self._normalize_gnews_results(data, max_results)
        return ToolResult(success=True, data={"results": results, "provider": "gnews"})

    async def _newsapi_search(
        self,
        query: str,
        max_results: int,
        language: str,
        api_key: str,
        base_url: str,
    ) -> ToolResult:
        """Executa busca via NewsAPI."""
        params = {
            "q": query,
            "pageSize": str(max_results),
            "language": language,
            "apiKey": api_key,
        }
        url = f"{base_url.rstrip('/')}?{urlencode(params)}"

        if _is_private_or_blocked(url):
            return ToolResult(
                success=False,
                error="URL de notícias bloqueada por política de segurança (SSRF).",
            )

        async with httpx.AsyncClient(
            timeout=settings.TOOL_MAX_EXECUTION_SECONDS
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()

        results = self._normalize_newsapi_results(data, max_results)
        return ToolResult(
            success=True, data={"results": results, "provider": "newsapi"}
        )

    @staticmethod
    def _normalize_gnews_results(
        data: dict[str, Any], max_results: int
    ) -> list[dict[str, Any]]:
        """Normaliza resultados do GNews."""
        articles = data.get("articles", [])
        normalized: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for item in articles:
            url = item.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            normalized.append(
                {
                    "title": item.get("title", "") or "",
                    "snippet": item.get("description", "") or "",
                    "url": url,
                    "source": (item.get("source", {}) or {}).get("name", "") or "gnews",
                    "date": item.get("publishedAt", "") or "",
                }
            )
            if len(normalized) >= max_results:
                break

        return normalized

    @staticmethod
    def _normalize_newsapi_results(
        data: dict[str, Any], max_results: int
    ) -> list[dict[str, Any]]:
        """Normaliza resultados do NewsAPI."""
        articles = data.get("articles", [])
        normalized: list[dict[str, Any]] = []
        seen_urls: set[str] = set()

        for item in articles:
            url = item.get("url", "")
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)

            normalized.append(
                {
                    "title": item.get("title", "") or "",
                    "snippet": item.get("description", "") or "",
                    "url": url,
                    "source": (item.get("source", {}) or {}).get("name", "")
                    or "newsapi",
                    "date": item.get("publishedAt", "") or "",
                }
            )
            if len(normalized) >= max_results:
                break

        return normalized
