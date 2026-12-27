"""Endpoint de chat (Fase 7).

Expõe POST /api/v1/chat para o frontend React Native consumir.
Integra tool calling com o ToolRegistry e persistência de conversas
com o banco de dados. Não expõe chaves de API nem segredos.
Exige autenticação JWT.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import AgentOrchestrator, OrchestratorError
from app.api.deps import get_db
from app.auth.dependencies import get_current_user
from app.database.repositories.conversation import ConversationRepository
from app.providers.base import AIProviderError
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.conversation import ConversationService

router = APIRouter(tags=["chat"])


def _get_conversation_service(
    session: AsyncSession = Depends(get_db),
) -> ConversationService:
    repo = ConversationRepository(session)
    return ConversationService(repo)


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat com o Gabizinha",
    description=(
        "Recebe uma mensagem do usuário e retorna a resposta do assistente "
        "Gabizinha, utilizando o provedor de IA configurado com suporte a "
        "chamada de ferramentas (tool calling) e persistência de conversa."
    ),
)
async def chat(
    request: Request,
    body: ChatRequest,
    conversation_service: ConversationService = Depends(_get_conversation_service),
    user_id: Annotated[str | None, Depends(get_current_user)] = None,
) -> ChatResponse:
    """Endpoint de chat."""
    tool_registry = request.app.state.tool_registry
    try:
        orchestrator = AgentOrchestrator(
            tool_registry=tool_registry,
            conversation_service=conversation_service,
            user_id=user_id,
        )
        result = await orchestrator.chat(
            user_message=body.message,
            conversation_id=body.conversation_id,
        )
        return ChatResponse(**result)
    except OrchestratorError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc
    except AIProviderError as exc:
        # get_provider() lança AIProviderError no __init__ do orquestrador
        # quando o provedor não está configurado (ex.: sem NVIDIA_API_KEY).
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao processar o chat.",
        ) from exc
