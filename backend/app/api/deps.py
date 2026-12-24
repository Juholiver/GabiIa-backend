"""Dependências injetáveis da API.

Placeholder para futuras fases (autenticação, sessões de banco, etc.).
"""

from typing import Annotated

from fastapi import Depends


def get_app_name() -> str:
    """Retorna o nome da aplicação (placeholder para dependências futuras)."""
    return "gabizinha-ai-backend"


AppNameDep = Annotated[str, Depends(get_app_name)]
