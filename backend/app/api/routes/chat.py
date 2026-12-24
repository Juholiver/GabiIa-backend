"""Endpoint de chat (Fase 3).

Expõe POST /api/v1/chat para o frontend React Native consumir.
Não expõe chaves de API nem segredos de provedores.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request

from app.agent.orchestrator import AgentOrchestrator, OrchestratorError
from app.schemas.chat import ChatRequest, ChatResponse

router = APIRouter(tags=["chat"])


@router.post(
    "/chat",
    response_model=ChatResponse,
    summary="Chat com o Gabizinha",
    description=(
        "Recebe uma mensagem do usuário e retorna a resposta do assistente "
        "Gabizinha, utilizando o provedor de IA configurado."
    ),
)
async def chat(request: Request, body: ChatRequest) -> ChatResponse:
    """Endpoint de chat."""
    try:
        orchestrator = AgentOrchestrator()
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
