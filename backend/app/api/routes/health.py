"""Rota de health check.

Endpoint público e leve para verificar se a API está online. Não expõe
segredos nem detalhes internos do sistema.
"""

from fastapi import APIRouter

from app.core.config import settings

router = APIRouter(tags=["health"])


@router.get(
    "/health", summary="Health check", description="Verifica se a API está online."
)
def health() -> dict:
    """Retorna o status da aplicação."""
    return {
        "status": "ok",
        "service": "gabizinha-ai-backend",
        "environment": settings.APP_ENV,
        "api_prefix": settings.API_PREFIX,
    }
