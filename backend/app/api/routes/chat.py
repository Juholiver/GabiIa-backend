"""Endpoint de chat (Fase 7).

Expõe POST /api/v1/chat para o frontend React Native consumir.
Integra tool calling com o ToolRegistry e persistência de conversas
com o banco de dados. Não expõe chaves de API nem segredos.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent.orchestrator import AgentOrchestrator, OrchestratorError
from app.api.deps import get_db
from app.database.repositories.conversation import ConversationRepository
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.conversation import ConversationService

router = APIRouter(tags=["chat"])


def _get_user_id(x_user_id: str | None = Header(default=None)) -> str:
    """Extrai o ID do usuário do header X-User-ID."""
    return x_user_id or "dev-user"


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
    user_id: str = Depends(_get_user_id),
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
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Erro interno ao processar o chat.",
        ) from exc
