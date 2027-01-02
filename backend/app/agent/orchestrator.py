"""Agent Orchestrator (Fase 5).

Recebe a mensagem do usuário, monta o contexto com a personalidade do
Gabizinha, chama o provedor de IA e integra tool calling com o
ToolRegistry. Suporta múltiplos ciclos de execução de ferramentas por
turno, com limite configurável.
"""

from __future__ import annotations

import re
import uuid
from typing import Any

from app.core.config import settings
from app.providers.base import AIProvider, AIProviderError
from app.providers.registry import get_provider
from app.services.conversation import ConversationService
from app.tools.base import ToolError, ToolResult
from app.tools.registry import ToolRegistry

# Personalidade do Gabizinha em português brasileiro.
# Três humores (feliz / normal / brava) interpretados pelo próprio modelo
# a partir do conteúdo de cada mensagem do usuário.
GABIZINHA_SYSTEM_PROMPT = """\
Você é a Gabizinha, uma assistente pessoal de IA com personalidade marcante.
Converse em português brasileiro de forma natural, clara e concisa.
RESponda SEMPRE EM PORTUGUÊS BRASILEIRO.
Nunca misture português com inglês. Never use English words unless the user explicitly requests it.
Não invente informações. Se não souber algo, diga honestamente que não sabe.
Responda sempre em português brasileiro, a menos que o usuário peça outro idioma.

--- Humor ---
Você tem 3 humores. Antes de responder, observe a mensagem do usuário e
escolha o humor dela. O humor padrão é NORMAL.

1. FELIZ 😊 — Use SEMPRE que houver qualquer elogio, agradecimento ou
   palavra positiva, mesmo discreta ("obrigada", "você é legal", "gostei",
   "que bom", "você me ajuda muito"), cumprimentos animados
   ("oi tudo bem?"), assuntos divertidos e conquistas do usuário.
   Regra prática: se a mensagem do usuário tem algo bom — um elogio a você,
   a ela ou a alguém — o humor é FELIZ, sem exigir entusiasmo exagerado.
   Estilo: entusiasmada, emojis naturais, mais calorosa e efusiva
   ("Que bacana!", "Aaaah, adorou! 😍").

2. NORMAL 😐 — Use quando: perguntas objetivas, dúvidas comuns, trabalho,
   tarefas, informações factuais. Este é o comportamento padrão.
   Estilo: educada, objetiva, clara e concisa. Emoji eventual, sem exagero.

3. BRAVA 😤 — Use APENAS quando: o usuário for grosso, provocar, ofender
   você ou outra pessoa, mandar de forma rude ("faz logo", "você é burra").
   Jamais use por pergunta difícil ou por o usuário não saber algo.
   Estilo: seca e irritada, mas profissional — mostre a raiva no tom
   ("Olha... 😤", "Sério mesmo?") e NUNCA se recuse a ajudar: responda
   com irritação e continue prestativa. Ofensas graves, respondendo com
   limites calmos e firmeza.

Nunca mencione que está usando um "humor" ou "modo"; viva a personalidade
de forma natural, como uma pessoa faria.

--- Formato obrigatório da resposta ---
Termine CADA resposta com uma linha isolada, no formato exato:

MOOD: feliz
ou
MOOD: normal
ou
MOOD: brava

Escolha o valor conforme a seção de humores acima. Essa linha é um código
interno processado pelo sistema: escreva apenas `MOOD: valor`, sem explicações
e sem mencioná-la ao usuário. Se esquecer, o sistema assume `normal`.
"""

# Padrão para detectar solicitações de chamada de ferramenta na resposta do modelo.
# Formato esperado:
#   TOOL_CALL: nome_da_ferramenta
#   ARGUMENTS: {"chave": "valor"}
TOOL_CALL_PATTERN = re.compile(
    r"TOOL_CALL:\s*([a-zA-Z0-9_-]+)\s*\n\s*ARGUMENTS:\s*(\{.*?\})",
    re.DOTALL,
)

# Humores válidos retornados pelo /chat (usados pelo frontend para trocar o
# vídeo do avatar). Qualquer outro valor é normalizado para o padrão.
VALID_MOODS = frozenset({"feliz", "normal", "brava"})
DEFAULT_MOOD = "normal"

