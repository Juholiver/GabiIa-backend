"""Modelos de autenticação (Fase 9).

Define os esquemas Pydantic para registro, login e resposta de token.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, EmailStr


class UserRegister(BaseModel):
    """Requisição de registro de novo usuário."""

    username: str = Field(..., min_length=3, max_length=50, description="Nome de usuário")
    email: EmailStr = Field(..., description="Endereço de e-mail")
    password: str = Field(..., min_length=8, max_length=128, description="Senha")


class UserLogin(BaseModel):
    """Requisição de login."""

    username: str = Field(..., description="Nome de usuário")
    password: str = Field(..., description="Senha")


class TokenResponse(BaseModel):
    """Resposta de autenticação com token JWT."""

    access_token: str = Field(..., description="Token JWT de acesso")
    token_type: str = Field(default="bearer", description="Tipo do token")
    expires_in: int = Field(..., description="Tempo de expiração em segundos")


class UserInfo(BaseModel):
    """Informações do usuário autenticado."""

    id: str = Field(..., description="ID do usuário")
    username: str = Field(..., description="Nome de usuário")
    email: str = Field(..., description="Endereço de e-mail")
