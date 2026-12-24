"""Configurações de segurança da aplicação (Fase 1).

A autenticação real será implementada na Fase 9. Nesta fase, apenas CORS
restrito por variável de ambiente é configurado, sem permissões irrestritas.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings


def setup_cors(app: FastAPI) -> None:
    """Adiciona middleware CORS com origens restritas definidas por ambiente."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )
