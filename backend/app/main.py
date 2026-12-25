"""Aplicação FastAPI do backend Gabizinha AI.

Ponto de entrada da API. Configura logging, CORS, banco de dados e registra
as rotas. Inicializa o ToolRegistry e prepara o engine SQLAlchemy async.
"""

from __future__ import annotations

from fastapi import FastAPI

from app.api.deps import get_app_name
from app.api.routes import chat, conversations, health, memory, providers, skills, tasks
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.security import setup_cors
from app.tools import setup_tool_registry

setup_logging()

app = FastAPI(
    title="Gabizinha AI Backend",
    description=("Backend do assistente pessoal Gabizinha AI para Android. Fase 7: PostgreSQL, histórico e memória."),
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
app.include_router(conversations.router, prefix=settings.API_PREFIX)
app.include_router(memory.router, prefix=settings.API_PREFIX)
app.include_router(tasks.router, prefix=settings.API_PREFIX)


@app.get("/", include_in_schema=False)
async def root(app_name: str = get_app_name()) -> dict:
    """Informações básicas da aplicação (não documentado no OpenAPI)."""
    return {"service": app_name, "status": "running"}
