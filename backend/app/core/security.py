"""Segurança da aplicação (Fase 9).

Fornece funções de hash de senha (bcrypt), criação e validação de JWT,
e configuração de CORS por ambiente. Nunca expõe segredos nos logs.
"""

from __future__ import annotations

from datetime import datetime, timedelta, UTC
from typing import Any

from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings

# Contexto de hash de senha com bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """Gera o hash bcrypt de uma senha."""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica se a senha em texto plano corresponde ao hash."""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict[str, Any], expires_delta: timedelta | None = None) -> str:
    """Cria um token JWT de acesso."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(UTC) + expires_delta
    else:
        expire = datetime.now(UTC) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> dict[str, Any] | None:
    """Decodifica e valida um token JWT. Retorna None se inválido ou expirado."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        return payload
    except JWTError:
        return None


def setup_cors(app: FastAPI) -> None:
    """Adiciona middleware CORS com origens restritas definidas por ambiente.

    Em produção (APP_ENV=production), não permite origens curinga.
    """
    is_production = settings.APP_ENV == "production"
    allow_origins = settings.cors_origins_list

    if is_production and "*" in allow_origins:
        # Em produção, não permitir origem curinga
        allow_origins = []

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )


def redact_secrets(message: str) -> str:
    """Remove possíveis chaves de API e segredos de uma string de log.

    Substitui padrões como NVIDIA_API_KEY=..., NEWS_API_KEY=..., etc.
    por [REDACTED].
    """
    import re

    patterns = [
        r"(NVIDIA_API_KEY\s*=\s*)[^\s]+",
        r"(NEWS_API_KEY\s*=\s*)[^\s]+",
        r"(WEB_SEARCH_API_KEY\s*=\s*)[^\s]+",
        r"(sk-[a-zA-Z0-9]{20,})",  # chaves OpenAI/NVIDIA
        r"(Bearer\s+[a-zA-Z0-9\-_.]+)",  # tokens Bearer
    ]
    result = message
    for pattern in patterns:
        result = re.sub(pattern, r"\1[REDACTED]", result)
    return result
