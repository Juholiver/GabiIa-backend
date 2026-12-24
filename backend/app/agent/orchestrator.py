"""Agent Orchestrator (Fase 3).

Recebe a mensagem do usuário, monta o contexto com a personalidade do
Gabizinha, chama o provedor de IA e retorna a resposta.

Nesta fase o orchestrator executa apenas resposta direta (sem tool calling
real). A estrutura para tool calling fica preparada para a Fase 5.
"""

from __future__ import annotations

import uuid
from typing import Any

from app.core.config import settings
from app.providers.base import AIProvider, AIProviderError
from app.providers.registry import get_provider

# Personalidade do Gabizinha em português brasileiro.
# Configurável via variável de ambiente futuramente; não é excessivamente rígida.
GABIZINHA_SYSTEM_PROMPT = """\
Você é a Gabizinha, uma assistente pessoal de IA amigável e prestativa.
Converse em português brasileiro de forma natural, clara e concisa.
Seja educada, objetiva e ajude o usuário com suas dúvidas e tarefas.
Não invente informações. Se não souber algo, diga honestamente que não sabe.
Responda sempre em português brasileiro, a menos que o usuário peça outro idioma.
"""


class OrchestratorError(Exception):
    """Erro do orquestrador de agente.

    Nunca expõe stack traces nem chaves de API ao cliente.
    """

    def __init__(
        self,
        message: str,
        *,
        status_code: int = 500,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code


class AgentOrchestrator:
    """Orquestra a conversa entre o usuário e o provedor de IA."""

    def __init__(
        self,
        provider: AIProvider | None = None,
        system_prompt: str | None = None,
    ) -> None:
        self._provider = provider or get_provider()
        self._system_prompt = system_prompt or GABIZINHA_SYSTEM_PROMPT

    @property
    def provider_name(self) -> str:
        """Nome do provedor utilizado pelo orquestrador."""
        return self._provider.name

    @property
    def model(self) -> str:
        """Modelo configurado no provedor."""
        return self._provider.model

    async def chat(
        self,
        user_message: str,
        *,
        conversation_id: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Processa uma mensagem do usuário e retorna a resposta do assistente.

        Args:
            user_message: mensagem do usuário.
            conversation_id: ID da conversa (gerado se nulo).
            temperature: criatividade da resposta (sobrescreve configuração).
            max_tokens: tamanho máximo da resposta (sobrescreve configuração).
            timeout: tempo máximo de espera (sobrescreve configuração).

        Returns:
            Dicionário com conversation_id, message, provider, tools_used e sources.

        Raises:
            OrchestratorError: se a mensagem for inválida, o provedor não
                estiver configurado ou houver falha na IA.
        """
        # Valida tamanho de entrada
        if not user_message or not user_message.strip():
            raise OrchestratorError(
                "A mensagem do usuário não pode estar vazia.",
                status_code=400,
            )

        if len(user_message) > settings.CHAT_MAX_INPUT_TOKENS:
            raise OrchestratorError(
                f"A mensagem excede o limite de {settings.CHAT_MAX_INPUT_TOKENS} caracteres.",
                status_code=400,
            )

        # Verifica se o provedor está configurado
        if not self._provider.is_configured:
            raise OrchestratorError(
                f"Provedor '{self._provider.name}' não está configurado.",
                status_code=503,
            )

        # Garante ID da conversa
        conv_id = conversation_id or str(uuid.uuid4())

        # Monta mensagens com system prompt (personalidade do Gabizinha)
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": user_message.strip()},
        ]

        # Chama o provedor de IA
        try:
            result = await self._provider.chat_completion(
                messages,
                temperature=(
                    temperature
                    if temperature is not None
                    else settings.CHAT_TEMPERATURE
                ),
                max_tokens=(
                    max_tokens
                    if max_tokens is not None
                    else settings.CHAT_MAX_OUTPUT_TOKENS
                ),
                timeout=timeout
                if timeout is not None
                else settings.CHAT_TIMEOUT_SECONDS,
            )
        except AIProviderError as exc:
            raise OrchestratorError(
                f"Falha ao gerar resposta: {exc}",
                status_code=exc.status_code or 502,
            ) from exc

        content = result.get("content", "") or ""
        if not content.strip():
            raise OrchestratorError(
                "O provedor de IA não retornou conteúdo.",
                status_code=502,
            )

        # Nesta fase não há execução de ferramentas (preparado para Fase 5).
        # A estrutura abaixo está pronta para integrar tool calling quando disponível.
        tools_used: list[str] = []
        sources: list[str] = []

        return {
            "conversation_id": conv_id,
            "message": content.strip(),
            "provider": result.get("provider", self.provider_name),
            "tools_used": tools_used,
            "sources": sources,
        }
