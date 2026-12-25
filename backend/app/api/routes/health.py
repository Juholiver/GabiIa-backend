"""Rotas de health check.

Endpoints públicos e leves para verificar se a API está online. Não expõe
segredos nem detalhes internos do sistema.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.config import settings
from app.core.security import redact_secrets
from app.providers.registry import list_available_providers

router = APIRouter(tags=["health"])


@router.get("/health", summary="Health check", description="Verifica se a API está online.")
def health() -> dict:
    """Retorna o status da aplicação."""
    return {
        "status": "ok",
        "service": "gabizinha-ai-backend",
        "environment": settings.APP_ENV,
        "api_prefix": settings.API_PREFIX,
    }


@router.get(
    "/health/detailed",
    summary="Health check detalhado",
    description=(
        "Verifica o status das dependências da aplicação (banco de dados, "
        "provedores de IA). Não expõe segredos nem detalhes confidenciais."
    ),
)
async def health_detailed(db: AsyncSession = Depends(get_db)) -> dict:
    """Retorna o status detalhado das dependências."""
    dependencies: dict[str, dict] = {}

    # Verifica banco de dados
    try:
        await db.execute(text("SELECT 1"))
        dependencies["database"] = {
            "status": "healthy",
            "type": "postgresql",
        }
    except Exception as exc:  # noqa: BLE001
        dependencies["database"] = {
            "status": "unhealthy",
            "type": "postgresql",
            "error": redact_secrets(str(exc)),
        }

    # Verifica provedores de IA (apenas se configurados)
    available = list_available_providers()
    for provider_name in available:
        from app.providers.registry import get_provider

        try:
            provider = get_provider(name=provider_name)
            dependencies[f"ai_provider_{provider_name}"] = {
                "status": "configured" if provider.is_configured else "not_configured",
                "type": "ai_provider",
                "model": provider.model,
            }
        except Exception as exc:  # noqa: BLE001
            dependencies[f"ai_provider_{provider_name}"] = {
                "status": "error",
                "type": "ai_provider",
                "error": redact_secrets(str(exc)),
            }

    # Determina status geral
    overall_status = "healthy"
    for dep in dependencies.values():
        if dep.get("status") in ("unhealthy", "error"):
            overall_status = "degraded"

    return {
        "status": overall_status,
        "service": "gabizinha-ai-backend",
        "environment": settings.APP_ENV,
        "dependencies": dependencies,
    }
