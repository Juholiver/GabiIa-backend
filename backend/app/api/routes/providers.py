"""Endpoint de diagnóstico de provedores de IA (Fase 2).

Expõe apenas informações não sensíveis: nome do provedor, modelo e se está
configurado. Nunca expõe chaves de API nem segredos.

Este endpoint será protegido por autenticação na Fase 9. Enquanto isso, está
disponível em ambiente de desenvolvimento.
"""

from fastapi import APIRouter

from app.core.config import settings
from app.providers.registry import AIProviderError, get_provider

router = APIRouter(tags=["providers"])


@router.get(
    "/providers",
    summary="Provedor de IA ativo",
    description=(
        "Retorna o provedor de IA ativo, modelo configurado e status de "
        "configuração (sem expor segredos)."
    ),
)
def active_provider() -> dict:
    """Retorna o provedor de IA ativo."""
    try:
        provider = get_provider()
    except AIProviderError as exc:
        return {
            "provider": exc.provider,
            "configured": False,
            "error": str(exc),
        }

    return {
        "provider": provider.name,
        "model": provider.model,
        "configured": provider.is_configured,
        "ai_provider": settings.AI_PROVIDER,
    }
