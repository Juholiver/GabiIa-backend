"""Schemas Pydantic para o endpoint de chat (Fase 3).

Define os contratos de request e response utilizados pelo futuro app
React Native. Nenhum segredo de provedor é exposto ao cliente.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatMessage(BaseModel):
    """Uma mensagem de conversa."""

    model_config = ConfigDict(from_attributes=True)

    role: str = Field(
        ...,
        description="Papel da mensagem: 'user', 'assistant' ou 'system'.",
        examples=["user"],
    )
    content: str = Field(
        ...,
        description="Conteúdo textual da mensagem.",
        examples=["Olá, Gabizinha!"],
    )


class ChatRequest(BaseModel):
    """Requisição de chat enviada pelo cliente."""

    model_config = ConfigDict(from_attributes=True)

    message: str = Field(
        ...,
        description="Mensagem do usuário em português brasileiro.",
        min_length=1,
        max_length=4000,
        examples=["Olá, Gabizinha! Como você está?"],
    )
    conversation_id: str | None = Field(
        None,
        description="ID da conversa existente. Se nulo, uma nova conversa é criada.",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    provider: str | None = Field(
        None,
        description="Provedor de IA a ser usado ('nvidia' ou 'ollama'). Se nulo, usa o configurado em AI_PROVIDER.",
        examples=["nvidia"],
    )


class ChatResponse(BaseModel):
    """Resposta de chat retornada ao cliente."""

    model_config = ConfigDict(from_attributes=True)

    conversation_id: str = Field(
        ...,
        description="ID da conversa (gerado ou reutilizado).",
        examples=["550e8400-e29b-41d4-a716-446655440000"],
    )
    message: str = Field(
        ...,
        description="Resposta do assistente em português brasileiro.",
        examples=["Olá! Estou bem, obrigado. Em que posso ajudar você hoje?"],
    )
    mood: Literal["feliz", "normal", "brava"] = Field(
        default="normal",
        description=(
            "Humor da resposta usado pelo frontend para trocar o vídeo do "
            "avatar. Ausente/inválido é normalizado para 'normal'."
        ),
        examples=["feliz"],
    )
    provider: str = Field(
        ...,
        description="Provedor de IA utilizado para gerar a resposta.",
        examples=["nvidia"],
    )
    tools_used: list[str] = Field(
        default_factory=list,
        description="Nomes das ferramentas executadas (vazio nesta fase).",
        examples=[[]],
    )
    sources: list[str] = Field(
        default_factory=list,
        description="Fontes utilizadas (vazio nesta fase).",
        examples=[[]],
    )
