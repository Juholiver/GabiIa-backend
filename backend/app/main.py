"""Aplicação FastAPI do backend Gabizinha AI.

Ponto de entrada da API. Configura logging, CORS e registra as rotas.
"""

from fastapi import FastAPI

from app.api.deps import get_app_name
from app.api.routes import chat, health, providers, skills
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.security import setup_cors
from app.tools import setup_tool_registry

setup_logging()

app = FastAPI(
    title="Gabizinha AI Backend",
    description=(
        "Backend do assistente pessoal Gabizinha AI para Android. "
        "Fase 5: Tool Registry e tool calling."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

setup_cors(app)

# Configura o ToolRegistry com ferramentas built-in e armazena no estado da app
app.state.tool_registry = setup_tool_registry()

app.include_router(health.router, prefix=settings.API_PREFIX)
app.include_router(providers.router, prefix=settings.API_PREFIX)
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(skills.router, prefix=settings.API_PREFIX)


@app.get("/", include_in_schema=False)
async def root(app_name: str = get_app_name()) -> dict:
    """Informações básicas da aplicação (não documentado no OpenAPI)."""
    return {"service": app_name, "status": "running"}
