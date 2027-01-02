"""Aplicação FastAPI do backend Gabizinha AI.

Ponto de entrada da API. Configura logging, CORS, banco de dados, autenticação
e registra as rotas. Inicializa o ToolRegistry e prepara o engine SQLAlchemy async.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.api.deps import get_app_name
from app.api.routes import chat, conversations, health, memory, providers, skills, tasks, tts
from app.auth.router import router as auth_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.core.security import setup_cors
from app.core.rate_limit import limiter
from app.tools import setup_tool_registry

setup_logging()

app = FastAPI(
    title="Gabizinha AI Backend",
    description=(
        "Backend do assistente pessoal Gabizinha AI para Android. Contrato para o frontend em docs/api.md (Fase 11)."
    ),
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

setup_cors(app)

# Configura o rate limiter
app.state.limiter = limiter

# Configura o ToolRegistry com ferramentas built-in e armazena no estado da app
app.state.tool_registry = setup_tool_registry()


@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    """Manipulador de erro de rate limiting."""
    return JSONResponse(
        status_code=429,
        content={"detail": "Limite de requisições excedido. Tente novamente em instantes."},
    )


# Rotas públicas (não exigem autenticação)
app.include_router(health.router, prefix=settings.API_PREFIX)
app.include_router(providers.router, prefix=settings.API_PREFIX)
app.include_router(auth_router, prefix=settings.API_PREFIX)
app.include_router(skills.router, prefix=settings.API_PREFIX)

# Rotas protegidas (exigem autenticação JWT)
app.include_router(chat.router, prefix=settings.API_PREFIX)
app.include_router(conversations.router, prefix=settings.API_PREFIX)
app.include_router(memory.router, prefix=settings.API_PREFIX)
app.include_router(tasks.router, prefix=settings.API_PREFIX)
app.include_router(tts.router, prefix=settings.API_PREFIX)


@app.get("/", include_in_schema=False)
async def root(app_name: str = get_app_name()) -> dict:
    """Informações básicas da aplicação (não documentado no OpenAPI)."""
    return {"service": app_name, "status": "running"}
