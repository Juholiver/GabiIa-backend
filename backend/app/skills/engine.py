"""Skill Engine (Fase 4).

Router de Skills: decide se uma mensagem do usuário deve ser tratada por
uma Skill específica ou respondida diretamente pelo modelo. Integra com o
AgentOrchestrator (Fase 3) e com o SkillRegistry.
"""

from __future__ import annotations

from typing import Any

from app.agent.orchestrator import AgentOrchestrator
from app.providers.base import AIProvider
from app.providers.registry import get_provider
from app.schemas.skill import SkillDetail
from app.skills.registry import SkillRegistry
from app.tools.registry import ToolRegistry


class SkillEngine:
    """Engine de Skills que faz o roteamento entre resposta direta e Skills."""

    def __init__(
        self,
        provider: AIProvider | None = None,
        registry: SkillRegistry | None = None,
        tool_registry: ToolRegistry | None = None,
    ) -> None:
        self._provider = provider or get_provider()
        self._registry = registry or SkillRegistry()
        self._tool_registry = tool_registry
        self._orchestrator = AgentOrchestrator(
            provider=self._provider,
            tool_registry=self._tool_registry,
        )

    @property
    def provider_name(self) -> str:
        return self._provider.name

    @property
    def available_skills(self) -> list[str]:
        """Nomes das Skills disponíveis (discovery)."""
        return self._registry.skill_names()

    def has_skill(self, name: str) -> bool:
        """Verifica se uma Skill existe."""
        return self._registry.has_skill(name)

    def get_skill_detail(self, name: str) -> SkillDetail:
        """Retorna os detalhes completos de uma Skill."""
        return self._registry.get_detail(name)

    async def route(
        self,
        user_message: str,
        *,
        conversation_id: str | None = None,
        selected_skill: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Roteia a mensagem para uma Skill ou para resposta direta.

        Args:
            user_message: mensagem do usuário.
            conversation_id: ID da conversa (gerado se nulo).
            selected_skill: nome da Skill selecionada (se None, responde diretamente).
            temperature, max_tokens, timeout: parâmetros de geração.

        Returns:
            Dicionário com conversation_id, message, provider, tools_used,
            sources e skill (nome da Skill usada, ou None).
        """
        if selected_skill is not None:
            if not self.has_skill(selected_skill):
                from app.agent.orchestrator import OrchestratorError

                raise OrchestratorError(
                    f"Skill '{selected_skill}' não encontrada ou inválida.",
                    status_code=404,
                )

            # Carrega instruções da Skill (conteúdo não confiável)
            skill_detail = self.get_skill_detail(selected_skill)

            # Monta o contexto com as instruções da Skill como system prompt
            # adicional. As instruções são tratadas como conteúdo não confiável:
            # não são executadas como código, apenas enviadas ao modelo.
            system_prompt_with_skill = (
                f"{self._orchestrator._system_prompt}\n\n"
                f"--- Instruções da Skill '{selected_skill}' (contexto adicional) ---\n"
                f"{skill_detail.instructions}\n"
                f"--- Fim das instruções da Skill ---"
            )

            orchestrator = AgentOrchestrator(
                provider=self._provider,
                system_prompt=system_prompt_with_skill,
            )

            result = await orchestrator.chat(
                user_message,
                conversation_id=conversation_id,
                temperature=temperature,
                max_tokens=max_tokens,
                timeout=timeout,
            )

            result["skill"] = selected_skill
            return result

        # Resposta direta (sem Skill)
        result = await self._orchestrator.chat(
            user_message,
            conversation_id=conversation_id,
            temperature=temperature,
            max_tokens=max_tokens,
            timeout=timeout,
        )
        result["skill"] = None
        return result