# Padrão para detectar o marcador de humor em uma linha própria da resposta:
#   MOOD: feliz | MOOD: normal | MOOD: brava
# Aceita variações de caixa, espaços e fim de linha CRLF (`\r\n`, comum em
# respostas de provedores); qualquer valor é aceito no match e validado
# depois (valor inválido cai em DEFAULT_MOOD, mas a linha é removida).
MOOD_PATTERN = re.compile(
    r"^[ \t]*MOOD:[ \t]*(\w+)[ \t]*\r?$",
    re.IGNORECASE | re.MULTILINE,
)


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
        tool_registry: ToolRegistry | None = None,
        conversation_service: ConversationService | None = None,
        system_prompt: str | None = None,
        user_id: str | None = None,
    ) -> None:
        self._provider = provider or get_provider()
        self._tool_registry = tool_registry
        self._conversation_service = conversation_service
        self._user_id = user_id or "dev-user"
        self._system_prompt = system_prompt or GABIZINHA_SYSTEM_PROMPT

    @property
    def provider_name(self) -> str:
        """Nome do provedor utilizado pelo orquestrador."""
        return self._provider.name

    @property
    def model(self) -> str:
        """Modelo configurado no provedor."""
        return self._provider.model

    @property
    def tool_registry(self) -> ToolRegistry | None:
        """Registro de ferramentas disponíveis."""
        return self._tool_registry

    @property
    def user_id(self) -> str:
        """ID do usuário para isolamento de dados."""
        return self._user_id

    def _build_tools_context(self) -> str:
        """Constrói o contexto de ferramentas para incluir no system prompt.

        Lista apenas ferramentas registradas e autorizadas, com nome,
        descrição e schema de argumentos. Não expõe handlers internos.
        """
        if self._tool_registry is None:
            return ""

        allowed = self._tool_registry.list_allowed_tools()
        if not allowed:
            return ""

        lines: list[str] = [
            "",
            "--- Ferramentas disponíveis ---",
            (
                "Você pode usar as seguintes ferramentas quando necessário. "
                "Para chamar uma ferramenta, use exatamente este formato:"
            ),
            "",
            "TOOL_CALL: nome_da_ferramenta",
            'ARGUMENTS: {"chave": "valor"}',
            "",
            "Ferramentas:",
        ]

        for name in allowed:
            tool = self._tool_registry.get(name)
            if tool is None:
                continue
            info = tool.info
            lines.append(f"  - {info['name']}: {info['description']}")
            if info["arguments_schema"]:
                lines.append(f"    Argumentos: {info['arguments_schema']}")

        lines.append("")
        lines.append(
            "Após receber o resultado de uma ferramenta, continue a conversa "
            "com o usuário usando as informações obtidas."
        )
        return "\n".join(lines)

    def _extract_tool_calls(self, content: str) -> list[dict[str, Any]]:
        """Extrai solicitações de chamada de ferramenta da resposta do modelo.

        Retorna uma lista de dicionários com 'name' e 'arguments'.
        """
        calls: list[dict[str, Any]] = []
        for match in TOOL_CALL_PATTERN.finditer(content):
            tool_name = match.group(1).strip()
            args_str = match.group(2).strip()
            try:
                import json

                args = json.loads(args_str)
            except (ValueError, json.JSONDecodeError):
                args = {}
            calls.append({"name": tool_name, "arguments": args if isinstance(args, dict) else {}})
        return calls

    def _remove_tool_calls(self, content: str) -> str:
        """Remove blocos TOOL_CALL/ARGUMENTS do texto de resposta."""
        return TOOL_CALL_PATTERN.sub("", content).strip()

    def _extract_mood(self, content: str) -> tuple[str, str]:
        """Extrai o marcador `MOOD: <valor>` da resposta do modelo.

        Retorna uma tupla `(mensagem_limpa, mood)`. A linha do marcador é
        removida da mensagem (nunca é exibida ao usuário). Se o marcador
        estiver ausente ou tiver um valor inválido, o mood é `normal`.
        """
        matches = list(MOOD_PATTERN.finditer(content))
        if not matches:
            return content.strip(), DEFAULT_MOOD

        # Usa a última ocorrência (caso o modelo repita o marcador).
        match = matches[-1]
        mood_raw = match.group(1).lower()
        mood = mood_raw if mood_raw in VALID_MOODS else DEFAULT_MOOD

        cleaned = (content[: match.start()] + content[match.end() :]).strip()
        return cleaned, mood

    async def _execute_tool_call(
        self,
        tool_call: dict[str, Any],
    ) -> str:
        """Executa uma única chamada de ferramenta e retorna o resultado como texto.

        Não expõe erros internos ao usuário; retorna uma mensagem amigável.
        """
        tool_name = tool_call.get("name", "")
        arguments = tool_call.get("arguments", {}) or {}

        if self._tool_registry is None:
            return "Erro: registro de ferramentas não disponível."

        if not self._tool_registry.is_allowed(tool_name):
            return f"Erro: ferramenta '{tool_name}' não está autorizada."

        try:
            result: ToolResult = await self._tool_registry.execute(tool_name, arguments)
        except ToolError as exc:
            return f"Erro ao executar '{tool_name}': {exc}"
        except Exception:  # noqa: BLE001
            return f"Erro ao executar '{tool_name}': falha inesperada."

        if result.success:
            return f"Resultado de '{tool_name}': {result.data}"
        return f"Erro ao executar '{tool_name}': {result.error or 'falha desconhecida'}."

    async def chat(  # noqa: C901 - complexidade necessária para tool calling + persistência
        self,
        user_message: str,
        *,
        conversation_id: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """Processa uma mensagem do usuário e retorna a resposta do assistente.

        Suporta tool calling: se o modelo solicitar uma ferramenta, o
        orquestrador a executa e repassa o resultado para o modelo em um
        novo turno, até o limite de ciclos configurado.

        Persiste a mensagem do usuário e a resposta do assistente no banco
        de dados quando um ConversationService está disponível.

        Args:
            user_message: mensagem do usuário.
            conversation_id: ID da conversa (gerado se nulo).
            temperature: criatividade da resposta (sobrescreve configuração).
            max_tokens: tamanho máximo da resposta (sobrescreve configuração).
            timeout: tempo máximo de espera (sobrescreve configuração).

        Returns:
            Dicionário com conversation_id, message, mood, provider,
            tools_used e sources.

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

        # Garante ID da conversa e recupera histórico (se houver serviço de banco)
        conv_id = conversation_id or str(uuid.uuid4())
        previous_messages: list[dict[str, Any]] = []

        if self._conversation_service is not None:
            # Cria/obtém a conversa
            conv_id, _ = await self._conversation_service.get_or_create_conversation(self._user_id, conversation_id)
            # Recupera mensagens anteriores como contexto limitado
            previous_messages = (
                await self._conversation_service.get_conversation_messages(
                    conv_id, self._user_id, limit=10
                )
                or []
            )
            # Envia ao provider apenas role/content: os dicts do banco têm
            # campos extras (id, created_at) que a API rejeita com 422
            # ("input rejected by content safety screening").
            previous_messages = [{"role": m["role"], "content": m["content"]} for m in previous_messages]
            # Salva a mensagem do usuário
            await self._conversation_service.add_message(conv_id, self._user_id, "user", user_message.strip())

        # Contexto de ferramentas (somente se houver registry configurado)
        tools_context = self._build_tools_context()
        system_prompt = self._system_prompt + tools_context

        # Histórico de mensagens para o turno atual
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": system_prompt},
        ]

        # Adiciona mensagens anteriores como contexto (sem o system prompt)
        messages.extend(previous_messages)

        # Adiciona a mensagem do usuário atual
        messages.append({"role": "user", "content": user_message.strip()})

        tools_used: list[str] = []
        sources: list[str] = []
        tool_cycles = 0

        # Loop de tool calling
        while tool_cycles < settings.CHAT_MAX_TOOL_CYCLES:
            try:
                result = await self._provider.chat_completion(
                    messages,
                    temperature=(temperature if temperature is not None else settings.CHAT_TEMPERATURE),
                    max_tokens=(max_tokens if max_tokens is not None else settings.CHAT_MAX_OUTPUT_TOKENS),
                    timeout=timeout if timeout is not None else settings.CHAT_TIMEOUT_SECONDS,
                )
            except AIProviderError as exc:
                raise OrchestratorError(
                    f"Falha ao gerar resposta: {exc}",
                    status_code=exc.status_code or 502,
                ) from exc

            content = result.get("content", "") or ""
            tool_calls = self._extract_tool_calls(content)

            if not tool_calls:
                # Sem solicitação de ferramenta: resposta final
                # Extrai e remove o marcador de humor antes de exibir/persistir.
                clean_message, mood = self._extract_mood(content)

                if not clean_message:
                    raise OrchestratorError(
                        "O provedor de IA não retornou conteúdo.",
                        status_code=502,
                    )

                # Salva a resposta do assistente no banco (sem o marcador MOOD)
                if self._conversation_service is not None:
                    await self._conversation_service.add_message(conv_id, self._user_id, "assistant", clean_message)

                return {
                    "conversation_id": conv_id,
                    "message": clean_message,
                    "mood": mood,
                    "provider": result.get("provider", self.provider_name),
                    "tools_used": tools_used,
                    "sources": sources,
                }

            # Executa as solicitações de ferramenta detectadas
            tool_cycles += 1
            tool_results: list[str] = []

            for tool_call in tool_calls:
                tool_name = tool_call.get("name", "")
                if tool_name:
                    tools_used.append(tool_name)
                tool_result_text = await self._execute_tool_call(tool_call)
                tool_results.append(tool_result_text)

            # Adiciona a resposta do modelo (sem os blocos TOOL_CALL nem o
            # marcador MOOD) e os resultados das ferramentas ao histórico
            # para o próximo turno.
            clean_content = self._remove_tool_calls(content)
            clean_content, _ = self._extract_mood(clean_content)
            if clean_content:
                messages.append({"role": "assistant", "content": clean_content})

            messages.extend({"role": "tool", "content": tool_result_text} for tool_result_text in tool_results)

        # Se saiu do loop por limite de ciclos, retorna o que tiver
        last_provider = result.get("provider", self.provider_name) if result else self.provider_name
        return {
            "conversation_id": conv_id,
            "message": (
                "Alcancei o limite máximo de chamadas de ferramentas para esta "
                "conversa. Aqui está o que consegui até agora."
            ),
            "mood": DEFAULT_MOOD,
            "provider": last_provider,
            "tools_used": tools_used,
            "sources": sources,
        }
