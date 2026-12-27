"""Rotas de autenticação (Fase 9).

Expõe endpoints para registro, login e logout de usuários.
Não expõe senhas nem segredos nas respostas.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.auth.dependencies import get_current_user
from app.auth.models import UserInfo, UserLogin, UserRegister, TokenResponse
from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.database.models import User

router = APIRouter(tags=["auth"])


async def _get_user_by_username(db: AsyncSession, username: str) -> User | None:
    """Busca um usuário pelo nome de usuário."""
    result = await db.execute(select(User).where(User.username == username))
    return result.scalar_one_or_none()


@router.post(
    "/auth/register",
    response_model=UserInfo,
    summary="Registrar novo usuário",
    description="Cria um novo usuário com nome de usuário, e-mail e senha.",
    status_code=201,
)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db),
) -> UserInfo:
    """Registra um novo usuário."""
    existing = await _get_user_by_username(db, user_data.username)
    if existing is not None:
        raise HTTPException(
            status_code=409,
            detail="Nome de usuário já existe",
        )

    hashed = hash_password(user_data.password)
    user = User(
        username=user_data.username,
        email=user_data.email,
        hashed_password=hashed,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return UserInfo(
        id=user.id,
        username=user.username,
        email=user.email or "",
    )


@router.post(
    "/auth/login",
    response_model=TokenResponse,
    summary="Login do usuário",
    description="Autentica o usuário e retorna um token JWT de acesso.",
)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:
    """Autentica o usuário e retorna um token JWT."""
    user = await _get_user_by_username(db, credentials.username)
    if user is None or not user.hashed_password:
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=401,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(
        data={"sub": user.id, "username": user.username},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",  # noqa: S106 - valor padrão do OAuth2, não é senha
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/auth/logout",
    summary="Logout do usuário",
    description="Invalida o token do usuário (no lado do cliente, descarte o token).",
    status_code=204,
)
async def logout() -> None:
    """Logout do usuário.

    Como JWT é stateless, o logout é feito pelo cliente descartando o token.
    Este endpoint existe para completude da API.
    """
    return None


@router.get(
    "/auth/me",
    response_model=UserInfo,
    summary="Obter usuário autenticado",
    description="Retorna as informações do usuário atualmente autenticado.",
)
async def get_current_user_info(
    user_id: Annotated[str, Depends(get_current_user)],
    db: AsyncSession = Depends(get_db),
) -> UserInfo:
    """Retorna as informações do usuário autenticado."""
    # user_id é o `sub` do JWT, que contém o UUID primário do usuário
    # (não o username) — busca por id, não por username.
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Usuário não encontrado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return UserInfo(
        id=user.id,
        username=user.username,
        email=user.email or "",
    )
