"""Registro e factory de provedores de IA.

Mantém o mapeamento entre o nome do provedor e sua classe concreta, e expõe
``get_provider`` para instanciar o provedor ativo conforme a configuração.
"""

from __future__ import annotations

from app.core.config import Settings, settings
from app.providers.base import AIProvider, AIProviderError
from app.providers.nvidia import NVIDIAProvider
from app.providers.ollama import OllamaProvider

_PROVIDERS: dict[str, type[AIProvider]] = {
    "nvidia": NVIDIAProvider,
    "ollama": OllamaProvider,
}


def get_provider(
    name: str | None = None,
    settings_obj: Settings | None = None,
) -> AIProvider:
    """Retorna o provedor de IA ativo.

    Args:
        name: nome do provedor. Se omitido, usa ``settings.AI_PROVIDER``.
        settings_obj: instância de configuração (útil em testes). Se omitido,
            usa o ``settings`` global da aplicação.

    Raises:
        AIProviderError: se o provedor for desconhecido ou não estiver
            configurado.
    """
    cfg = settings_obj or settings
    provider_name = (name or cfg.AI_PROVIDER).strip().lower()

    if provider_name not in _PROVIDERS:
        raise AIProviderError(
            f"Provedor de IA desconhecido: '{provider_name}'. "
            f"Use um de: {', '.join(sorted(_PROVIDERS))}.",
            provider=provider_name,
        )

    provider_cls = _PROVIDERS[provider_name]
    if provider_name == "nvidia":
        provider = provider_cls(
            api_key=cfg.NVIDIA_API_KEY,
            base_url=cfg.NVIDIA_BASE_URL,
            model=cfg.NVIDIA_MODEL,
        )
    else:  # ollama
        provider = provider_cls(
            base_url=cfg.OLLAMA_BASE_URL,
            model=cfg.OLLAMA_MODEL,
        )

    if not provider.is_configured:
        raise AIProviderError(
            f"Provedor '{provider_name}' não está configurado corretamente.",
            provider=provider_name,
        )

    return provider


def list_available_providers() -> list[str]:
    """Retorna os nomes dos provedores disponíveis (não necessariamente configurados)."""
    return sorted(_PROVIDERS)
