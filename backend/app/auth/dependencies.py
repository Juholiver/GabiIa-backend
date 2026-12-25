"""Dependências de autenticação (Fase 9).

Fornece a dependência get_current_user que extrai e valida o JWT
do header Authorization. Usa um armazenamento em memória simples
para rastrear o usuário atual por requisição.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.security import decode_token

# Esquema de autenticação Bearer
bearer_scheme = HTTPBearer(auto_error=False)

# Armazena o ID do usuário atual por requisição (usado pelo router de auth)
_current_user_id: str | None = None


def get_current_user_id() -> str | None:
    """Retorna o ID do usuário atual (definido pelo middleware de auth)."""
    return _current_user_id


def set_current_user_id(user_id: str) -> None:
    """Define o ID do usuário atual (uso interno)."""
    global _current_user_id
    _current_user_id = user_id


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> str:
    """Extrai e valida o token JWT do header Authorization.

    Retorna o ID do usuário (sub) contido no token.
    Levanta HTTPException 401 se o token for inválido ou ausente.
    """
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Token de acesso não fornecido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    payload = decode_token(token)

    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Token inválido ou expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Token inválido",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Define o usuário atual para uso interno
    set_current_user_id(user_id)

    return user_id
